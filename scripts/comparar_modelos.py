"""Compara dois modelos avaliados por scripts/evaluate.py, no mesmo protocolo (D-33, D-34).

Uso previsto: o YOLO11x replicado (referência) contra o YOLO26x (extensão, D-32). Para cada análise do artigo, mostra
os dois modelos, a diferença (novo − referência) e, quando existe, o valor do artigo para o YOLOv11.

A pergunta da extensão (docs/ANALISE_SEGUNDO_DETECTOR.md, seção 8.1) é se o modelo novo ganha mais que o YOLO11x ao
passar dos rótulos O para os rótulos N, em especial nos objetos pequenos. Por isso o relatório mostra, para cada modelo,
a variação de O→O para N→N no mAP geral (Tabela 4), no subconjunto pareado (Tabela 5), por tamanho (Tabela 8, em
800×600, a escala principal da D-15) e nas imagens de pior qualidade (Tabela 9, variante principal do UIQM, D-20).

Entradas: os avaliacao.json dos dois modelos. Saídas: <saida>.md e <saida>.json.
Uso:  .venv/bin/python scripts/comparar_modelos.py --base results/avaliacao/yolo11x/avaliacao.json --nome-base YOLO11x \
          --novo results/avaliacao/yolo26x/avaliacao.json --nome-novo YOLO26x --saida results/avaliacao/comparacao_yolo11x_yolo26x
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from common import br, md_table, save_json
from evaluate import PAPER

ESCALA = "800x600"  # escala principal das Tabelas 8 e 9 (D-15)
METRICAS = (("mAP50", "mAP50"), ("mAP50_95", "mAP50-95"), ("P", "P (média por classe)"), ("P_micro", "P (global)"),
            ("R", "R (média por classe)"), ("R_micro", "R (global)"))


def numeros(R: dict) -> dict:
    """Extrai de um avaliacao.json os números comparados."""
    sc = R["cenarios"]
    var = R.get("uiqm_principal")
    u = R["uiqm"].get(var, {}).get(ESCALA, {}) if var else {}
    t = R["tamanhos"][ESCALA]
    o = R.get("O→O*", {})
    return {
        "cenarios": {k: {m: sc[k].get(m) for m, _ in METRICAS} for k in ("O→O", "N→N", "N→O", "O→N")},
        "pareado": {k: R[k].get("mAP50_95") for k in ("O→O'", "N→N'")},
        "ostar": {"taxa_de_virada": o.get("taxa_de_virada"), "P": o.get("P"), "P_micro": o.get("P_micro"),
                  "mAP50": o.get("mAP50"), "mAP50_95": o.get("mAP50_95")},
        "tamanhos": {k: {s: t[k][f"mAP_{s}"] for s in ("small", "medium", "large")} for k in ("O→O", "N→N")},
        "uiqm": {"variante": var, **{k: u.get(k) for k in ("O→O↓", "N→N↓")}},
        "modelos": R["modelos"], "gerado_em": R["gerado_em"],
    }


def dif(a, b):
    return None if a is None or b is None else b - a


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, required=True, help="avaliacao.json do modelo de referência (YOLO11x)")
    ap.add_argument("--nome-base", default="YOLO11x")
    ap.add_argument("--novo", type=Path, required=True, help="avaliacao.json do modelo novo")
    ap.add_argument("--nome-novo", required=True)
    ap.add_argument("--saida", type=Path, required=True, help="caminho sem extensão; grava .md e .json")
    args = ap.parse_args()

    A = numeros(json.loads(args.base.read_text()))
    B = numeros(json.loads(args.novo.read_text()))
    out = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds"),
           "base": {"nome": args.nome_base, "arquivo": str(args.base), **A},
           "novo": {"nome": args.nome_novo, "arquivo": str(args.novo), **B}}
    save_json(out, args.saida.with_suffix(".json"), indent=1)
    md = report(out)
    args.saida.with_suffix(".md").write_text(md)
    print(md)


def report(out: dict) -> str:
    A, B = out["base"], out["novo"]
    a, b = A["nome"], B["nome"]

    def f(v, nd=3):
        return "—" if v is None else br(float(v), nd)

    def pct(v):
        return "—" if v is None else f"{br(100 * float(v), 1)}%"

    md = [f"# Comparação no mesmo protocolo: {b} × {a}", "",
          f"Gerado em {out['gerado_em']} por `scripts/comparar_modelos.py`, a partir de `{A['arquivo']}` "
          f"(gerado em {A['gerado_em']}) e `{B['arquivo']}` (gerado em {B['gerado_em']}).", "",
          f"Protocolo idêntico para os dois (D-33): filtro de mais de 100 caixas, confiança ≥ 0,05, NMS e limite de "
          f"detecções padrão do Ultralytics. A coluna \"artigo\" traz os valores do YOLOv11 no artigo, só como referência. "
          f"Diferença = {b} − {a}.", "",
          "## Tabelas 4 e 6: mesmo domínio e domínio cruzado", ""]
    rows = []
    for k in ("O→O", "N→N", "N→O", "O→N"):
        for m, nome in METRICAS:
            va, vb = A["cenarios"][k][m], B["cenarios"][k][m]
            rows.append([k, nome, f(PAPER[k].get(m)), f(va), f(vb), f(dif(va, vb))])
    md.append(md_table(["Cenário", "Métrica", "Artigo (YOLOv11)", a, b, "Diferença"], rows))

    md += ["", "## Variação de O→O para N→N", "",
           "Negativa = o modelo treinado e testado nos rótulos N fica abaixo do treinado e testado nos rótulos O.", ""]
    rows = []
    for m, nome in (("mAP50", "mAP50 (Tabela 4)"), ("mAP50_95", "mAP50-95 (Tabela 4)")):
        rows.append([nome, f(dif(PAPER["O→O"][m], PAPER["N→N"][m])),
                     f(dif(A["cenarios"]["O→O"][m], A["cenarios"]["N→N"][m])),
                     f(dif(B["cenarios"]["O→O"][m], B["cenarios"]["N→N"][m]))])
    rows.append(["mAP50-95, subconjunto pareado (Tabela 5)", f(dif(PAPER["O→O'"]["mAP50_95"], PAPER["N→N'"]["mAP50_95"])),
                 f(dif(A["pareado"]["O→O'"], A["pareado"]["N→N'"])), f(dif(B["pareado"]["O→O'"], B["pareado"]["N→N'"]))])
    for i, (s, nome) in enumerate((("small", "pequenos"), ("medium", "médios"), ("large", "grandes"))):
        rows.append([f"mAP50-95 de {nome}, {ESCALA.replace('x', '×')} (Tabela 8)",
                     f(dif(PAPER["tab8"]["O→O"][i], PAPER["tab8"]["N→N"][i])),
                     f(dif(A["tamanhos"]["O→O"][s], A["tamanhos"]["N→N"][s])),
                     f(dif(B["tamanhos"]["O→O"][s], B["tamanhos"]["N→N"][s]))])
    rows.append([f"mAP de pequenos nas 30% piores pelo UIQM (Tabela 9; variante {A['uiqm']['variante']})",
                 f(dif(PAPER["tab9"]["O→O↓"], PAPER["tab9"]["N→N↓"])),
                 f(dif(A["uiqm"]["O→O↓"], A["uiqm"]["N→N↓"])), f(dif(B["uiqm"]["O→O↓"], B["uiqm"]["N→N↓"]))])
    md.append(md_table(["Análise", "Artigo (YOLOv11)", a, b], rows))

    md += ["", "## Tabela 5: subconjunto pareado (mAP50-95)", ""]
    md.append(md_table(["Cenário", "Artigo (YOLOv11)", a, b, "Diferença"],
                       [[k, f(PAPER[k]["mAP50_95"]), f(A["pareado"][k]), f(B["pareado"][k]),
                         f(dif(A["pareado"][k], B["pareado"][k]))] for k in ("O→O'", "N→N'")]))

    md += ["", "## Tabela 7: teste aumentado O*", ""]
    p7 = PAPER["O→O*"]
    rows = [["Taxa de virada", pct(p7["taxa_de_virada"]), pct(A["ostar"]["taxa_de_virada"]),
             pct(B["ostar"]["taxa_de_virada"])]]
    for m, nome in (("P", "P (média por classe)"), ("P_micro", "P (global)"), ("mAP50", "mAP50"), ("mAP50_95", "mAP50-95")):
        rows.append([nome, f(p7.get(m)), f(A["ostar"][m]), f(B["ostar"][m])])
    md.append(md_table(["Métrica em O*", "Artigo (YOLOv11)", a, b], rows))

    md += ["", f"## Tabela 8: mAP50-95 por tamanho ({ESCALA.replace('x', '×')}, D-15)", ""]
    rows = []
    for k in ("O→O", "N→N"):
        for i, (s, nome) in enumerate((("small", "Pequenos"), ("medium", "Médios"), ("large", "Grandes"))):
            va, vb = A["tamanhos"][k][s], B["tamanhos"][k][s]
            rows.append([k, nome, f(PAPER["tab8"][k][i]), f(va), f(vb), f(dif(va, vb))])
    md.append(md_table(["Cenário", "Tamanho", "Artigo (YOLOv11)", a, b, "Diferença"], rows))

    md += ["", f"## Tabela 9: mAP de pequenos nas 30% piores pelo UIQM (variante {A['uiqm']['variante']}, "
               f"{ESCALA.replace('x', '×')}; A-14)", ""]
    md.append(md_table(["Cenário", "Artigo (YOLOv11)", a, b, "Diferença"],
                       [[k, f(PAPER["tab9"][k]), f(A["uiqm"][k]), f(B["uiqm"][k]), f(dif(A["uiqm"][k], B["uiqm"][k]))]
                        for k in ("O→O↓", "N→N↓")]))
    md += ["", "Um treino por modelo e por domínio: diferenças pequenas entre os modelos (da ordem de 0,01) podem vir da "
               "variação natural entre treinos e não devem ser interpretadas sozinhas."]
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    main()
