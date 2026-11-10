"""Replica a Seção IV do artigo (análise estatística das anotações, sem modelo).

Compara as anotações originais (O) com as do RUOD-R (N) nas 14.000 imagens (treino + teste):
  Tabela 1  contagem por tamanho. O texto e a legenda do artigo dizem 800×600, mas os números da tabela
            só saem com as caixas reescaladas para 1920×1080 (a resolução da reanotação), recortadas e
            sem as de área zero (A-13). As duas escalas são calculadas; a de 1920×1080 vai para o resumo.
  Figura 3  caixas por classe
  Figura 4  caixas por imagem
  Figura 5  distribuição das áreas em 800×600, como no artigo (A-13), com as mesmas 29 faixas dele
  Tabela 2  pareamento O × N a IoU >= 0,5, só entre caixas da mesma classe (D-26, D-27)
  Figura 6  IoU dos pares em função da área da caixa nova, em 1920×1080, como no artigo (A-13)
  Figura 7  matriz de confusão, com pareamento entre caixas de qualquer classe (D-27, A-09)
  Figs. 8-9 pares (TP) e caixas só em O (FP) em função do limiar de IoU
  Tabela 3  subconjunto pareado: imagens com o mesmo número de caixas e correspondência um-para-um

Pareamento (D-26): guloso por IoU decrescente; o húngaro (soma máxima de IoU) é calculado como teste de
sensibilidade. Com o guloso, os pares a um limiar t são exatamente os pares a 0,5 com IoU >= t, porque o
algoritmo percorre os candidatos na mesma ordem; por isso as Figuras 8 e 9 saem de um único pareamento.

Saídas em results/secao4/: secao4.md (reportado × replicado), secao4.json, confusao_fig7.csv,
subconjunto_pareado.json (usado depois na Tabela 5) e figuras/*.png.

Uso:  .venv/bin/python scripts/secao4.py
"""

from __future__ import annotations

import datetime as dt
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import (  # noqa: E402
    CLASSES, DOMAINS, MEDIUM, RESULTS, SIZE_ANNOT, SIZE_REF, SMALL, SPLITS, ann_path, br, iou_xywh,
    load_coco, match, md_table, save_json, scale_coco, size_bin,
)

OUT = RESULTS / "secao4"
FIG = OUT / "figuras"
THRESHOLDS = [round(0.5 + 0.05 * k, 2) for k in range(11)]  # 0,50 ... 1,00

# Valores do artigo (docs/VALORES_DO_ARTIGO.md)
P = {
    "total_texto": {"O": 74903, "N": 263263},
    "total_fig3": {"O": 74904, "N": 263279},  # impresso no centro; as classes de N somam 263.270 (A-02)
    "tab1": {"O": (522, 15757, 58624), "N": (73601, 86632, 103030)},
    "fig3": {"O": [7626, 11292, 7411, 8118, 13091, 8883, 6390, 5328, 4120, 2645],
             "N": [13069, 19799, 29194, 12763, 108960, 48636, 7091, 5664, 4198, 13896]},
    "tab2": {"tp": 66877, "tp_pct": 89.28, "fp": 8026, "fp_pct": 10.71, "fn": 196386,
             "iou_media": 0.83, "iou_mediana": 0.85},
    "fig7_diag": [6605, 10230, 6002, 7520, 12527, 6102, 6219, 5157, 4048, 2462],
    "fig7_fn": [6424, 9447, 23156, 5177, 96366, 42499, 848, 475, 134, 11431],
    "fig7_fp": [947, 1022, 1366, 499, 521, 2725, 156, 136, 54, 165],
    "fig7_fora_diag": 441,  # soma das células fora da diagonal (A-09)
    "pareado": {"imagens": 2998, "instancias": 7447, "imagens_teste": 1187},
    "tab3": {"turtle": (964, 1699, 0.94), "diver": (938, 1695, 0.91), "cuttlefish": (794, 1503, 0.94),
             "fish": (398, 735, 0.88), "jellyfish": (551, 666, 0.92), "holothurian": (184, 344, 0.80),
             "starfish": (154, 299, 0.82), "echinus": (127, 248, 0.77), "corals": (116, 175, 0.89),
             "scallop": (33, 83, 0.82)},
}

# Paleta de referência validada (skill dataviz): slot 1 = O, slot 2 = N; tinta e grade recessivas
C_O, C_N = "#2a78d6", "#eb6834"
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def style_axes(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)


