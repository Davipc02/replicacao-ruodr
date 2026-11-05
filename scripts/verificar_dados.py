"""Verifica os dados baixados e compara as contagens com o artigo (achados A-02 a A-08).

Só lê arquivos; não altera nada em data/. Gera:
  results/verificacao/verificacao_dados.md   relatório legível
  results/verificacao/verificacao_dados.json números brutos

Uso:  .venv/bin/python scripts/verificar_dados.py
"""

from __future__ import annotations

import datetime as dt
import subprocess
from collections import Counter

import numpy as np
from PIL import Image

from common import (
    CLASSES, DOMAINS, MAX_BOXES, RAW, RESULTS, SPLITS, ann_path, boxes_per_image, br,
    filter_max_boxes, filtered_ann_path, image_dir, load_coco, md5, md_table, save_json,
)

OUT = RESULTS / "verificacao"

# Valores do artigo (docs/VALORES_DO_ARTIGO.md)
PAPER_TOTAL_TEXT = {"O": 74903, "N": 263263}
PAPER_TOTAL_FIG3 = {"O": 74904, "N": 263279}
PAPER_FIG3 = {  # instâncias por classe na Figura 3
    "O": [7626, 11292, 7411, 8118, 13091, 8883, 6390, 5328, 4120, 2645],
    "N": [13069, 19799, 29194, 12763, 108960, 48636, 7091, 5664, 4198, 13896],
}
PAPER_FILTER = {"O": (1, 195), "N": (66, 15237)}  # (imagens, instâncias) removidas do teste
EXIF_ORIENTATION = 0x0112


def git_commit(path) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(path), "log", "-1", "--format=%H %ci"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except Exception:
        return "desconhecido"


def box_checks(coco: dict) -> dict:
    """Caixas degeneradas, fora da borda, duplicadas, campo area e rejeições do Ultralytics sem recorte."""
    wh = {im["id"]: (im["width"], im["height"]) for im in coco["images"]}
    degenerate, excess, dups, area_diff = 0, [], 0, 0
    ul_boxes, ul_imgs, seen = 0, set(), set()
    for a in coco["annotations"]:
        x, y, w, h = a["bbox"]
        W, H = wh[a["image_id"]]
        if w <= 0 or h <= 0:
            degenerate += 1
        e = max(-x, -y, x + w - W, y + h - H)
        if e > 0:
            excess.append(e)
        key = (a["image_id"], a["category_id"], tuple(round(v, 2) for v in a["bbox"]))
        dups += key in seen
        seen.add(key)
        area_diff += abs(a["area"] - w * h) > 1
        # Checagem do Ultralytics (data/utils.py, verify_image_label): coordenadas YOLO <= 1.01 e >= -0.01
        v = [(x + w / 2) / W, (y + h / 2) / H, w / W, h / H]
        if max(v) > 1.01 or min(v) < -0.01:
            ul_boxes += 1
            ul_imgs.add(a["image_id"])
    ex = np.array(excess) if excess else np.zeros(1)
    return {
        "caixas": len(coco["annotations"]),
        "degeneradas_w_ou_h_le_0": degenerate,
        "fora_da_borda": len(excess),
        "excesso_px_mediana": float(np.median(ex)) if excess else 0.0,
        "excesso_px_p99": float(np.percentile(ex, 99)) if excess else 0.0,
        "excesso_px_max": float(ex.max()) if excess else 0.0,
        "duplicatas_exatas": dups,
        "area_diferente_de_wh": area_diff,
        "rejeitadas_ultralytics_sem_recorte": ul_boxes,
        "imagens_rejeitadas_ultralytics_sem_recorte": len(ul_imgs),
    }


