"""Gera as predições de um modelo treinado nas imagens de teste, no formato de resultados do COCO.

Usa o `val` do Ultralytics com save_json=True (D-13), confiança mínima de 0,05 e NMS de 0,7 (D-23) e até 300
detecções por imagem (D-12), em todas as 4.200 imagens de teste (a filtragem de imagens com mais de 100 caixas é
feita depois, no avaliador). O JSON do Ultralytics usa o nome do arquivo como image_id (007937.jpg → 7937); aqui os
IDs são trocados pelos do COCO, pelo file_name.

Também registra, como número secundário (D-13), as métricas internas do Ultralytics no teste filtrado de cada
domínio (rótulos O e rótulos N).

Saída: um JSON {"meta": {...}, "deteccoes": [...]}, lido por scripts/evaluate.py.
Uso:  .venv/bin/python scripts/predict.py --pesos runs/<nome>/weights/last.pt --saida results/avaliacao/<nome>/predicoes/O.json
      --limite N usa só as N primeiras imagens de teste (teste rápido).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import tempfile
import time
from pathlib import Path

from common import CLASSES, DATA, TREE, ann_path, load_coco, md5, save_json

os.environ.setdefault("YOLO_OFFLINE", "1")  # sem telemetria nem downloads automáticos (D-16)


def internal_metrics(m) -> dict:
    out = {k: float(v) for k, v in m.results_dict.items()}
    out["velocidade_ms_por_imagem"] = {k: float(v) for k, v in m.speed.items()}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pesos", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--conf", type=float, default=0.05)  # D-23
    ap.add_argument("--iou", type=float, default=0.7)  # D-23
    ap.add_argument("--max-det", type=int, default=300)  # D-12
    ap.add_argument("--imgsz", type=int, default=640)  # D-09
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None)
    ap.add_argument("--limite", type=int, default=0, help="usar só as N primeiras imagens de teste")
    ap.add_argument("--sem-metricas-internas", action="store_true")
    args = ap.parse_args()

    import torch
    import ultralytics
    from ultralytics import YOLO

    gt = load_coco(ann_path("O", "test"))  # O e N têm os mesmos IDs e nomes de imagem
    name2id = {im["file_name"]: im["id"] for im in gt["images"]}
    names = sorted(name2id)
    if args.limite:
        names = names[:args.limite]
    common = dict(conf=args.conf, iou=args.iou, max_det=args.max_det, imgsz=args.imgsz, batch=args.batch,
                  device=args.device, plots=False, verbose=False, exist_ok=True)
    model = YOLO(str(args.pesos))
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if args.limite:  # lista e .yaml temporários com caminhos absolutos (mantendo os links de data/ruod)
            lst = tmp / "teste.txt"
            lst.write_text("".join(f"{DATA / TREE['O'] / 'images' / 'test' / n}\n" for n in names))
            yaml = tmp / "dados.yaml"
            # train e val são obrigatórios no .yaml do Ultralytics; só o test é usado (split="test")
            yaml.write_text(f"path: {DATA / TREE['O']}\ntrain: {lst}\nval: {lst}\ntest: {lst}\nnames:\n" +
                            "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSES)))
        else:
            # Árvore de O de propósito: o Ultralytics 8.4 aumenta o max_det sozinho quando algum rótulo do conjunto
            # avaliado tem mais objetos que ele e o max_det está no valor padrão (models/yolo/detect/val.py, A-15).
            # Em O o máximo é 195 caixas por imagem, então as predições ficam com max_det = 300 (D-12); na árvore
            # de N (máximo de 943) ele subiria para 943. As imagens são as mesmas nas duas árvores.
            yaml = DATA / f"{TREE['O']}.yaml"  # test: test_all.txt (4.200 imagens)
        m = model.val(data=str(yaml), split="test", save_json=True, project=str(tmp), name="pred", **common)
        preds = json.loads((Path(m.save_dir) / "predictions.json").read_text())
        meta_val = internal_metrics(m)
        internas = {}
        if not args.sem_metricas_internas and not args.limite:
            for d in ("O", "N"):
                mi = model.val(data=str(DATA / f"{TREE[d]}_teste_filtrado.yaml"), split="test", project=str(tmp),
                               name=f"val_{d}", **common)
                internas[f"rotulos_{d}_teste_filtrado"] = internal_metrics(mi)

    dets = [{"image_id": name2id[p["file_name"]], "category_id": int(p["category_id"]),
             "bbox": [float(v) for v in p["bbox"]], "score": float(p["score"])} for p in preds]
    meta = {
        "gerado_em": dt.datetime.now().isoformat(timespec="seconds"),
        "pesos": str(args.pesos), "md5_pesos": md5(args.pesos),
        "parametros": {k: getattr(args, k) for k in ("conf", "iou", "max_det", "imgsz", "batch")},
        "imagens": sorted(name2id[n] for n in names), "n_imagens": len(names), "n_deteccoes": len(dets),
        "tempo_s": round(time.time() - t0, 1),
        "versoes": {"ultralytics": ultralytics.__version__, "torch": torch.__version__, "python": platform.python_version()},
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "metricas_internas_rotulos_O_todas_as_imagens": meta_val,
        "metricas_internas_ultralytics": internas,
    }
    save_json({"meta": meta, "deteccoes": dets}, args.saida)
    print(f"{len(dets)} detecções em {len(names)} imagens → {args.saida} ({meta['tempo_s']} s)")


if __name__ == "__main__":
    main()