def new_fig(w=8, h=4.2):
    fig, ax = plt.subplots(figsize=(w, h), dpi=160)
    fig.patch.set_facecolor(SURF)
    style_axes(ax)
    return fig, ax


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG / name, facecolor=SURF)
    plt.close(fig)


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def main() -> None:
    R: dict = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds"),
               "metodo_pareamento": "guloso por IoU decrescente, IoU >= 0,5 (D-26)"}

    # ------------------------------------------------------------------ leitura e reescalas (A-13)
    J = {(d, s): load_coco(ann_path(d, s)) for d in DOMAINS for s in SPLITS}
    S = {k: scale_coco(v, SIZE_ANNOT) for k, v in J.items()}  # 1920×1080; mesma ordem de anotações que J
    S8 = {k: scale_coco(v, SIZE_REF) for k, v in J.items()}  # 800×600, como diz a legenda do artigo

    # ------------------------------------------------------------------ Tabela 1, Figura 3, Figura 5
    areas = {d: [] for d in DOMAINS}
    per_class = {d: Counter() for d in DOMAINS}
    for (d, s), coco in S.items():
        for a in coco["annotations"]:
            areas[d].append(a["area"])
            per_class[d][a["category_id"]] += 1
    total = {d: len(areas[d]) for d in DOMAINS}
    areas8 = {d: [a["area"] for s in SPLITS for a in S8[d, s]["annotations"]] for d in DOMAINS}  # Figura 5

    def size_table(scaled, drop_zero):
        """drop_zero: descarta caixas com área zero depois do recorte, como faz a opção drop_tiny de
        anno_utils.coco.resize dos autores; é o que reproduz exatamente a Tabela 1 do RUOD (A-13)."""
        out = {}
        for d in DOMAINS:
            c = Counter(size_bin(a["area"]) for s in SPLITS for a in scaled[d, s]["annotations"]
                        if not (drop_zero and a["area"] <= 0))
            out[d] = {k: c[k] for k in ("small", "medium", "large")}
            out[d]["total"] = sum(out[d].values())
        return out

    R["tabela1"] = size_table(S, drop_zero=True)  # principal: 1920×1080, recorte, sem caixas de área zero
    R["tabela1_1920x1080_com_area_zero"] = size_table(S, drop_zero=False)
    R["tabela1_800x600"] = size_table(S8, drop_zero=False)  # o que a legenda do artigo descreve
    R["por_classe"] = {d: [per_class[d][i + 1] for i in range(len(CLASSES))] for d in DOMAINS}

    # ------------------------------------------------------------------ Figura 4: caixas por imagem
    bpi = {d: [] for d in DOMAINS}
    for (d, s), coco in J.items():
        cnt = Counter({im["id"]: 0 for im in coco["images"]})
        cnt.update(a["image_id"] for a in coco["annotations"])
        bpi[d] += list(cnt.values())
    n_imgs = len(bpi["O"])
    R["caixas_por_imagem"] = {
        d: {"sem_caixa": sum(v == 0 for v in bpi[d]), "ate_4": sum(v <= 4 for v in bpi[d]),
            "31_ou_mais": sum(v >= 31 for v in bpi[d]), "max": max(bpi[d]), "media": float(np.mean(bpi[d]))}
        for d in DOMAINS}

    # ------------------------------------------------------------------ pareamentos, imagem a imagem
    tp_ious, tp_area_new, tp_area_new8, tp_class = [], [], [], []  # pares da mesma classe a 0,5 (guloso)
    hung_ious = []
    conf = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)  # [classe em N, classe em O]
    fn_agn, fp_agn = np.zeros(len(CLASSES), int), np.zeros(len(CLASSES), int)
    paired = {s: [] for s in SPLITS}
    paired_hung = {s: [] for s in SPLITS}
    paired_inst = {s: 0 for s in SPLITS}
    paired_class_imgs, paired_class_inst = Counter(), Counter()
    paired_class_ious: dict[int, list] = {c: [] for c in range(1, len(CLASSES) + 1)}

    for s in SPLITS:
        idx = {}
        for d in DOMAINS:
            tmp = {im["id"]: [] for im in J[d, s]["images"]}
            for a, a19, a8 in zip(J[d, s]["annotations"], S[d, s]["annotations"], S8[d, s]["annotations"]):
                tmp[a["image_id"]].append((*a["bbox"], a["category_id"], a19["area"], a8["area"]))
            idx[d] = {i: np.asarray(v, dtype=np.float64).reshape(-1, 7) for i, v in tmp.items()}
        for iid in idx["O"]:
            o, n = idx["O"][iid], idx["N"][iid]
            bo, co = o[:, :4], o[:, 4].astype(int)
            bn, cn, an, an8 = n[:, :4], n[:, 4].astype(int), n[:, 5], n[:, 6]
            iou = iou_xywh(bo, bn)
            same = (co[:, None] == cn[None, :]) if iou.size else np.zeros_like(iou, bool)
            iou_cls = np.where(same, iou, 0.0)

            # Tabela 2 / Figuras 6, 8 e 9: mesma classe, guloso
            pairs = match(iou_cls, 0.5, "greedy")
            for i, j in pairs:
                tp_ious.append(iou_cls[i, j])
                tp_area_new.append(an[j])
                tp_area_new8.append(an8[j])
                tp_class.append(cn[j])
            # sensibilidade: húngaro
            hp = match(iou_cls, 0.5, "hungarian")
            hung_ious += [iou_cls[i, j] for i, j in hp]

            # Figura 7: qualquer classe, guloso
            ap = match(iou, 0.5, "greedy")
            mo, mn = {i for i, _ in ap}, {j for _, j in ap}
            for i, j in ap:
                conf[cn[j] - 1, co[i] - 1] += 1
            for j in range(len(bn)):
                if j not in mn:
                    fn_agn[cn[j] - 1] += 1
            for i in range(len(bo)):
                if i not in mo:
                    fp_agn[co[i] - 1] += 1

            # Tabela 3: subconjunto pareado
            if len(bo) == len(bn) > 0:
                if len(pairs) == len(bo):
                    paired[s].append(int(iid))
                    paired_inst[s] += len(bo)
                    for c in set(cn.tolist()):
                        paired_class_imgs[c] += 1
                    for i, j in pairs:
                        paired_class_inst[cn[j]] += 1
                        paired_class_ious[cn[j]].append(iou_cls[i, j])
                if len(hp) == len(bo):
                    paired_hung[s].append(int(iid))

    tp_ious = np.asarray(tp_ious)
    tp_area_new = np.asarray(tp_area_new)
    TP, FP, FN = len(tp_ious), total["O"] - len(tp_ious), total["N"] - len(tp_ious)
    R["tabela2"] = {"tp": TP, "fp": FP, "fn": FN, "tp_pct_de_O": pct(TP, total["O"]), "fp_pct_de_O": pct(FP, total["O"]),
                    "iou_media": float(tp_ious.mean()), "iou_mediana": float(np.median(tp_ious))}
    R["tabela2_hungaro"] = {"tp": len(hung_ious), "iou_media": float(np.mean(hung_ious)),
                            "iou_mediana": float(np.median(hung_ious))}
    R["limiares"] = [{"limiar": t, "tp": int((tp_ious >= t - 1e-12).sum())} for t in THRESHOLDS]
    for r in R["limiares"]:
        r["tp_pct_de_N"] = pct(r["tp"], total["N"])
        r["fn_pct_de_N"] = 100 - r["tp_pct_de_N"]
        r["fp_pct_de_O"] = pct(total["O"] - r["tp"], total["O"])
    R["figura7"] = {"diagonal": np.diag(conf).tolist(), "fora_da_diagonal": int(conf.sum() - np.trace(conf)),
                    "fn": fn_agn.tolist(), "fp": fp_agn.tolist(), "matriz_N_x_O": conf.tolist()}
    pi = {s: len(paired[s]) for s in SPLITS}
    R["pareado"] = {"imagens": sum(pi.values()), "imagens_treino": pi["train"], "imagens_teste": pi["test"],
                    "instancias": sum(paired_inst.values()),
                    "hungaro_imagens": sum(len(v) for v in paired_hung.values()),
                    "por_classe": {CLASSES[c - 1]: {"imagens": paired_class_imgs[c], "instancias": paired_class_inst[c],
                                                    "iou_medio": float(np.mean(paired_class_ious[c])) if paired_class_ious[c] else None}
                                   for c in range(1, len(CLASSES) + 1)}}

    # Figura 6: mediana e quartis do IoU por faixa de área (escala log)
    edges = 10 ** np.arange(1.0, 6.5, 0.25)
    fig6 = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (tp_area_new >= lo) & (tp_area_new < hi)
        if m.sum() >= 20:
            q1, q2, q3 = np.percentile(tp_ious[m], [25, 50, 75])
            fig6.append({"area_min": float(lo), "area_max": float(hi), "n": int(m.sum()), "q1": q1, "mediana": q2, "q3": q3})
    R["figura6"] = fig6
    R["figura6_decadas"] = {}
    tp_area_new8 = np.asarray(tp_area_new8)
    for lo, hi in [(1e2, 1e3), (1e3, 1e4), (1e4, 1e5), (1e5, 1e6)]:
        key = f"{lo:.0e}-{hi:.0e}"
        R["figura6_decadas"][key] = {}
        for esc, arr in (("1920x1080", tp_area_new), ("800x600", tp_area_new8)):
            m = (arr >= lo) & (arr < hi)
            R["figura6_decadas"][key][esc] = {"n": int(m.sum()),
                                              "mediana": float(np.median(tp_ious[m])) if m.any() else None}
    R["figura5_quantis_area_800x600"] = {d: {q: float(np.percentile(areas8[d], q)) for q in (1, 10, 50, 90)}
                                         for d in DOMAINS}

    # ------------------------------------------------------------------ gravação dos dados
    OUT.mkdir(parents=True, exist_ok=True)
    save_json(R, OUT / "secao4.json", indent=1)
    save_json({"descricao": "Imagens em que O e N têm o mesmo número de caixas e todas pareiam um-para-um "
                            "(IoU >= 0,5, mesma classe, pareamento guloso). IDs por partição (Tabela 3 / Tabela 5).",
               "train": sorted(paired["train"]), "test": sorted(paired["test"])}, OUT / "subconjunto_pareado.json")
    with open(OUT / "confusao_fig7.csv", "w") as f:
        f.write("N\\O," + ",".join(CLASSES) + ",FN\n")
        for r, name in enumerate(CLASSES):
            f.write(name + "," + ",".join(map(str, conf[r])) + f",{fn_agn[r]}\n")
        f.write("FP," + ",".join(map(str, fp_agn)) + ",\n")

    figures(R, bpi, areas8, tp_ious, tp_area_new, conf, fn_agn, fp_agn, total)
    report(R, total)