def main() -> None:
    R: dict = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds")}
    R["commit_anotacoes_RUOD-R"] = git_commit(RAW / "RUOD-R")
    md: list[str] = ["# Verificação dos dados", "", f"Gerado em {R['gerado_em']} por `scripts/verificar_dados.py`.", ""]
    md.append(f"Anotações do RUOD-R no commit `{R['commit_anotacoes_RUOD-R']}`.\n")

    # 1. Origem das anotações originais (D-02)
    same = {}
    for s in SPLITS:
        a = md5(ann_path("O", s))
        b = md5(RAW / "RUOD-R" / "Annotations" / "RUOD annotations" / f"instances_{s}.json")
        same[s] = (a, b, a == b)
    R["md5_O_pacote_vs_repositorio"] = same
    md += ["## 1. Anotações originais: pacote do RUOD × repositório do RUOD-R (D-02)", ""]
    md.append(md_table(["Partição", "md5 (pacote do RUOD)", "md5 (repositório RUOD-R)", "Idênticos"],
                       [[s, v[0], v[1], "sim" if v[2] else "NÃO"] for s, v in same.items()]))

    # 2. Contagens
    J = {(d, s): load_coco(ann_path(d, s)) for d in DOMAINS for s in SPLITS}
    F = {s: load_coco(filtered_ann_path(s)) for s in SPLITS}
    counts = {f"{d}_{s}": {"imagens": len(J[d, s]["images"]), "caixas": len(J[d, s]["annotations"])}
              for d in DOMAINS for s in SPLITS}
    counts.update({f"Filtered_{s}": {"imagens": len(F[s]["images"]), "caixas": len(F[s]["annotations"])} for s in SPLITS})
    R["contagens"] = counts
    tot = {d: sum(len(J[d, s]["annotations"]) for s in SPLITS) for d in DOMAINS}
    R["totais"] = tot
    md += ["", "## 2. Contagens (A-02)", ""]
    md.append(md_table(["Conjunto", "Imagens", "Caixas"],
                       [[k, v["imagens"], v["caixas"]] for k, v in counts.items()]))
    md += ["", md_table(
        ["Domínio", "Arquivos publicados", "Artigo (texto)", "Diferença", "Artigo (Figura 3)", "Diferença"],
        [[d, tot[d], PAPER_TOTAL_TEXT[d], tot[d] - PAPER_TOTAL_TEXT[d], PAPER_TOTAL_FIG3[d], tot[d] - PAPER_TOTAL_FIG3[d]]
         for d in DOMAINS])]

    # 3. Por classe × Figura 3
    per_class = {}
    rows = []
    for d in DOMAINS:
        c = Counter(a["category_id"] for s in SPLITS for a in J[d, s]["annotations"])
        per_class[d] = [c[i + 1] for i in range(len(CLASSES))]
    for i, name in enumerate(CLASSES):
        rows.append([name, per_class["O"][i], PAPER_FIG3["O"][i], per_class["O"][i] - PAPER_FIG3["O"][i],
                     per_class["N"][i], PAPER_FIG3["N"][i], per_class["N"][i] - PAPER_FIG3["N"][i]])
    rows.append(["**soma**", sum(per_class["O"]), sum(PAPER_FIG3["O"]), sum(per_class["O"]) - sum(PAPER_FIG3["O"]),
                 sum(per_class["N"]), sum(PAPER_FIG3["N"]), sum(per_class["N"]) - sum(PAPER_FIG3["N"])])
    R["por_classe"] = per_class
    md += ["", "## 3. Caixas por classe: arquivos × Figura 3 do artigo", "",
           "A soma da Figura 3 é a soma dos rótulos lidos no gráfico, que pode diferir do total impresso no centro dele.", ""]
    md.append(md_table(["Classe", "O arquivos", "O Fig. 3", "Dif.", "N arquivos", "N Fig. 3", "Dif."], rows))

    # 4. Filtro de mais de 100 caixas no teste (D-06, A-03) e "Filtered RUOD-R" dos autores (A-04)
    filt = {}
    for d in DOMAINS:
        for s in SPLITS:
            kept, drop = filter_max_boxes(J[d, s])
            filt[f"{d}_{s}"] = {"imagens_removidas": len(drop),
                                "caixas_removidas": len(J[d, s]["annotations"]) - len(kept["annotations"]),
                                "ids_removidos": drop}
    same_as_authors = {s: sorted(set(im["id"] for im in F[s]["images"])) ==
                       sorted(set(im["id"] for im in J["N", s]["images"]) - set(filt[f"N_{s}"]["ids_removidos"]))
                       for s in SPLITS}
    union_test = sorted(set(filt["O_test"]["ids_removidos"]) | set(filt["N_test"]["ids_removidos"]))
    R["filtro_mais_de_100"] = filt
    R["filtro_igual_ao_Filtered_RUOD-R"] = same_as_authors
    R["filtro_teste_uniao_O_N"] = len(union_test)
    md += ["", f"## 4. Filtro de mais de {MAX_BOXES} caixas (D-06, A-03, A-04)", ""]
    md.append(md_table(["Conjunto", "Imagens removidas", "Caixas removidas", "Artigo (imagens / caixas)"],
                       [[k, v["imagens_removidas"], v["caixas_removidas"],
                         f"{br(PAPER_FILTER[k[0]][0])} / {br(PAPER_FILTER[k[0]][1])}" if k.endswith("test") else "—"]
                        for k, v in filt.items()]))
    md += ["", f"- Nosso filtro em N dá o mesmo conjunto de imagens do \"Filtered RUOD-R\" dos autores: "
               f"treino = {'sim' if same_as_authors['train'] else 'NÃO'}, teste = {'sim' if same_as_authors['test'] else 'NÃO'}.",
           f"- A imagem removida do teste de O está entre as de N? "
           f"{'sim' if set(filt['O_test']['ids_removidos']) <= set(filt['N_test']['ids_removidos']) else 'NÃO'} "
           f"(a união dos filtros tem {len(union_test)} imagens)."]

    # 5. Imagens: nomes, IDs, resoluções, arquivos reais e EXIF (A-05)
    md += ["", "## 5. Imagens: O × N, arquivos e EXIF (A-05)", ""]
    img = {}
    exif_cases = []
    for s in SPLITS:
        Oi = {im["file_name"]: im for im in J["O", s]["images"]}
        Ni = {im["file_name"]: im for im in J["N", s]["images"]}
        same_files = set(Oi) == set(Ni)
        same_id = sum(Oi[f]["id"] == Ni[f]["id"] for f in Oi if f in Ni)
        same_wh = sum((Oi[f]["width"], Oi[f]["height"]) == (Ni[f]["width"], Ni[f]["height"]) for f in Oi if f in Ni)
        on_disk = {p.name for p in image_dir(s).glob("*.jpg")}
        missing, size_mismatch, orient = sorted(set(Oi) - on_disk), [], Counter()
        for f, im in Oi.items():
            if f not in on_disk:
                continue
            with Image.open(image_dir(s) / f) as I:
                o = I.getexif().get(EXIF_ORIENTATION)
                orient[str(o)] += 1
                if I.size != (im["width"], im["height"]):
                    size_mismatch.append(f)
                if o not in (None, 0, 1):
                    exif_cases.append((s, f, I.size, o))
        img[s] = {"imagens_json": len(Oi), "imagens_em_disco": len(on_disk), "faltando": missing,
                  "mesmos_nomes": same_files, "mesmo_id": same_id, "mesma_resolucao": same_wh,
                  "tamanho_real_diferente_do_json": size_mismatch, "orientacao_exif": dict(orient)}
    R["imagens"] = img
    md.append(md_table(
        ["Partição", "No JSON", "No disco", "Faltando", "Mesmos nomes O/N", "Mesmo ID", "Mesma resolução",
         "Tamanho real ≠ JSON", "Orientação EXIF"],
        [[s, v["imagens_json"], v["imagens_em_disco"], len(v["faltando"]), "sim" if v["mesmos_nomes"] else "NÃO",
          v["mesmo_id"], v["mesma_resolucao"], ", ".join(v["tamanho_real_diferente_do_json"]) or "0",
          ", ".join(f"{k}: {br(n)}" for k, n in sorted(v["orientacao_exif"].items()))] for s, v in img.items()]))
    for s, f, size, o in exif_cases:
        md += ["", f"Imagem com rotação EXIF: `{s}/{f}`, gravada em {size[0]}×{size[1]}, orientação {o}."]
        for d in DOMAINS:
            im = next(i for i in J[d, s]["images"] if i["file_name"] == f)
            bb = [a["bbox"] for a in J[d, s]["annotations"] if a["image_id"] == im["id"]]
            md.append(f"- {d}: JSON diz {im['width']}×{im['height']}; {len(bb)} caixas; "
                      f"maior x2 = {max(b[0] + b[2] for b in bb):g}, maior y2 = {max(b[1] + b[3] for b in bb):g}; "
                      f"caixas: {bb}")
    R["casos_exif"] = exif_cases

    # 6. Sanidade das caixas (A-06, A-07, A-08)
    checks = {f"{d}_{s}": box_checks(J[d, s]) for d in DOMAINS for s in SPLITS}
    R["caixas"] = checks
    md += ["", "## 6. Sanidade das caixas (A-06, A-07, A-08)", "",
           "\"Rejeitadas pelo Ultralytics\": caixas cujas coordenadas YOLO, sem recorte, passariam de 1,01 ou ficariam "
           "abaixo de −0,01. O Ultralytics descarta a imagem inteira nesse caso (`data/utils.py`, `verify_image_label`).", ""]
    md.append(md_table(
        ["Conjunto", "Caixas", "Degeneradas", "Fora da borda", "Excesso mediano (px)", "Excesso p99", "Excesso máx.",
         "Duplicatas", "area ≠ w·h", "Rejeitadas pelo Ultralytics (caixas / imagens)"],
        [[k, v["caixas"], v["degeneradas_w_ou_h_le_0"], v["fora_da_borda"], v["excesso_px_mediana"],
          v["excesso_px_p99"], v["excesso_px_max"], v["duplicatas_exatas"], v["area_diferente_de_wh"],
          f"{v['rejeitadas_ultralytics_sem_recorte']} / {v['imagens_rejeitadas_ultralytics_sem_recorte']}"]
         for k, v in checks.items()], nd=1))

    OUT.mkdir(parents=True, exist_ok=True)
    save_json(R, OUT / "verificacao_dados.json", indent=1)
    (OUT / "verificacao_dados.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print(f"\nRelatório salvo em {OUT / 'verificacao_dados.md'}")


if __name__ == "__main__":
    main()
