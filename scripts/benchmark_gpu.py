"""Mede a velocidade e a memória do treino do YOLO11x numa GPU, para estimar a duração dos treinos completos (D-18).

Treina por algumas dezenas de iterações, com a mesma configuração do treino real (configs/treino_yolo11x.yaml),
para cada tamanho de batch pedido, e mede o tempo por iteração (mediana, depois das 10 primeiras) e o pico de
memória da GPU. Por padrão usa a arquitetura sem pesos (yolo11x.yaml, já incluída no Ultralytics): a velocidade e a
memória são as mesmas do modelo pré-treinado, e nada é baixado. Um batch que não cabe na memória aparece como "não cabe".

Estimativa do treino completo = 50 épocas × (9.800 imagens / batch) × tempo por iteração. Não inclui a validação
final nem o tempo de inicialização (alguns minutos).

Saída: results/benchmark/benchmark_<gpu>.md e .json; com outro modelo (D-34), benchmark_<gpu>_<modelo>.md e .json,
para não sobrescrever os do YOLO11x.
Uso:  .venv/bin/python scripts/benchmark_gpu.py --batches 4 8 16
      .venv/bin/python scripts/benchmark_gpu.py --modelo yolo26x.yaml --batches 4 6
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import tempfile
import time
from pathlib import Path

import numpy as np

from common import CLASSES, DATA, RESULTS, ROOT, TREE, br, md_table, save_json

os.environ.setdefault("YOLO_OFFLINE", "1")
N_TRAIN, EPOCHS = 9800, 50


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default="yolo11x.yaml")
    ap.add_argument("--batches", type=int, nargs="+", default=[4, 8, 16])
    ap.add_argument("--iteracoes", type=int, default=60)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    import torch
    from ultralytics import YOLO
    from ultralytics.utils import YAML

    cfg = dict(YAML.load(str(ROOT / "configs" / "treino_yolo11x.yaml")))
    gpu = torch.cuda.get_device_name(0)
    vram = torch.cuda.get_device_properties(0).total_memory / 1e9
    tree = DATA / TREE["O"]
    val_imgs = sorted((tree / "images" / "test").iterdir())[:20]
    res = []
    for b in args.batches:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        stamps: list[float] = []
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "val.txt").write_text("".join(f"{p}\n" for p in val_imgs))
            (tmp / "dados.yaml").write_text(f"path: {tree}\ntrain: images/train\nval: {tmp / 'val.txt'}\nnames:\n" +
                                            "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSES)))
            model = YOLO(args.modelo)
            model.add_callback("on_train_batch_end", lambda tr: (torch.cuda.synchronize(), stamps.append(time.perf_counter())))
            run = {**cfg, "epochs": 1, "batch": b, "fraction": min(1.0, (args.iteracoes + 1) * b / N_TRAIN),
                   "workers": args.workers}
            print(f"\n=== batch {b} ===")
            try:
                model.train(data=str(tmp / "dados.yaml"), project=str(tmp), name=f"b{b}", **run)
                efetivo = int(model.trainer.batch_size)
                if efetivo != b:  # o Ultralytics 8.4 reduz o batch sozinho quando falta memória (A-16)
                    raise RuntimeError(f"out of memory: o Ultralytics reduziu o batch para {efetivo}")
                it = float(np.median(np.diff(stamps[10:])))
                mem = torch.cuda.max_memory_reserved() / 1e9
                horas = EPOCHS * (N_TRAIN / b) * it / 3600
                res.append({"batch": b, "cabe": True, "s_por_iteracao": it, "imagens_por_s": b / it,
                            "memoria_pico_gb": mem, "estimativa_treino_completo_h": horas, "iteracoes_medidas": len(stamps) - 11})
            except Exception as e:  # falta de memória
                oom = bool(re.search(r"out of memory|OutOfMemory", repr(e), re.I))
                msg = str(e) if "reduziu" in str(e) else ("falta de memória na GPU" if oom else repr(e)[:200])
                res.append({"batch": b, "cabe": False, "erro": msg.replace("out of memory: ", "falta de memória; ")})
            del model
    out = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds"), "gpu": gpu, "memoria_gpu_gb": vram,
           "modelo": args.modelo, "imgsz": cfg["imgsz"], "amp": cfg["amp"], "deterministic": cfg["deterministic"],
           "resultados": res}
    slug = re.sub(r"[^a-z0-9]+", "_", gpu.lower()).strip("_")
    nome = Path(args.modelo).stem
    if args.modelo != "yolo11x.yaml":  # D-34: os relatórios do YOLO11x continuam com o nome original
        slug += "_" + re.sub(r"[^a-z0-9]+", "_", nome.lower()).strip("_")
    RESULTS.joinpath("benchmark").mkdir(parents=True, exist_ok=True)
    save_json(out, RESULTS / "benchmark" / f"benchmark_{slug}.json", indent=1)
    md = [f"# Benchmark de treino do {re.sub(r'^yolo', 'YOLO', nome)}: {gpu} ({br(vram, 1)} GB)", "",
          f"Gerado em {out['gerado_em']} por `scripts/benchmark_gpu.py` ({args.modelo}, imgsz {cfg['imgsz']}, AMP, "
          "mesma configuração do treino real). Estimativa = 50 épocas × 9.800 imagens, sem a validação final.", ""]
    md.append(md_table(["Batch", "Cabe?", "s por iteração", "Imagens por s", "Pico de memória (GB)",
                        "Estimativa de um treino completo (h)"],
                       [[r["batch"], "sim" if r["cabe"] else f"não ({r['erro']})", r.get("s_por_iteracao", "—"),
                         r.get("imagens_por_s", "—"), r.get("memoria_pico_gb", "—"),
                         r.get("estimativa_treino_completo_h", "—")] for r in res], nd=2))
    (RESULTS / "benchmark" / f"benchmark_{slug}.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