# ---------------------------------------------------------------------- figuras


def figures(R, bpi, areas, tp_ious, tp_area_new, conf, fn_agn, fp_agn, total):
    n_imgs = len(bpi["O"])

    # Figura 4: % de imagens por número de caixas (1 a 30 e 31+)
    fig, ax = new_fig(9, 4.2)
    x = np.arange(1, 32)
    for k, (d, c, lab) in enumerate([("O", C_O, "RUOD (O)"), ("N", C_N, "RUOD-R (N)")]):
        cnt = Counter(min(v, 31) for v in bpi[d] if v > 0)
        y = [pct(cnt[i], n_imgs) for i in x]
        ax.bar(x + (k - 0.5) * 0.4, y, width=0.38, color=c, label=lab, zorder=2, edgecolor=SURF, linewidth=0.6)
    ax.set_xticks(x, [str(i) for i in range(1, 31)] + ["31+"], fontsize=8)
    ax.set_xlabel("Caixas por imagem", color=INK)
    ax.set_ylabel("% das 14.000 imagens", color=INK)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK)
    ax.set_title("Caixas por imagem (replicação da Figura 4)", color=INK, fontsize=11, loc="left")
    save(fig, "fig4_caixas_por_imagem.png")

    # Figura 5: áreas com as imagens em 800×600 (como no artigo, A-13), nas mesmas 29 faixas logarítmicas
    # do artigo, de 10 px até 480.000 px (a área de uma imagem inteira de 800×600)
    fig, ax = new_fig()
    top = np.log10(SIZE_REF[0] * SIZE_REF[1])
    w = (top - 1) / 29
    bins = 10 ** np.arange(1, top + w / 2, w)
    for d, c, lab in [("N", C_N, "RUOD-R (N)"), ("O", C_O, "RUOD (O)")]:
        h, _ = np.histogram(areas[d], bins=bins)
        ax.bar(bins[:-1], h, width=np.diff(bins), align="edge", color=c, label=lab, zorder=2,
               edgecolor=SURF, linewidth=0.6)
    ax.set_xscale("log")
    for v, t in [(SMALL, "32²"), (MEDIUM, "96²")]:
        ax.axvline(v, color=INK2, linewidth=0.8, linestyle=":", zorder=3)
        ax.text(v, ax.get_ylim()[1] * 0.97, f" {t}", color=INK2, fontsize=8, va="top")
    ax.set_xlabel("Área da caixa (pixels, imagens em 800×600)", color=INK)
    ax.set_ylabel("Número de caixas", color=INK)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK)
    ax.set_title("Distribuição das áreas (replicação da Figura 5)", color=INK, fontsize=11, loc="left")
    save(fig, "fig5_areas.png")

    # Figura 6: IoU dos pares × área da caixa nova
    fig, ax = new_fig()
    rng = np.random.default_rng(0)
    sel = rng.choice(len(tp_ious), size=min(20000, len(tp_ious)), replace=False)
    ax.scatter(tp_area_new[sel], tp_ious[sel], s=2, color=C_O, alpha=0.15, linewidths=0, zorder=2,
               label="pares (amostra de 20 mil)")
    f6 = R["figura6"]
    xm = [np.sqrt(r["area_min"] * r["area_max"]) for r in f6]
    ax.fill_between(xm, [r["q1"] for r in f6], [r["q3"] for r in f6], color=C_N, alpha=0.25, linewidth=0,
                    zorder=3, label="intervalo interquartil")
    ax.plot(xm, [r["mediana"] for r in f6], color=C_N, linewidth=2, zorder=4, label="mediana")
    ax.set_xscale("log")
    ax.set_ylim(0.5, 1.0)
    for v in (SMALL, MEDIUM):
        ax.axvline(v, color=INK2, linewidth=0.8, linestyle=":")
    ax.set_xlabel("Área da caixa em N (pixels, imagens em 1920×1080)", color=INK)
    ax.set_ylabel("IoU entre a caixa de O e a de N", color=INK)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK, loc="lower right", markerscale=4)
    ax.set_title("Precisão das caixas pareadas (replicação da Figura 6)", color=INK, fontsize=11, loc="left")
    save(fig, "fig6_iou_por_area.png")

    # Figura 7: matriz de confusão (linhas = N, colunas = O) + coluna FN + linha FP
    full = np.zeros((len(CLASSES) + 1, len(CLASSES) + 1), int)
    full[:-1, :-1], full[:-1, -1], full[-1, :-1] = conf, fn_agn, fp_agn
    fig, ax = plt.subplots(figsize=(8.5, 7), dpi=160)
    fig.patch.set_facecolor(SURF)
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    cmap = LinearSegmentedColormap.from_list("azul", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
    masked = np.ma.masked_where(full == 0, full)
    im = ax.imshow(masked, cmap=cmap, norm=LogNorm(vmin=1, vmax=full.max()))
    labels = CLASSES + ["FN"]
    ax.set_xticks(range(len(labels)), CLASSES + ["FN"], rotation=45, ha="right", fontsize=8, color=INK2)
    ax.set_yticks(range(len(labels)), CLASSES + ["FP"], fontsize=8, color=INK2)
    for r in range(full.shape[0]):
        for c in range(full.shape[1]):
            if full[r, c]:
                dark = np.log(full[r, c]) > 0.55 * np.log(full.max())
                ax.text(c, r, f"{full[r, c]}", ha="center", va="center", fontsize=6.5,
                        color="#ffffff" if dark else INK)
    ax.set_xlabel("Anotação original (O)", color=INK)
    ax.set_ylabel("Anotação nova (N)", color=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04)
    cb.ax.tick_params(labelsize=8, colors=INK2)
    cb.outline.set_visible(False)
    cb.set_label("caixas (escala logarítmica)", color=INK2, fontsize=9)
    ax.set_title("Matriz de confusão a IoU ≥ 0,5, qualquer classe (replicação da Figura 7)", color=INK,
                 fontsize=11, loc="left")
    save(fig, "fig7_confusao.png")

    # Figuras 8 e 9: TP (% de N) e FP (% de O) por limiar de IoU
    fig, ax = new_fig()
    t = [r["limiar"] for r in R["limiares"]]
    ax.plot(t, [r["tp_pct_de_N"] for r in R["limiares"]], color=C_O, linewidth=2, marker="o", markersize=5,
            label="TP: caixas de N pareadas (% de N)")
    ax.plot(t, [r["fp_pct_de_O"] for r in R["limiares"]], color=C_N, linewidth=2, marker="o", markersize=5,
            label="FP: caixas de O sem par (% de O)")
    ax.axhline(pct(total["O"], total["N"]), color=INK2, linewidth=1, linestyle="--",
               label=f"total de O em relação a N ({br(pct(total['O'], total['N']), 1)}%)")
    ax.set_ylim(0, 100)
    ax.set_xticks(t, [f"{v:.2f}".replace(".", ",") for v in t], fontsize=8)
    ax.set_xlabel("Limiar de IoU", color=INK)
    ax.set_ylabel("%", color=INK)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK, loc="center left")
    ax.set_title("Pareamento por limiar de IoU (replicação das Figuras 8 e 9)", color=INK, fontsize=11, loc="left")
    save(fig, "fig8_9_limiares.png")


