"""Reúne as evidências do achado A-13: em que escala o artigo mediu o tamanho das caixas.

A área de uma caixa em pixels depende do tamanho da imagem. O texto e as legendas do artigo dizem que as
imagens foram redimensionadas para 800×600, mas a Tabela 1 só é reproduzida em 1920×1080. Este script faz
três verificações independentes:

  1. Tabela 1: contagem por tamanho em várias escalas e na resolução original, e a faixa exata de tamanhos
     de imagem-alvo (em número de pixels) que reproduz os três números do RUOD.
  2. Figura 5: compara, barra a barra, o histograma do artigo (alturas lidas a olho no PDF) com o histograma
     replicado em 800×600 e em 1920×1080, nas mesmas 29 faixas do artigo.
  3. Eixos das Figuras 5 e 6: a maior caixa possível é a imagem inteira (480.000 px em 800×600 e
     2.073.600 px em 1920×1080); compara isso com onde termina o eixo de cada figura.

Gera também results/secao4/figuras/a13_figura5_escalas.png, com o recorte da Figura 5 do PDF quando o PDF e
o pdftoppm estão disponíveis.

Saídas: results/secao4/verificacao_a13.md e verificacao_a13.json.
Uso:  .venv/bin/python scripts/verificar_a13.py [--pdf caminho/do/artigo.pdf]
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import (  # noqa: E402
    DOMAINS, MEDIUM, RESULTS, ROOT, SIZE_ANNOT, SIZE_REF, SMALL, SPLITS, ann_path, br, load_coco, md_table,
    save_json, scale_coco, size_bin,
)

OUT = RESULTS / "secao4"
PDF_DEFAULT = ROOT.parent / "Busca3" / "RUOD-R_A_High-Fidelity_Re-Annotated_Benchmark_for_Underwater_Object_Detection.pdf"

PAPER_TAB1 = {"O": (522, 15757, 58624), "N": (73601, 86632, 103030)}
# Alturas das 29 barras de N ("New Annotations") da Figura 5 do artigo, da esquerda para a direita,
# lidas a olho no PDF renderizado (página 7). Leitura aproximada: o erro esperado é de algumas centenas.
PAPER_FIG5_N = [1500, 2900, 4900, 7200, 9600, 11800, 13200, 14400, 14900, 14600, 14600, 14600, 14700, 15000, 14400,
                14400, 13600, 12400, 10900, 8700, 7300, 5500, 4700, 3800, 3400, 3000, 2700, 2100, 1200]
# Onde terminam os eixos das figuras do artigo (leitura no PDF): a última barra da Figura 5 termina pouco antes
# de 10^6, em cerca de 4,8×10^5; na Figura 6 há pontos até cerca de 2×10^6.
PAPER_FIG5_MAX, PAPER_FIG6_MAX = 4.8e5, 2.0e6

SCALES = [(640, 480), (800, 600), (1280, 720), (1920, 1080), (2560, 1440), (3840, 2160)]
C_O, C_N, INK, INK2, GRID, SURF = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def clipped_fraction(J: dict, d: str) -> np.ndarray:
    """Área de cada caixa recortada na borda, como fração da área da imagem (independe da escala)."""
    out = []
    for s in SPLITS:
        wh = {im["id"]: (im["width"], im["height"]) for im in J[d, s]["images"]}
        for a in J[d, s]["annotations"]:
            W, H = wh[a["image_id"]]
            x, y, w, h = a["bbox"]
            w = max(0.0, min(x + w, W) - max(x, 0.0))
            h = max(0.0, min(y + h, H) - max(y, 0.0))
            out.append(w * h / (W * H))
    return np.asarray(out)


def native_areas(J: dict, d: str) -> np.ndarray:
    out = []
    for s in SPLITS:
        wh = {im["id"]: (im["width"], im["height"]) for im in J[d, s]["images"]}
        for a in J[d, s]["annotations"]:
            W, H = wh[a["image_id"]]
            x, y, w, h = a["bbox"]
            out.append(max(0.0, min(x + w, W) - max(x, 0.0)) * max(0.0, min(y + h, H) - max(y, 0.0)))
    return np.asarray(out)


def bins3(areas: np.ndarray, drop_zero: bool = True) -> tuple[int, int, int]:
    a = areas[areas > 0] if drop_zero else areas
    c = Counter(size_bin(v) for v in a)
    return c["small"], c["medium"], c["large"]


def exact_window(frac: np.ndarray, ref: tuple[int, int, int]) -> tuple[float, float]:
    """Faixa [lo, hi) de P (pixels da imagem-alvo) em que as contagens são exatamente ref.

    Com a reescala sem manter a proporção, a área vira frac × P; só o número de pixels P da imagem-alvo
    importa, não a proporção L/A. pequenos = #{frac·P < 32²}; grandes = #{frac·P >= 96²}.
    """
    A = np.sort(frac[frac > 0])
    n_small, _, n_large = ref
    k = len(A) - n_large  # número de caixas abaixo de 96²
    lo = max(SMALL / A[n_small], MEDIUM / A[k])
    hi = min(SMALL / A[n_small - 1], MEDIUM / A[k - 1])
    return float(lo), float(hi)


def paper_bins(top_area: float) -> np.ndarray:
    """Faixas logarítmicas da Figura 5 do artigo: 29 barras de 10 px até 480.000 px, com a mesma largura
    continuada até top_area (para mostrar o que ficaria fora do eixo do artigo)."""
    w = (np.log10(SIZE_REF[0] * SIZE_REF[1]) - 1) / 29
    n = int(np.ceil((np.log10(top_area) - 1) / w - 1e-9))
    return 10 ** (1 + w * np.arange(n + 1))


def crop_paper_fig5(pdf: Path) -> np.ndarray | None:
    if not pdf.exists() or shutil.which("pdftoppm") is None:
        return None
    from PIL import Image

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "250", "-png", "-f", "7", "-l", "7", "-x", "1080", "-y", "230",
                        "-W", "900", "-H", "390", str(pdf), f"{tmp}/fig5"], check=True)
        png = next(Path(tmp).glob("fig5*.png"))
        return np.asarray(Image.open(png).convert("RGB"))


def make_figure(J, pdf: Path, out: Path) -> bool:
    paper = crop_paper_fig5(pdf)
    panels = [(SIZE_REF, "Replicada com as imagens em 800×600: maior área possível = 480.000"),
              (SIZE_ANNOT, "Replicada com as imagens em 1920×1080: maior área possível = 2.073.600")]
    n = len(panels) + (paper is not None)
    fig, axs = plt.subplots(n, 1, figsize=(9, 3.7 * n), dpi=140)
    fig.patch.set_facecolor(SURF)
    axs = list(np.atleast_1d(axs))
    letters = iter("abc")
    if paper is not None:
        ax = axs.pop(0)
        ax.imshow(paper)
        ax.axis("off")
        ax.set_title(f"({next(letters)}) Figura 5 do artigo (laranja = original, verde = RUOD-R)", loc="left",
                     fontsize=11, color=INK)
    edges = paper_bins(SIZE_ANNOT[0] * SIZE_ANNOT[1])
    for ax, (tgt, lab) in zip(axs, panels):
        for d, c, name in [("N", C_N, "RUOD-R (N)"), ("O", C_O, "RUOD (O)")]:
            a = np.array([x["area"] for s in SPLITS for x in scale_coco(J[d, s], tgt)["annotations"]])
            h, _ = np.histogram(a, edges)
            ax.bar(edges[:-1], h, width=np.diff(edges), align="edge", color=c, label=name, zorder=2,
                   edgecolor=SURF, linewidth=0.6)
        mx = tgt[0] * tgt[1]
        ax.axvline(mx, color=INK, linestyle="--", linewidth=1.2, zorder=3)
        ax.text(mx, ax.get_ylim()[1] * 0.92, f"  imagem inteira\n  ({br(mx)} px)", fontsize=8.5, color=INK, va="top")
        ax.axvspan(SIZE_REF[0] * SIZE_REF[1], 3e6, color="#f0efec", zorder=1)
        ax.set_xscale("log")
        ax.set_xlim(8, 3e6)
        ax.set_facecolor(SURF)
        ax.set_title(f"({next(letters)}) {lab}", loc="left", fontsize=11, color=INK)
        ax.set_ylabel("número de caixas", color=INK2)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(color=GRID, linewidth=0.8, zorder=0)
        ax.tick_params(colors=INK2, labelsize=9)
        ax.legend(frameon=False, fontsize=9)
    axs[-1].set_xlabel("área da caixa (pixels, escala logarítmica). Faixa cinza: áreas impossíveis numa imagem "
                       "de 800×600", color=INK)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor=SURF)
    plt.close(fig)
    return paper is not None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pdf", type=Path, default=PDF_DEFAULT, help="PDF do artigo (para o recorte da Figura 5)")
    args = ap.parse_args()

    J = {(d, s): load_coco(ann_path(d, s)) for d in DOMAINS for s in SPLITS}
    R: dict = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds")}

    # 1. Tabela 1 em várias escalas
    frac = {d: clipped_fraction(J, d) for d in DOMAINS}
    tab = {}
    for L, A in SCALES:
        tab[f"{L}x{A}"] = {d: bins3(frac[d] * L * A) for d in DOMAINS}
    tab["original"] = {d: bins3(native_areas(J, d)) for d in DOMAINS}
    R["tabela1_por_escala"] = tab
    lo, hi = exact_window(frac["O"], PAPER_TAB1["O"])
    P = SIZE_ANNOT[0] * SIZE_ANNOT[1]
    R["janela_exata_O"] = {"P_min": lo, "P_max_exclusivo": hi,
                           "contem_1920x1080": tuple(tab["1920x1080"]["O"]) == PAPER_TAB1["O"],
                           "largura_relativa_pct": 100 * (hi - lo) / P}

    # 2. Figura 5 barra a barra
    edges = paper_bins(SIZE_REF[0] * SIZE_REF[1])
    fig5 = {}
    for name, tgt in (("800x600", SIZE_REF), ("1920x1080", SIZE_ANNOT)):
        a = np.array([x["area"] for s in SPLITS for x in scale_coco(J["N", s], tgt)["annotations"]])
        h, _ = np.histogram(a, edges)
        ref = np.asarray(PAPER_FIG5_N)
        fig5[name] = {"barras": h.tolist(), "correlacao": float(np.corrcoef(h, ref)[0, 1]),
                      "erro_medio_absoluto": float(np.mean(np.abs(h - ref))),
                      "caixas_fora_do_eixo_do_artigo": int(((a < edges[0]) | (a > edges[-1])).sum())}
    R["figura5"] = fig5

    # 3. Eixos das Figuras 5 e 6 × maior área possível
    axes = []
    for L, A in SCALES:
        mx = L * A
        axes.append({"escala": f"{L}x{A}", "maior_area": mx,
                     "compativel_fig5": bool(abs(np.log10(mx / PAPER_FIG5_MAX)) < 0.1),
                     "compativel_fig6": bool(mx >= 0.8 * PAPER_FIG6_MAX)})
    R["eixos"] = axes

    fig_path = OUT / "figuras" / "a13_figura5_escalas.png"
    R["figura_com_recorte_do_pdf"] = make_figure(J, args.pdf, fig_path)

    # relatório
    md = ["# Verificação do achado A-13: a escala dos tamanhos no artigo", "",
          f"Gerado em {R['gerado_em']} por `scripts/verificar_a13.py`.", "",
          "A área de uma caixa em pixels depende do tamanho da imagem. O texto e as legendas das Tabelas 1 e 8 dizem "
          "que as imagens foram redimensionadas para 800×600. Três verificações mostram em que escala cada resultado "
          "do artigo foi de fato calculado.", "",
          "## 1. Tabela 1 em várias escalas", "",
          "Caixas recortadas na borda e sem as de área zero (a regra de `anno_utils.coco.resize` dos autores com "
          "`clamp` e `drop_tiny`). A reescala não mantém a proporção, então só importa o número de pixels da imagem-alvo.", ""]
    rows = [["Artigo", *PAPER_TAB1["O"], *PAPER_TAB1["N"]]]
    rows += [[k.replace("x", "×"), *v["O"], *v["N"]] for k, v in tab.items()]
    md.append(md_table(["Escala", "O pequenos", "O médios", "O grandes", "N pequenos", "N médios", "N grandes"], rows))
    W = R["janela_exata_O"]
    md += ["", f"Os três números do RUOD (O) só saem exatamente para imagens-alvo com **{br(round(W['P_min']))} a "
               f"{br(round(W['P_max_exclusivo']))} pixels** (uma janela de {br(W['largura_relativa_pct'], 4)}% de largura). "
               f"1920×1080 = {br(P)} pixels está dentro: {'sim' if W['contem_1920x1080'] else 'NÃO'}. A janela começa "
               "exatamente em 1920 × 1080 porque há caixas que, nessa escala, têm área de exatamente 32² ou 96².", "",
           "## 2. Figura 5 barra a barra (RUOD-R)", "",
           "Alturas das 29 barras da Figura 5 do artigo lidas a olho no PDF (erro de leitura esperado: algumas "
           "centenas de caixas) × histograma replicado nas mesmas faixas (10 px a 480.000 px).", ""]
    md.append(md_table(["Escala", "Correlação com o artigo", "Erro médio absoluto (caixas)",
                        "Caixas fora do eixo do artigo"],
                       [[k.replace("x", "×"), v["correlacao"], round(v["erro_medio_absoluto"]), v["caixas_fora_do_eixo_do_artigo"]]
                        for k, v in fig5.items()]))
    md += ["", md_table(["Barra", *[str(i + 1) for i in range(len(PAPER_FIG5_N))]],
                        [["Artigo", *PAPER_FIG5_N], ["800×600", *fig5["800x600"]["barras"]],
                         ["1920×1080", *fig5["1920x1080"]["barras"]]]), "",
           "## 3. Eixos das Figuras 5 e 6", "",
           f"A maior caixa possível é a imagem inteira. No artigo, a última barra da Figura 5 termina em cerca de "
           f"{br(PAPER_FIG5_MAX, 0)} px, e a Figura 6 tem pontos até cerca de {br(PAPER_FIG6_MAX, 0)} px.", ""]
    md.append(md_table(["Escala", "Maior área possível (px)", "Compatível com o eixo da Figura 5?",
                        "Compatível com o eixo da Figura 6?"],
                       [[a["escala"].replace("x", "×"), a["maior_area"], "sim" if a["compativel_fig5"] else "não",
                         "sim" if a["compativel_fig6"] else "não"] for a in axes]))
    md += ["", "## Figura comparativa", "",
           "![Figura 5 em duas escalas](figuras/a13_figura5_escalas.png)", "",
           ("O painel (a) é o recorte da Figura 5 do PDF." if R["figura_com_recorte_do_pdf"]
            else "PDF ou pdftoppm indisponível: a figura saiu sem o recorte do artigo."), "",
           "## Conclusão", "",
           "- **Tabela 1:** calculada em 1920×1080 (a resolução da reanotação, Seção III-A), não em 800×600.",
           "- **Figura 5:** calculada em 800×600, como dizem o texto e a legenda.",
           "- **Figura 6:** calculada em 1920×1080 (pontos com área impossível em 800×600).",
           "- A Tabela 1 e a Figura 5 são a mesma análise e se contradizem no artigo: em 800×600, a Figura 5 mostra "
           "milhares de caixas do RUOD abaixo de 32² = 1.024 px, e a Tabela 1 diz 522.",
           "- A escala da Tabela 8 (mesma legenda da Tabela 1) não pode ser determinada pelos dados; ver D-15.", "",
           "## Verificação independente com a ferramenta dos autores", "",
           "Com o kit `Ali-Awad/Annotations-Toolkit` clonado em `data/raw/Annotations-Toolkit`, a mesma conta pode ser "
           "refeita sem o código desta replicação (`resize_annotations(..., to_size=(1920, 1080), clamp=True, "
           "drop_tiny=1e-9)` e contagem das áreas). Ver `docs/ACHADOS.md`, A-13."]

    save_json(R, OUT / "verificacao_a13.json", indent=1)
    (OUT / "verificacao_a13.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
