"""Figuras da comparação artigo (YOLOv11) × YOLO11x replicado × YOLO26x, a partir dos avaliacao.json.

Gráficos de pontos (não de barras): as diferenças entre os modelos são da ordem de 0,01, e barras começando do zero
as esconderiam. Cada série tem cor e formato de marcador próprios (legível em impressão sem cor). Os valores exatos
estão nas tabelas de results/avaliacao/comparacao_yolo11x_yolo26x.md.

  fig1_map.png                 mAP50 e mAP50-95 nos 4 cenários (Tabelas 4 e 6)
  fig2_precisao_recall.png     precisão e recall (média por classe, D-14) nos 4 cenários
  fig3_variacao_O_para_N.png   variação de O→O para N→N em cada análise (Tabelas 4, 5, 8 e 9)
  fig4_pequenos_por_escala.png variação do mAP de pequenos de O→O para N→N em cada escala (A-19)

Saída: results/figuras/ (as figuras e figuras.md, com as legendas).
Uso:  cd scripts && ../.venv/bin/python figuras_comparacao.py
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from common import RESULTS, br  # noqa: E402
from evaluate import PAPER  # noqa: E402

SAIDA = RESULTS / "figuras"
CENARIOS = ("O→O", "N→N", "N→O", "O→N")
ESCALAS = {"800x600": "800×600 (principal)", "1920x1080": "1920×1080", "original": "resolução original"}

# Paleta de referência (slots 1 a 3, validados para daltonismo em qualquer par) e tintas de texto
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"
SERIES = {  # nome: (cor, marcador)
    "Artigo (YOLOv11)": ("#2a78d6", "o"),
    "YOLO11x (replicado)": ("#eb6834", "s"),
    "YOLO26x": ("#1baf7a", "D"),
}


def estilo(ax, titulo: str, rotulo_x: str) -> None:
    ax.set_facecolor(SURFACE)
    ax.set_title(titulo, loc="left", fontsize=11, color=INK, pad=8)
    ax.set_xlabel(rotulo_x, fontsize=9, color=INK2)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: br(v, 2)))


def pontos(ax, linhas: list[str], valores: dict[str, list[float | None]]) -> None:
    """Uma linha por item; os modelos levemente deslocados na vertical para não se sobreporem."""
    n = len(valores)
    for k, (nome, vals) in enumerate(valores.items()):
        cor, mk = SERIES[nome]
        dy = (k - (n - 1) / 2) * 0.22
        ys = [i + dy for i, v in enumerate(vals) if v is not None]
        xs = [v for v in vals if v is not None]
        ax.scatter(xs, ys, s=58, color=cor, marker=mk, edgecolors=SURFACE, linewidths=1.2, zorder=3)
    ax.set_yticks(range(len(linhas)), linhas)
    ax.set_ylim(len(linhas) - 0.5, -0.5)


def legenda(fig, nomes) -> None:
    alcas = [Line2D([], [], linestyle="", marker=SERIES[n][1], markersize=8, color=SERIES[n][0],
                    markeredgecolor=SURFACE, label=n) for n in nomes]
    fig.legend(handles=alcas, loc="lower center", ncol=len(alcas), frameon=False, fontsize=9,
               labelcolor=INK2, bbox_to_anchor=(0.5, 0.0))


def nova(n_paineis: int, altura: float):
    fig, axs = plt.subplots(1, n_paineis, figsize=(5.2 * n_paineis, altura), squeeze=False)
    fig.patch.set_facecolor(SURFACE)
    return fig, axs[0]


def main() -> None:
    A = json.loads((RESULTS / "avaliacao" / "yolo11x" / "avaliacao.json").read_text())
    B = json.loads((RESULTS / "avaliacao" / "yolo26x" / "avaliacao.json").read_text())
    SAIDA.mkdir(parents=True, exist_ok=True)
    md = ["# Figuras: artigo (YOLOv11) × YOLO11x replicado × YOLO26x", "",
          "Geradas por `scripts/figuras_comparacao.py` a partir de `results/avaliacao/yolo11x/avaliacao.json` e "
          "`results/avaliacao/yolo26x/avaliacao.json`. Valores exatos: "
          "[comparacao_yolo11x_yolo26x.md](../avaliacao/comparacao_yolo11x_yolo26x.md). "
          "O = anotações originais (RUOD); N = anotações do RUOD-R; X→Y = treinado em X, testado em Y.", ""]
    nomes = list(SERIES)

    # 1. mAP nos 4 cenários
    fig, axs = nova(2, 3.4)
    for ax, (m, rot) in zip(axs, (("mAP50", "mAP50"), ("mAP50_95", "mAP50-95"))):
        pontos(ax, list(CENARIOS), {
            nomes[0]: [PAPER[c][m] for c in CENARIOS],
            nomes[1]: [A["cenarios"][c][m] for c in CENARIOS],
            nomes[2]: [B["cenarios"][c][m] for c in CENARIOS]})
        estilo(ax, f"{rot} por cenário", rot)
    legenda(fig, nomes)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(SAIDA / "fig1_map.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    md += ["## Figura 1: mAP nos quatro cenários (Tabelas 4 e 6)", "", "![](fig1_map.png)", "",
           "O YOLO11x replicado fica perto do artigo em O→O, N→N e N→O; o YOLO26x fica ligeiramente acima do YOLO11x "
           "nos quatro cenários.", ""]

    # 2. Precisão e recall (média por classe)
    fig, axs = nova(2, 3.4)
    for ax, (m, rot) in zip(axs, (("P", "Precisão"), ("R", "Recall"))):
        pontos(ax, list(CENARIOS), {
            nomes[0]: [PAPER[c][m] for c in CENARIOS],
            nomes[1]: [A["cenarios"][c][m] for c in CENARIOS],
            nomes[2]: [B["cenarios"][c][m] for c in CENARIOS]})
        estilo(ax, f"{rot} (confiança ≥ 0,05, IoU 0,5)", f"{rot}, média por classe")
    legenda(fig, nomes)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(SAIDA / "fig2_precisao_recall.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    md += ["## Figura 2: precisão e recall (D-14)", "", "![](fig2_precisao_recall.png)", "",
           "A precisão replicada fica acima da do artigo em todos os cenários (A-17), e a do YOLO26x, acima da do "
           "YOLO11x. O recall é parecido nos três.", ""]

    # 3. Variação de O→O para N→N
    t8A, t8B, t8P = A["tamanhos"]["800x600"], B["tamanhos"]["800x600"], PAPER["tab8"]
    var = A["uiqm_principal"]
    ua, ub = A["uiqm"][var]["800x600"], B["uiqm"][var]["800x600"]
    itens = [("mAP50 (Tab. 4)", PAPER["N→N"]["mAP50"] - PAPER["O→O"]["mAP50"],
              A["cenarios"]["N→N"]["mAP50"] - A["cenarios"]["O→O"]["mAP50"],
              B["cenarios"]["N→N"]["mAP50"] - B["cenarios"]["O→O"]["mAP50"]),
             ("mAP50-95 (Tab. 4)", PAPER["N→N"]["mAP50_95"] - PAPER["O→O"]["mAP50_95"],
              A["cenarios"]["N→N"]["mAP50_95"] - A["cenarios"]["O→O"]["mAP50_95"],
              B["cenarios"]["N→N"]["mAP50_95"] - B["cenarios"]["O→O"]["mAP50_95"]),
             ("Pareado (Tab. 5)", PAPER["N→N'"]["mAP50_95"] - PAPER["O→O'"]["mAP50_95"],
              A["N→N'"]["mAP50_95"] - A["O→O'"]["mAP50_95"], B["N→N'"]["mAP50_95"] - B["O→O'"]["mAP50_95"])]
    for i, (s, rot) in enumerate((("small", "Pequenos"), ("medium", "Médios"), ("large", "Grandes"))):
        itens.append((f"{rot} (Tab. 8)", t8P["N→N"][i] - t8P["O→O"][i],
                      t8A["N→N"][f"mAP_{s}"] - t8A["O→O"][f"mAP_{s}"], t8B["N→N"][f"mAP_{s}"] - t8B["O→O"][f"mAP_{s}"]))
    itens.append(("Pequenos, UIQM (Tab. 9)", PAPER["tab9"]["N→N↓"] - PAPER["tab9"]["O→O↓"],
                  ua["N→N↓"] - ua["O→O↓"], ub["N→N↓"] - ub["O→O↓"]))
    fig, axs = nova(1, 4.2)
    ax = axs[0]
    ax.axvline(0, color=INK2, linewidth=0.8, zorder=1)
    pontos(ax, [t for t, *_ in itens], {nomes[k]: [it[k + 1] for it in itens] for k in range(3)})
    estilo(ax, "Variação de O→O para N→N", "N→N − O→O (negativo: menor com os rótulos do RUOD-R)")
    legenda(fig, nomes)
    fig.set_size_inches(7.6, 4.4)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(SAIDA / "fig3_variacao_O_para_N.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    md += ["## Figura 3: variação de O→O para N→N", "", "![](fig3_variacao_O_para_N.png)", "",
           "mAP50-95, exceto a primeira linha (mAP50) e a última (mAP de pequenos nas 30% piores imagens pelo UIQM, "
           f"variante {var}). Tamanhos em 800×600 (D-15). Os três concordam na queda geral e no subconjunto pareado "
           "praticamente igual; nos objetos pequenos, o YOLO26x sobe enquanto o YOLO11x e o artigo caem, mas só "
           "nesta escala (Figura 4, A-19).", ""]

    # 4. Pequenos por escala
    linhas = list(ESCALAS.values())
    valores = {nomes[0]: [t8P["N→N"][0] - t8P["O→O"][0], None, None]}
    for nome, R in ((nomes[1], A), (nomes[2], B)):
        valores[nome] = [R["tamanhos"][e]["N→N"]["mAP_small"] - R["tamanhos"][e]["O→O"]["mAP_small"] for e in ESCALAS]
    fig, axs = nova(1, 3.2)
    ax = axs[0]
    ax.axvline(0, color=INK2, linewidth=0.8, zorder=1)
    pontos(ax, linhas, valores)
    estilo(ax, "Objetos pequenos: variação de O→O para N→N, por escala",
           "mAP50-95 de pequenos, N→N − O→O")
    legenda(fig, nomes)
    fig.set_size_inches(7.6, 3.4)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(SAIDA / "fig4_pequenos_por_escala.png", dpi=200, facecolor=SURFACE)
    plt.close(fig)
    md += ["## Figura 4: objetos pequenos por escala (A-19)", "", "![](fig4_pequenos_por_escala.png)", "",
           "A faixa de \"pequenos\" (área < 32²) depende da escala em que as caixas são medidas (D-15). O artigo só "
           "permite comparar em 800×600. O sinal da variação muda com a escala, nos dois modelos: as conclusões "
           "sobre objetos pequenos não são robustas à definição de tamanho.", ""]

    (SAIDA / "figuras.md").write_text("\n".join(md))
    print(f"Figuras em {SAIDA}")


if __name__ == "__main__":
    main()