# ---------------------------------------------------------------------- relatório


def row(name, rep, ours, nd=3):
    if isinstance(rep, (int, float)) and isinstance(ours, (int, float)):
        diff = ours - rep
        rel = f"{br(100 * diff / rep, 2)}%" if rep else "—"
        return [name, rep, ours, round(diff, nd) if isinstance(diff, float) else diff, rel]
    return [name, rep, ours, "—", "—"]


def report(R, total):
    T1, T2, F7, PA = R["tabela1"], R["tabela2"], R["figura7"], R["pareado"]
    pc = R["por_classe"]
    i_fish, i_cor = CLASSES.index("fish"), CLASSES.index("corals")
    cpi = R["caixas_por_imagem"]
    n_imgs = 14000
    lim50 = R["limiares"][0]

    md = ["# Seção IV replicada: reportado × replicado", "",
          f"Gerado em {R['gerado_em']} por `scripts/secao4.py`. Pareamento: {R['metodo_pareamento']}.",
          "Arquivos de anotação: ver `results/verificacao/`. As diferenças de contagem herdam o achado A-02 "
          "(os arquivos publicados têm 298 caixas de N a mais do que o texto do artigo).", "",
          "## Resumo", ""]
    rows = [
        row("Total de caixas O (texto)", P["total_texto"]["O"], total["O"]),
        row("Total de caixas N (texto)", P["total_texto"]["N"], total["N"]),
        row("Total de caixas N (Figura 3, total impresso)", P["total_fig3"]["N"], total["N"]),
        row("Total de caixas N (Figura 3, soma das classes)", sum(P["fig3"]["N"]), total["N"]),
        row("Tab. 1: total O (sem caixas de área zero)", P["total_texto"]["O"], T1["O"]["total"]),
        row("Tab. 1: total N (sem caixas de área zero)", P["total_texto"]["N"], T1["N"]["total"]),
        row("Tab. 1: pequenos O (1920×1080)", P["tab1"]["O"][0], T1["O"]["small"]),
        row("Tab. 1: médios O (1920×1080)", P["tab1"]["O"][1], T1["O"]["medium"]),
        row("Tab. 1: grandes O (1920×1080)", P["tab1"]["O"][2], T1["O"]["large"]),
        row("Tab. 1: pequenos N (1920×1080)", P["tab1"]["N"][0], T1["N"]["small"]),
        row("Tab. 1: médios N (1920×1080)", P["tab1"]["N"][1], T1["N"]["medium"]),
        row("Tab. 1: grandes N (1920×1080)", P["tab1"]["N"][2], T1["N"]["large"]),
        row("Peixes O", P["fig3"]["O"][i_fish], pc["O"][i_fish]),
        row("Peixes N", P["fig3"]["N"][i_fish], pc["N"][i_fish]),
        row("Corais O", P["fig3"]["O"][i_cor], pc["O"][i_cor]),
        row("Corais N", P["fig3"]["N"][i_cor], pc["N"][i_cor]),
        row("Tab. 2: pares (TP)", P["tab2"]["tp"], T2["tp"]),
        row("Tab. 2: TP (% de O)", P["tab2"]["tp_pct"], T2["tp_pct_de_O"], 2),
        row("Tab. 2: só em O (FP)", P["tab2"]["fp"], T2["fp"]),
        row("Tab. 2: só em N (FN)", P["tab2"]["fn"], T2["fn"]),
        row("Tab. 2: IoU médio dos pares", P["tab2"]["iou_media"], T2["iou_media"], 3),
        row("Tab. 2: IoU mediano dos pares", P["tab2"]["iou_mediana"], T2["iou_mediana"], 3),
        row("Fig. 7: diagonal (pares da mesma classe)", sum(P["fig7_diag"]), sum(F7["diagonal"])),
        row("Fig. 7: fora da diagonal", P["fig7_fora_diag"], F7["fora_da_diagonal"]),
        row("Fig. 7: FP", sum(P["fig7_fp"]), sum(F7["fp"])),
        row("Fig. 7: FN", sum(P["fig7_fn"]), sum(F7["fn"])),
        row("Subconjunto pareado: imagens", P["pareado"]["imagens"], PA["imagens"]),
        row("Subconjunto pareado: instâncias", P["pareado"]["instancias"], PA["instancias"]),
        row("Subconjunto pareado: imagens de teste", P["pareado"]["imagens_teste"], PA["imagens_teste"]),
    ]
    md.append(md_table(["Medida", "Artigo", "Replicado", "Diferença", "Diferença (%)"], rows))
    md += ["", "As linhas da Tabela 1 usam as caixas reescaladas para 1920×1080, recortadas na borda e sem as de área "
               "zero, que é a regra que reproduz o artigo; a legenda dele diz 800×600 (achado A-13; as variantes estão "
               "na seção da Tabela 1).", ""]

    def ok(cond, approx=False):
        return "sim" if cond else ("aproximadamente" if approx else "**não**")

    f6 = R["figura6_decadas"]
    q6 = {round(np.log10(r["area_min"]), 2): r["mediana"] for r in R["figura6"]}  # mediana por faixa de 1/4 de década
    m3, m4, m5 = q6.get(3.0), q6.get(4.0), f6["1e+05-1e+06"]["1920x1080"]["mediana"]
    q = [
        ["Aumento de pequenos \"≈ 141×\"", f"{br(T1['N']['small'] / T1['O']['small'], 1)}×",
         ok(130 <= T1["N"]["small"] / T1["O"]["small"] <= 150)],
        ["Médios \"≈ 5,5×\"", f"{br(T1['N']['medium'] / T1['O']['medium'], 2)}×",
         ok(5.0 <= T1["N"]["medium"] / T1["O"]["medium"] <= 6.0)],
        ["Grandes \"≈ 1,8×\"", f"{br(T1['N']['large'] / T1['O']['large'], 2)}×",
         ok(1.7 <= T1["N"]["large"] / T1["O"]["large"] <= 1.9)],
        ["Total \"≈ 3,5×\"", f"{br(total['N'] / total['O'], 2)}×", ok(3.4 <= total["N"] / total["O"] <= 3.6)],
        ["Peixes: 17,5% → 41,4% do total", f"{br(pct(pc['O'][i_fish], total['O']), 1)}% → "
                                            f"{br(pct(pc['N'][i_fish], total['N']), 1)}%",
         ok(round(pct(pc["O"][i_fish], total["O"]), 1) == 17.5 and round(pct(pc["N"][i_fish], total["N"]), 1) == 41.4)],
        ["Corais: 11,9% → 18,5% do total", f"{br(pct(pc['O'][i_cor], total['O']), 1)}% → "
                                            f"{br(pct(pc['N'][i_cor], total['N']), 1)}%",
         ok(round(pct(pc["O"][i_cor], total["O"]), 1) == 11.9 and round(pct(pc["N"][i_cor], total["N"]), 1) == 18.5)],
        ["Mais da metade das imagens de O com até 4 caixas", f"{br(pct(cpi['O']['ate_4'], n_imgs), 1)}%",
         ok(pct(cpi["O"]["ate_4"], n_imgs) > 50)],
        ["Cerca de 13% das imagens de N com 31 caixas ou mais", f"{br(pct(cpi['N']['31_ou_mais'], n_imgs), 1)}%",
         ok(12.5 <= pct(cpi["N"]["31_ou_mais"], n_imgs) <= 13.5)],
        ["Fig. 8: TP nunca passa de 28% de N", f"{br(lim50['tp_pct_de_N'], 1)}% a IoU 0,5",
         ok(max(r["tp_pct_de_N"] for r in R["limiares"]) <= 28)],
        ["Fig. 9: FP ≈ 11% de O a IoU 0,5", f"{br(lim50['fp_pct_de_O'], 1)}%", ok(10 <= lim50["fp_pct_de_O"] <= 12)],
        ["Fig. 6: IoU mediano ≈ 0,65 para áreas de 10² a 10³", br(f6["1e+02-1e+03"]["1920x1080"]["mediana"], 2),
         ok(abs(f6["1e+02-1e+03"]["1920x1080"]["mediana"] - 0.65) <= 0.05)],
        ["Fig. 6: de 10³ a 10⁴ a mediana sobe e passa de 0,80", f"{br(m3, 2)} em 10³ → {br(m4, 2)} em 10⁴",
         ok(m3 < m4 and m4 >= 0.80)],
        ["Fig. 6: acima de 10⁵ a mediana passa de 0,95", f"{br(m5, 3)} (faixa de 10⁵ a 10⁶)",
         ok(m5 > 0.95, approx=m5 > 0.94)],
    ]
    md += ["### Afirmações aproximadas do texto", "",
           "Valores que o artigo dá de forma aproximada são conferidos pelo critério da própria frase, não por "
           "diferença percentual. Os aumentos vêm da Tabela 1 e as medianas, da Figura 6, as duas em 1920×1080, "
           "a escala que o artigo usou nelas (A-13). As medianas da Figura 6 por faixa de área estão na seção "
           "da Figura 6; a curva replicada acompanha a do artigo (cerca de 0,7 em 10³, 0,8 em 10⁴, 0,9 em 10⁵ e "
           "0,97 em 10⁶).", ""]
    md.append(md_table(["Afirmação do artigo", "Replicado", "Confere?"], q))
    md.append("")

    T8, TZ = R["tabela1_800x600"], R["tabela1_1920x1080_com_area_zero"]
    md += ["## Tabela 1: caixas por tamanho (achado A-13)", "",
           "O texto e a legenda do artigo dizem que as imagens foram redimensionadas para 800×600, e a Figura 5 do "
           "artigo foi de fato feita em 800×600. Mas os números da Tabela 1 só são reproduzidos com as caixas na escala "
           "de 1920×1080, a resolução usada na reanotação (Seção III-A), recortadas na borda e sem as caixas que ficam "
           "com área zero (opção `drop_tiny` de `anno_utils.coco.resize` dos autores). No RUOD, essa regra reproduz os "
           "quatro números do artigo, inclusive o total de 74.903: a caixa descartada é a da imagem com EXIF (A-05), "
           "que fica fora da imagem. Evidências em `verificacao_a13.md`.", ""]

    def t1(lab, t):
        return [lab, t["small"], t["medium"], t["large"], t["total"]]

    md.append(md_table(["Anotações", "Pequenos", "Médios", "Grandes", "Total"],
                       [["RUOD (O), artigo", *P["tab1"]["O"], P["total_texto"]["O"]],
                        t1("RUOD (O), 1920×1080, sem área zero (principal)", T1["O"]),
                        t1("RUOD (O), 1920×1080, com área zero", TZ["O"]),
                        t1("RUOD (O), 800×600 (como diz a legenda)", T8["O"]),
                        ["RUOD-R (N), artigo", *P["tab1"]["N"], P["total_texto"]["N"]],
                        t1("RUOD-R (N), 1920×1080, sem área zero (principal)", T1["N"]),
                        t1("RUOD-R (N), 1920×1080, com área zero", TZ["N"]),
                        t1("RUOD-R (N), 800×600 (como diz a legenda)", T8["N"])]))

    md += ["", "## Figura 3: caixas por classe", ""]
    md.append(md_table(["Classe", "O artigo", "O replicado", "N artigo", "N replicado", "N: % do total (replicado)"],
                       [[c, P["fig3"]["O"][i], pc["O"][i], P["fig3"]["N"][i], pc["N"][i],
                         f"{br(pct(pc['N'][i], total['N']), 1)}%"] for i, c in enumerate(CLASSES)]))

    md += ["", "## Figura 4: caixas por imagem", ""]
    md.append(md_table(["Domínio", "Sem caixa", "Até 4 caixas", "31 ou mais", "Máximo", "Média"],
                       [[d, cpi[d]["sem_caixa"], f"{br(pct(cpi[d]['ate_4'], n_imgs), 1)}%",
                         f"{br(pct(cpi[d]['31_ou_mais'], n_imgs), 1)}%", cpi[d]["max"], cpi[d]["media"]] for d in DOMAINS], nd=1))
    md += ["", "![Figura 4](figuras/fig4_caixas_por_imagem.png)", "",
           "## Figura 5: distribuição das áreas (800×600, como no artigo)", "",
           "Mesmas 29 faixas do artigo, de 10 px a 480.000 px (a área de uma imagem inteira de 800×600). A comparação "
           "barra a barra com a figura do artigo está em `verificacao_a13.md`.", "",
           "![Figura 5](figuras/fig5_areas.png)", ""]

    md += ["## Tabela 2: pareamento global a IoU ≥ 0,5 (mesma classe)", ""]
    H = R["tabela2_hungaro"]
    md.append(md_table(["", "Pares (TP)", "Só em O (FP)", "Só em N (FN)", "IoU médio", "IoU mediano"],
                       [["Artigo", f"{br(P['tab2']['tp'])} ({br(P['tab2']['tp_pct'], 2)}%)",
                         f"{br(P['tab2']['fp'])} ({br(P['tab2']['fp_pct'], 2)}%)", P["tab2"]["fn"],
                         P["tab2"]["iou_media"], P["tab2"]["iou_mediana"]],
                        ["Replicado (guloso)", f"{br(T2['tp'])} ({br(T2['tp_pct_de_O'], 2)}%)",
                         f"{br(T2['fp'])} ({br(T2['fp_pct_de_O'], 2)}%)", T2["fn"], T2["iou_media"], T2["iou_mediana"]],
                        ["Sensibilidade (húngaro)", H["tp"], total["O"] - H["tp"], total["N"] - H["tp"],
                         H["iou_media"], H["iou_mediana"]]]))

    md += ["", "## Figura 6: IoU mediano dos pares por faixa de área da caixa nova", ""]
    md.append(md_table(["Faixa de área (pixels)", "Pares (1920×1080)", "IoU mediano (1920×1080)", "Pares (800×600)",
                        "IoU mediano (800×600)"],
                       [[k.replace("e+0", "×10^"), v["1920x1080"]["n"], v["1920x1080"]["mediana"] or 0.0,
                         v["800x600"]["n"], v["800x600"]["mediana"] or 0.0] for k, v in R["figura6_decadas"].items()]))
    md += ["", "Texto do artigo: mediana de cerca de 0,65 entre 10² e 10³; acima de 0,80 entre 10³ e 10⁴; acima de 0,95 "
               "para áreas acima de 10⁵. A figura do artigo está em 1920×1080 (o eixo vai até cerca de 2×10⁶, "
               "impossível em 800×600; A-13), e a replicada também.", "", "![Figura 6](figuras/fig6_iou_por_area.png)", ""]

    md += ["## Figura 7: matriz de confusão (qualquer classe)", ""]
    md.append(md_table(["Classe", "Diagonal artigo", "Diagonal replicada", "FN artigo", "FN replicado", "FP artigo",
                        "FP replicado"],
                       [[c, P["fig7_diag"][i], F7["diagonal"][i], P["fig7_fn"][i], F7["fn"][i], P["fig7_fp"][i],
                         F7["fp"][i]] for i, c in enumerate(CLASSES)]))
    md += ["", "Matriz completa em `confusao_fig7.csv` (linhas = classe em N; colunas = classe em O).", "",
           "![Figura 7](figuras/fig7_confusao.png)", ""]

    md += ["## Figuras 8 e 9: pareamento por limiar de IoU (mesma classe)", ""]
    md.append(md_table(["Limiar", "TP", "TP (% de N)", "FN (% de N)", "FP (% de O)"],
                       [[f"{r['limiar']:.2f}".replace(".", ","), r["tp"], r["tp_pct_de_N"], r["fn_pct_de_N"],
                         r["fp_pct_de_O"]] for r in R["limiares"]], nd=1))
    md += ["", "![Figuras 8 e 9](figuras/fig8_9_limiares.png)", ""]

    md += ["## Tabela 3: subconjunto pareado", "",
           f"Imagens em que O e N têm o mesmo número de caixas e todas pareiam um-para-um (IoU ≥ 0,5, mesma classe). "
           f"Replicado: {br(PA['imagens'])} imagens ({br(PA['imagens_treino'])} de treino e {br(PA['imagens_teste'])} "
           f"de teste), {br(PA['instancias'])} instâncias. Com o pareamento húngaro: {br(PA['hungaro_imagens'])} imagens. "
           f"Lista de IDs em `subconjunto_pareado.json`.", ""]
    md.append(md_table(["Classe", "Imagens artigo", "Imagens replicado", "Instâncias artigo", "Instâncias replicado",
                        "IoU médio artigo", "IoU médio replicado"],
                       [[c, P["tab3"][c][0], PA["por_classe"][c]["imagens"], P["tab3"][c][1],
                         PA["por_classe"][c]["instancias"], P["tab3"][c][2], PA["por_classe"][c]["iou_medio"] or 0.0]
                        for c in sorted(P["tab3"], key=lambda k: -P["tab3"][k][0])], nd=2))

    (OUT / "secao4.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
