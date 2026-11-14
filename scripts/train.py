"""Treina o YOLO11 num dos domínios: O (rótulos originais do RUOD) ou N (rótulos do RUOD-R).

Lê os hiperparâmetros de configs/treino_yolo11x.yaml (Seção V-A do artigo + decisões documentadas), usa os dados
montados por scripts/prepare_data.py (data/ruod.yaml ou data/ruodr.yaml) e grava em runs/<nome>/:
  weights/last.pt  (modelo avaliado, D-19)   results.csv  (perdas por época)   manifesto.json (registro do treino)
  weights/epoch<k>.pt  (cópias intermediárias a cada 10 épocas, D-29; k começa em 0, então epoch10.pt = fim da época 11)

Uso (treino completo, numa GPU com ~24 GB ou mais):
  .venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11x.pt
  .venv/bin/python scripts/train.py --dominio N --modelo weights/yolo11x.pt
Retomar um treino interrompido (usa runs/<nome>/weights/last.pt, que guarda os argumentos originais):
  .venv/bin/python scripts/train.py --dominio O --retomar
Teste rápido:
  .venv/bin/python scripts/train.py --dominio O --modelo weights/yolo11n.pt --epochs 1 --fraction 0.1 --nome teste_rapido_O
Qualquer argumento do Ultralytics pode ser sobrescrito no fim: ... chave=valor (ex.: batch=8 workers=4).
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import platform
import subprocess
import time
from pathlib import Path

from common import DATA, ROOT, TREE, save_json

os.environ.setdefault("YOLO_OFFLINE", "1")  # sem telemetria nem downloads automáticos (D-16)


def parse_value(v: str):
    """Converte "8" → 8, "0.5" → 0.5, "true"/"false" → bool; o resto fica como texto."""
    low = v.lower()
    if low in ("true", "false"):
        return low == "true"
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def git_state() -> dict:
    def run(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()

    # Só arquivos versionados contam como alteração do código; arquivos novos (ex.: o relatório do benchmark gerado na
    # máquina alugada) são listados à parte.
    novos = [linha[3:] for linha in run("status", "--porcelain").splitlines() if linha.startswith("??")]
    return {"commit": run("rev-parse", "HEAD"),
            "alteracoes_nao_commitadas": bool(run("status", "--porcelain", "--untracked-files=no")),
            "arquivos_nao_versionados": novos}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dominio", choices=["O", "N"], required=True)
    ap.add_argument("--modelo", default="weights/yolo11x.pt", help="pesos pré-treinados no COCO (ou um .yaml)")
    ap.add_argument("--config", type=Path, default=ROOT / "configs" / "treino_yolo11x.yaml")
    ap.add_argument("--nome", default=None, help="pasta em runs/ (padrão: yolo11x_<dominio>)")
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--batch", type=int)
    ap.add_argument("--fraction", type=float, help="fração do treino usada (teste rápido)")
    ap.add_argument("--device", default=None)
    ap.add_argument("--retomar", action="store_true", help="retoma o treino interrompido em runs/<nome>/weights/last.pt")
    ap.add_argument("extras", nargs="*", help="outros argumentos do Ultralytics, no formato chave=valor")
    args = ap.parse_args()

    import torch
    import ultralytics
    from ultralytics import YOLO
    from ultralytics.utils import YAML

    cfg = dict(YAML.load(str(args.config)))
    for k in ("epochs", "batch", "fraction", "device"):
        if getattr(args, k) is not None:
            cfg[k] = getattr(args, k)
    for kv in args.extras:
        k, v = kv.split("=", 1)
        cfg[k] = parse_value(v)
    data = DATA / f"{TREE[args.dominio]}.yaml"
    if not data.exists():
        raise SystemExit(f"{data} não existe: rode antes scripts/prepare_data.py")
    modelo = Path(args.modelo)
    modelo_str = str(modelo.resolve()) if modelo.exists() else args.modelo  # .yaml empacotado no Ultralytics
    nome = args.nome or f"yolo11x_{args.dominio}"
    projeto = Path(cfg.pop("project", ROOT / "runs"))  # project=... pode vir nos extras (ex.: Google Drive no Colab)
    if args.retomar:
        ultimo = projeto / nome / "weights" / "last.pt"
        if not ultimo.exists():
            raise SystemExit(f"{ultimo} não existe: não há treino interrompido para retomar")
        modelo_str = str(ultimo)

    manifesto = {
        "dominio": args.dominio, "dados": str(data), "modelo": modelo_str, "config": str(args.config),
        "retomado": args.retomar, "inicio": dt.datetime.now().isoformat(timespec="seconds"),
        "git": git_state(),
        "versoes": {"ultralytics": ultralytics.__version__, "torch": torch.__version__,
                    "cuda": torch.version.cuda, "python": platform.python_version()},
        "gpu": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())] or ["cpu"],
    }
    print(f"Treinando {modelo_str} em {data} → {projeto / nome}")
    t0 = time.time()
    model = YOLO(modelo_str)
    if args.retomar:
        model.train(resume=True)
    else:
        model.train(data=str(data), project=str(projeto), name=nome, exist_ok=False, **cfg)
    save_dir = Path(model.trainer.save_dir)
    # Argumentos efetivamente usados (num treino retomado, vêm do last.pt, não da config atual)
    manifesto["argumentos_ultralytics"] = {k: getattr(model.trainer.args, k, v) for k, v in cfg.items()}
    # O Ultralytics 8.4 reduz o batch pela metade sozinho se faltar memória na primeira época (A-16), e o args.yaml
    # continua com o valor pedido. O batch efetivo fica registrado aqui.
    pedido, efetivo = int(model.trainer.args.batch), int(model.trainer.batch_size)
    manifesto |= {"batch_pedido": pedido, "batch_efetivo": efetivo,
                  "reducoes_por_falta_de_memoria": int(getattr(model.trainer, "_oom_retries", 0))}
    if efetivo != pedido:
        print(f"\n*** ATENÇÃO: o batch pedido foi {pedido}, mas o Ultralytics reduziu para {efetivo} por falta de "
              "memória. Registre no diário (D-22). ***\n")
    manifesto |= {"fim": dt.datetime.now().isoformat(timespec="seconds"), "duracao_h": round((time.time() - t0) / 3600, 3),
                  "pasta": str(save_dir),
                  "memoria_gpu_max_gb": round(torch.cuda.max_memory_reserved() / 1e9, 2) if torch.cuda.is_available() else None}
    save_json(manifesto, save_dir / "manifesto.json", indent=1)
    print(f"Concluído em {manifesto['duracao_h']} h. Modelo: {save_dir / 'weights' / 'last.pt'}")


if __name__ == "__main__":
    main()
