"""Testes do avaliador (scripts/evaluate.py) com predições sintéticas de resultado conhecido, sem modelo.

  1. Gabarito como predição: o próprio gabarito de O, com confiança 1, avaliado contra O.
     Esperado: mAP50-95 = 1, P = R = 1 e nenhum falso positivo.
  2. Taxa de virada: as caixas de N (sem as degeneradas) usadas como "predições" de um modelo e avaliadas contra O.
     Toda detecção que não casa com O é uma caixa de N, então casa consigo mesma em N. Esperado: taxa de virada = 100%
     e precisão global em O* = 1.
  3. Invariância de escala: caixas de O com ruído e confianças aleatórias. O IoU não muda quando as caixas e as
     imagens são reescaladas juntas, então o mAP50-95 tem que ser praticamente o mesmo em 800×600, 1920×1080 e na
     resolução original (só o recorte de caixas fora da borda pode mudar algo); o mAP de pequenos muda com a escala.

Saída: results/avaliacao/teste_avaliador.md. Termina com código 1 se algum teste falhar.
Uso:  .venv/bin/python scripts/testar_avaliador.py
"""

from __future__ import annotations

import sys

import numpy as np

from common import RESULTS, ann_path, br, filter_max_boxes, load_coco, md_table
from evaluate import SCALES, at_scale, flip_analysis, run_cocoeval


def as_dets(coco: dict, score=None, rng=None) -> list[dict]:
    out = []
    for a in coco["annotations"]:
        s = 1.0 if score is None else float(rng.uniform(0.05, 1.0))
        out.append({"image_id": a["image_id"], "category_id": a["category_id"], "bbox": list(a["bbox"]), "score": s})
    return out


def main() -> None:
    GO, _ = filter_max_boxes(load_coco(ann_path("O", "test")))
    GN_all = load_coco(ann_path("N", "test"))
    rows, ok_all = [], True

    def check(name, cond, detail):
        nonlocal ok_all
        ok_all &= bool(cond)
        rows.append([name, "passou" if cond else "**FALHOU**", detail])
        print(f"[{'ok' if cond else 'FALHOU'}] {name}: {detail}")

    # 1. gabarito como predição
    _, m = run_cocoeval(GO, as_dets(GO))
    check("1. Gabarito de O como predição",
          abs(m["mAP50_95"] - 1) < 1e-9 and abs(m["P"] - 1) < 1e-9 and abs(m["R"] - 1) < 1e-9 and m["FP"] == 0,
          f"mAP50-95 = {br(m['mAP50_95'], 4)}, P = {br(m['P'], 4)}, R = {br(m['R'], 4)}, FP = {m['FP']}")

    # 2. caixas de N como predições avaliadas contra O
    # as 3 caixas degeneradas do teste de N (largura ou altura 0, A-07) ficam de fora: com área zero, o IoU delas é
    # 0 até consigo mesmas, então nunca "viram" (na primeira execução, a taxa deu 99,99% exatamente por causa delas)
    N_on_O = [d for d in as_dets(GN_all) if d["image_id"] in {im["id"] for im in GO["images"]}
              and d["bbox"][2] > 0 and d["bbox"][3] > 0]
    E, m = run_cocoeval(GO, N_on_O)
    fl = flip_analysis(E, GO, GN_all, N_on_O)
    check("2. Caixas de N como predição contra O (taxa de virada)",
          abs(fl["taxa_de_virada"] - 1) < 1e-9 and fl["P_micro"] > 0.999,
          f"FP = {br(fl['FP_O→O'])}, viradas = {br(fl['viradas'])}, taxa = {br(100 * fl['taxa_de_virada'], 2)}%, "
          f"P micro em O* = {br(fl['P_micro'], 4)} (antes: {br(m['P_micro'], 4)}); estrita = "
          f"{br(100 * fl['taxa_estrita'], 2)}%")

    # 3. invariância de escala
    rng = np.random.default_rng(0)
    noisy = []
    wh = {im["id"]: (im["width"], im["height"]) for im in GO["images"]}
    for d in as_dets(GO, score="aleatória", rng=rng):
        x, y, w, h = d["bbox"]
        W, H = wh[d["image_id"]]
        dx, dy = rng.normal(0, 0.08) * w, rng.normal(0, 0.08) * h
        sw, sh = np.exp(rng.normal(0, 0.1)), np.exp(rng.normal(0, 0.1))
        nw, nh = w * sw, h * sh
        nx = min(max(x + dx + (w - nw) / 2, 0), W - nw)
        ny = min(max(y + dy + (h - nh) / 2, 0), H - nh)
        d["bbox"] = [nx, ny, nw, nh]
        noisy.append(d)
    res = {}
    for name, scale in SCALES.items():
        g, dd = at_scale(GO, noisy, scale)
        _, res[name] = run_cocoeval(g, dd)
    maps = [res[k]["mAP50_95"] for k in SCALES]
    smalls = [res[k]["mAP_small"] for k in SCALES]
    check("3. Invariância de escala do mAP50-95",
          max(maps) - min(maps) < 0.005,
          "mAP50-95 = " + " / ".join(f"{k.replace('x', '×')}: {br(v, 4)}" for k, v in zip(SCALES, maps)) +
          "; mAP pequenos = " + " / ".join(f"{br(v, 3)}" for v in smalls))

    out = RESULTS / "avaliacao"
    out.mkdir(parents=True, exist_ok=True)
    (out / "teste_avaliador.md").write_text(
        "# Testes do avaliador\n\nGerado por `scripts/testar_avaliador.py` (predições sintéticas, sem modelo).\n\n"
        + md_table(["Teste", "Resultado", "Detalhe"], rows) + "\n")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
