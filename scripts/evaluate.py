"""Avalia os dois modelos (treinado em O e treinado em N) e replica as Tabelas 4 a 9 do artigo (YOLOv11).

Entradas: as predições de cada modelo nas imagens de teste, geradas por scripts/predict.py (formato de resultados
do COCO, com os IDs de imagem do COCO). O gabarito são os JSONs publicados, sem alteração (D-08), sem as imagens
com mais de 100 caixas do respectivo domínio (D-06). Avaliador: pycocotools/COCOeval (D-13).

  Tabela 4  mesmo domínio: O→O e N→N
  Tabela 6  domínio cruzado: O→N (modelo de O testado em N) e N→O
            precisão e recall a IoU 0,5 sobre todas as detecções com confiança >= 0,05, média por classe,
            com o valor global (micro) ao lado (D-14, A-10); mAP50 e mAP50-95 do COCOeval
  Tabela 5  subconjunto pareado (imagens de teste de results/secao4/subconjunto_pareado.json): O→O' e N→N'
  Tabela 7  O*: falsos positivos do O→O que casam (IoU >= 0,5, mesma classe) com uma caixa de N viram
            verdadeiros positivos; a caixa de N é acrescentada ao gabarito O*. Taxa de virada = viradas / FP.
            Principal: cada caixa de N valida no máximo uma detecção (detecções em ordem de confiança).
            Variantes: sem exclusividade (contagem literal) e estrita (ignora caixas de N já pareadas com uma
            caixa de O na Seção IV, isto é, objetos que o RUOD já tinha anotado).
  Tabela 8  mAP por tamanho em O→O e N→N, em 800×600 (principal), 1920×1080 e resolução original (D-15, A-13)
  Tabela 9  mAP de pequenos nas 30% imagens de teste com menor UIQM (results/uiqm/subconjunto_uiqm.json, D-20)

Saídas em --saida: avaliacao.md (artigo × replicado) e avaliacao.json.
Uso:  .venv/bin/python scripts/evaluate.py --pred-O <O.json> --pred-N <N.json> --saida results/avaliacao/<nome>
      --modelo YOLO26x  outro modelo (D-34): muda só o título e os rótulos do relatório; os valores do artigo
                        continuam os do YOLOv11, como referência. O avaliacao.json não muda.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from pycocotools.cocoeval import COCOeval

from common import (
    CLASSES, RESULTS, SIZE_ANNOT, SIZE_REF, ann_path, br, coco_from_dict, filter_max_boxes, iou_xywh, load_coco,
    match_annotations, boxes_by_image, md_table, quiet, save_json, scale_coco, scale_dets, subset_images,
)

SCALES = {"800x600": SIZE_REF, "1920x1080": SIZE_ANNOT, "original": None}  # D-15: 800×600 é a principal
PAPER = {  # YOLOv11 no artigo (docs/VALORES_DO_ARTIGO.md)
    "O→O": {"P": 0.559, "R": 0.898, "mAP50": 0.861, "mAP50_95": 0.630},
    "N→N": {"P": 0.269, "R": 0.854, "mAP50": 0.786, "mAP50_95": 0.584},
    "N→O": {"P": 0.131, "R": 0.925, "mAP50": 0.759, "mAP50_95": 0.530},
    "O→N": {"P": 0.656, "R": 0.504, "mAP50": 0.632, "mAP50_95": 0.442},
    "O→O'": {"mAP50_95": 0.684}, "N→N'": {"mAP50_95": 0.693},
    "O→O*": {"taxa_de_virada": 0.381, "P": 0.725, "R": 0.918, "mAP50": 0.900, "mAP50_95": 0.621},
    "tab8": {"O→O": (0.257, 0.512, 0.732), "N→N": (0.242, 0.533, 0.738)},
    "tab9": {"O→O↓": 0.277, "N→N↓": 0.280},
}


# ---------------------------------------------------------------------- COCOeval e precisão/recall


def precision_recall(E: COCOeval, t_idx: int = 0) -> dict:
    """Precisão e recall a IoU = iouThrs[t_idx] (0,5), área "all", até maxDets[-1] detecções por classe e imagem.

    TP = detecção casada pelo COCOeval; FP = detecção não casada; nGT = caixas do gabarito não ignoradas.
    Média por classe (macro): P entre as classes com detecções, R entre as classes com gabarito (D-14).
    """
    p = E.params
    area_all = p.areaRng[p.areaRngLbl.index("all")]
    tp, fp, ngt = defaultdict(int), defaultdict(int), defaultdict(int)
    for e in E.evalImgs:
        if e is None or e["aRng"] != area_all:
            continue
        c = e["category_id"]
        dtm = np.asarray(e["dtMatches"])[t_idx] if len(e["dtIds"]) else np.zeros(0)
        dig = np.asarray(e["dtIgnore"])[t_idx].astype(bool) if len(e["dtIds"]) else np.zeros(0, bool)
        gig = np.asarray(e["gtIgnore"]).astype(bool)
        tp[c] += int(((dtm > 0) & ~dig).sum())
        fp[c] += int(((dtm == 0) & ~dig).sum())
        ngt[c] += int((~gig).sum())
    per = {}
    for c in p.catIds:
        per[CLASSES[c - 1]] = {"TP": tp[c], "FP": fp[c], "nGT": ngt[c],
                               "P": tp[c] / (tp[c] + fp[c]) if tp[c] + fp[c] else None,
                               "R": tp[c] / ngt[c] if ngt[c] else None}
    Ps = [v["P"] for v in per.values() if v["P"] is not None]
    Rs = [v["R"] for v in per.values() if v["R"] is not None]
    TP, FP, NG = sum(tp.values()), sum(fp.values()), sum(ngt.values())
    return {"P": float(np.mean(Ps)) if Ps else 0.0, "R": float(np.mean(Rs)) if Rs else 0.0,
            "P_micro": TP / (TP + FP) if TP + FP else 0.0, "R_micro": TP / NG if NG else 0.0,
            "TP": TP, "FP": FP, "nGT": NG, "por_classe": per}


def run_cocoeval(gt: dict, dets: list[dict]) -> tuple[COCOeval | None, dict]:
    img_ids = sorted(im["id"] for im in gt["images"])
    keep = set(img_ids)
    dets = [d for d in dets if d["image_id"] in keep]
    out = {"imagens": len(img_ids), "caixas_gabarito": len(gt["annotations"]), "deteccoes": len(dets)}
    if not dets or not gt["annotations"]:
        return None, out | {"mAP50_95": 0.0, "mAP50": 0.0, "P": 0.0, "R": 0.0}
    cgt = coco_from_dict(gt)
    cdt = quiet(cgt.loadRes, copy.deepcopy(dets))
    E = COCOeval(cgt, cdt, "bbox")
    E.params.imgIds = img_ids
    quiet(E.evaluate)
    quiet(E.accumulate)
    quiet(E.summarize)
    s = [float(v) for v in E.stats]
    out |= {"mAP50_95": s[0], "mAP50": s[1], "mAP75": s[2], "mAP_small": s[3], "mAP_medium": s[4],
            "mAP_large": s[5], "AR100": s[8]}
    out |= precision_recall(E)
    return E, out


def native(gt: dict) -> dict:
    out = copy.deepcopy(gt)
    for a in out["annotations"]:
        a["area"] = a["bbox"][2] * a["bbox"][3]
    return out


def at_scale(gt: dict, dets: list[dict], scale) -> tuple[dict, list[dict]]:
    if scale is None:
        return native(gt), dets
    return scale_coco(gt, scale), scale_dets(dets, gt["images"], scale)


# ---------------------------------------------------------------------- O* e taxa de virada (Tabela 7)


def flip_analysis(E: COCOeval, gt_O: dict, gt_N: dict, dets_O: list[dict]) -> dict:
    p = E.params
    area_all = p.areaRng[p.areaRngLbl.index("all")]
    fps = []  # (confiança, imagem, classe, caixa) de cada falso positivo do O→O a IoU 0,5
    for e in E.evalImgs:
        if e is None or e["aRng"] != area_all or not len(e["dtIds"]):
            continue
        dtm, dig = np.asarray(e["dtMatches"])[0], np.asarray(e["dtIgnore"])[0].astype(bool)
        for k, did in enumerate(e["dtIds"]):
            if not dig[k] and dtm[k] == 0:
                fps.append((e["dtScores"][k], e["image_id"], e["category_id"], E.cocoDt.anns[did]["bbox"]))
    fps.sort(key=lambda t: -t[0])

    nb = boxes_by_image(gt_N)
    ob = boxes_by_image(gt_O)
    already = {}  # caixas de N já pareadas com uma caixa de O (Seção IV), por imagem — variante estrita
    for iid in {f[1] for f in fps}:
        already[iid] = {j for _, j, _ in match_annotations(ob[iid], nb[iid], 0.5, class_aware=True)}

    def count(exclusive: bool, strict: bool):
        used, added, n = set(), [], 0
        for _, iid, cat, bbox in fps:
            bn, cn = nb.get(iid, (np.zeros((0, 4)), np.zeros(0, int)))
            cand = np.nonzero(cn == cat)[0]
            if strict:
                cand = np.array([j for j in cand if j not in already.get(iid, set())], int)
            if exclusive:
                cand = np.array([j for j in cand if (iid, j) not in used], int)
            if not len(cand):
                continue
            ious = iou_xywh(np.asarray([bbox], float), bn[cand])[0]
            k = int(np.argmax(ious))
            if ious[k] >= 0.5:
                n += 1
                j = int(cand[k])
                if (iid, j) not in used:
                    used.add((iid, j))
                    added.append({"image_id": iid, "category_id": int(cat), "bbox": [float(v) for v in bn[j]]})
        return n, added

    n_main, added = count(exclusive=True, strict=False)
    n_lit, _ = count(exclusive=False, strict=False)
    n_strict, _ = count(exclusive=True, strict=True)
    ostar = copy.deepcopy(gt_O)
    nid = max(a["id"] for a in ostar["annotations"]) + 1
    for k, a in enumerate(added):
        x, y, w, h = a["bbox"]
        ostar["annotations"].append({**a, "id": nid + k, "area": w * h, "iscrowd": 0})
    _, m = run_cocoeval(ostar, dets_O)
    nfp = len(fps)
    return {"FP_O→O": nfp, "viradas": n_main, "taxa_de_virada": n_main / nfp if nfp else 0.0,
            "taxa_sem_exclusividade": n_lit / nfp if nfp else 0.0,
            "taxa_estrita": n_strict / nfp if nfp else 0.0, "caixas_acrescentadas": len(added), **m}


# ---------------------------------------------------------------------- principal


def load_preds(path: Path) -> tuple[list[dict], list[int], dict]:
    with open(path) as f:
        d = json.load(f)
    return d["deteccoes"], d["meta"]["imagens"], d["meta"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred-O", type=Path, required=True, help="predições do modelo treinado em O (predict.py)")
    ap.add_argument("--pred-N", type=Path, required=True, help="predições do modelo treinado em N (predict.py)")
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--pareado", type=Path, default=RESULTS / "secao4" / "subconjunto_pareado.json")
    ap.add_argument("--uiqm", type=Path, default=RESULTS / "uiqm" / "subconjunto_uiqm.json")
    ap.add_argument("--uiqm-variante", default="256", help="variante do UIQM usada na Tabela 9 (D-20)")
    ap.add_argument("--modelo", default="YOLOv11", help="nome do modelo no relatório (D-34)")
    args = ap.parse_args()

    dO, imgsO, metaO = load_preds(args.pred_O)
    dN, imgsN, metaN = load_preds(args.pred_N)
    U = sorted(set(imgsO) & set(imgsN))
    GO = subset_images(load_coco(ann_path("O", "test")), U)
    GN = subset_images(load_coco(ann_path("N", "test")), U)
    fO, dropO = filter_max_boxes(GO)  # D-06
    fN, dropN = filter_max_boxes(GN)
    R: dict = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds"),
               "predicoes": {"O": str(args.pred_O), "N": str(args.pred_N)},
               "modelos": {"O": metaO.get("pesos"), "N": metaN.get("pesos")},
               "imagens_avaliadas": len(U), "removidas_mais_de_100": {"O": len(dropO), "N": len(dropN)}}

    # Tabelas 4 e 6
    sc = {}
    E_oo, sc["O→O"] = run_cocoeval(fO, dO)
    _, sc["N→N"] = run_cocoeval(fN, dN)
    _, sc["O→N"] = run_cocoeval(fN, dO)
    _, sc["N→O"] = run_cocoeval(fO, dN)
    R["cenarios"] = sc

    # Tabela 5: subconjunto pareado
    par = set(json.loads(args.pareado.read_text())["test"]) if args.pareado.exists() else set()
    _, R["O→O'"] = run_cocoeval(subset_images(fO, par), dO)
    _, R["N→N'"] = run_cocoeval(subset_images(fN, par), dN)

    # Tabela 7: O*
    R["O→O*"] = flip_analysis(E_oo, fO, GN, dO) if E_oo is not None else {}

    # Tabela 8: tamanhos em três escalas
    R["tamanhos"] = {}
    for name, scale in SCALES.items():
        R["tamanhos"][name] = {}
        for key, gt, dets in (("O→O", fO, dO), ("N→N", fN, dN)):
            g, d = at_scale(gt, dets, scale)
            _, m = run_cocoeval(g, d)
            R["tamanhos"][name][key] = {k: m.get(k) for k in ("mAP50_95", "mAP_small", "mAP_medium", "mAP_large")}

    # Tabela 9: 30% piores pelo UIQM
    R["uiqm"] = {}
    if args.uiqm.exists():  # todas as variantes do UIQM (A-14); a principal é --uiqm-variante (D-20)
        U9 = json.loads(args.uiqm.read_text())
        R["uiqm_principal"] = args.uiqm_variante
        for var, ids in U9["variantes"].items():
            low = set(ids)
            v = R["uiqm"][var] = {"caixas_no_subconjunto": {
                "O": len(subset_images(fO, low)["annotations"]), "N": len(subset_images(fN, low)["annotations"]),
                "imagens_O": len(subset_images(fO, low)["images"]), "imagens_N": len(subset_images(fN, low)["images"])}}
            for name, scale in SCALES.items():
                v[name] = {}
                for key, gt, dets in (("O→O↓", fO, dO), ("N→N↓", fN, dN)):
                    g, d = at_scale(subset_images(gt, low), dets, scale)
                    _, m = run_cocoeval(g, d)
                    v[name][key] = m.get("mAP_small")

    args.saida.mkdir(parents=True, exist_ok=True)
    save_json(R, args.saida / "avaliacao.json", indent=1)
    (args.saida / "avaliacao.md").write_text(report(R, args.modelo))
    print(report(R, args.modelo))


def report(R: dict, modelo: str = "YOLOv11") -> str:
    def f(v, nd=3):
        return "—" if v is None or (isinstance(v, float) and v < 0) else br(float(v), nd)

    def d(rep, ours):
        return "—" if rep is None or ours is None or ours < 0 else br(float(ours) - rep, 3)

    # D-34: com outro modelo, as colunas "artigo" continuam com os valores do YOLOv11, como referência
    rot, Rot = ("replicado", "Replicado") if modelo == "YOLOv11" else (modelo, modelo)
    titulo = ("# Avaliação dos modelos: artigo × replicado (YOLOv11)" if modelo == "YOLOv11"
              else f"# Avaliação do {modelo}: referência do artigo (YOLOv11) × {modelo}")
    sc = R["cenarios"]
    md = [titulo, "",
          f"Gerado em {R['gerado_em']} por `scripts/evaluate.py`. Imagens de teste avaliadas: {br(R['imagens_avaliadas'])} "
          f"(sem as imagens com mais de 100 caixas: {R['removidas_mais_de_100']['O']} em O e "
          f"{R['removidas_mais_de_100']['N']} em N). Modelos: O = `{R['modelos']['O']}`, N = `{R['modelos']['N']}`.", "",
          "Precisão (P) e recall (R): IoU 0,5, todas as detecções com confiança ≥ 0,05, média por classe (D-14); "
          "entre parênteses, o valor global. mAP: COCOeval (D-13).", ""]
    if modelo != "YOLOv11":
        md += [f"O artigo não avalia o {modelo}: as colunas \"artigo\" trazem os valores do YOLOv11, só como referência "
               "(D-33). A comparação com o YOLO11x replicado está em `scripts/comparar_modelos.py`.", ""]
    md += ["## Tabelas 4 e 6: mesmo domínio e domínio cruzado", ""]
    rows = []
    for k in ("O→O", "N→N", "N→O", "O→N"):
        m, p = sc[k], PAPER[k]
        rows.append([k, f(p["P"]), f"{f(m.get('P'))} ({f(m.get('P_micro'))})", f(p["R"]),
                     f"{f(m.get('R'))} ({f(m.get('R_micro'))})", f(p["mAP50"]), f(m.get("mAP50")),
                     f(p["mAP50_95"]), f(m.get("mAP50_95")), d(p["mAP50_95"], m.get("mAP50_95"))])
    md.append(md_table(["Cenário", "P artigo", f"P {rot}", "R artigo", f"R {rot}", "mAP50 artigo",
                        f"mAP50 {rot}", "mAP50-95 artigo", f"mAP50-95 {rot}", "Dif. mAP50-95"], rows))
    md += ["", "## Tabela 5: subconjunto pareado (mAP50-95)", ""]
    md.append(md_table(["Cenário", "Imagens", "Artigo", Rot, "Diferença"],
                       [[k, R[k].get("imagens", 0), f(PAPER[k]["mAP50_95"]), f(R[k].get("mAP50_95")),
                         d(PAPER[k]["mAP50_95"], R[k].get("mAP50_95"))] for k in ("O→O'", "N→N'")]))
    o = R.get("O→O*", {})
    if o:
        p = PAPER["O→O*"]
        md += ["", "## Tabela 7: teste aumentado O*", "",
               f"Falsos positivos do O→O a IoU 0,5: {br(o['FP_O→O'])}; viradas: {br(o['viradas'])} "
               f"(caixas de N acrescentadas ao gabarito: {br(o['caixas_acrescentadas'])}).", ""]
        md.append(md_table(["", "Taxa de virada", "P", "R", "mAP50", "mAP50-95"],
                           [["Artigo", f"{br(100 * p['taxa_de_virada'], 1)}%", f(p["P"]), f(p["R"]), f(p["mAP50"]),
                             f(p["mAP50_95"])],
                            [Rot, f"{br(100 * o['taxa_de_virada'], 1)}%", f"{f(o.get('P'))} ({f(o.get('P_micro'))})",
                             f"{f(o.get('R'))} ({f(o.get('R_micro'))})", f(o.get("mAP50")), f(o.get("mAP50_95"))]]))
        md += ["", f"Variantes da taxa de virada: sem exclusividade {br(100 * o['taxa_sem_exclusividade'], 1)}%; "
                   f"estrita (sem objetos que o RUOD já tinha) {br(100 * o['taxa_estrita'], 1)}%.",
               f"Conferência (A-10): P + taxa × (1 − P) com os valores micro do O→O = "
               f"{f(sc['O→O'].get('P_micro', 0) + o['taxa_de_virada'] * (1 - sc['O→O'].get('P_micro', 0)))}; "
               f"P micro medido em O* = {f(o.get('P_micro'))}."]
    md += ["", "## Tabela 8: mAP50-95 por tamanho (D-15; 800×600 é a escala principal)", ""]
    rows = []
    for name, v in R["tamanhos"].items():
        for k in ("O→O", "N→N"):
            m = v[k]
            ps, pm, pl = PAPER["tab8"][k]
            rows.append([name.replace("x", "×"), k, f(ps), f(m["mAP_small"]), f(pm), f(m["mAP_medium"]), f(pl),
                         f(m["mAP_large"]), f(m["mAP50_95"])])
    md.append(md_table(["Escala", "Cenário", "Pequenos artigo", "Pequenos", "Médios artigo", "Médios",
                        "Grandes artigo", "Grandes", "mAP50-95 (deve ser igual nas três escalas)"], rows))
    u = R.get("uiqm", {})
    if u:
        md += ["", "## Tabela 9: mAP de pequenos nas 30% imagens com menor UIQM (D-20, A-14)", "",
               f"Variante principal: {R['uiqm_principal']}. Artigo: 1.260 imagens com 7.182 caixas em O e 14.702 em N.", ""]
        rows = []
        for var, v in u.items():
            c = v["caixas_no_subconjunto"]
            for name in SCALES:
                rows.append([var, name.replace("x", "×"), f"{br(c['imagens_O'])} / {br(c['imagens_N'])}",
                             f"{br(c['O'])} / {br(c['N'])}", f(PAPER["tab9"]["O→O↓"]), f(v[name]["O→O↓"]),
                             f(PAPER["tab9"]["N→N↓"]), f(v[name]["N→N↓"])])
        md.append(md_table(["UIQM", "Escala", "Imagens O / N", "Caixas O / N", "O→O↓ artigo", "O→O↓", "N→N↓ artigo",
                            "N→N↓"], rows))
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    main()
