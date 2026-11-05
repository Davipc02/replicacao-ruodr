"""Monta os dados no formato do Ultralytics para os dois domínios (D-03, D-05, D-06, D-07).

Para cada domínio (O → data/ruod/, N → data/ruodr/) cria:
  images/{train,test}/*.jpg   links simbólicos, arquivo por arquivo, para data/raw/RUOD/RUOD_pic (D-03)
  labels/{train,test}/*.txt   rótulos YOLO convertidos dos JSONs COCO (D-07)
  test_all.txt                as 4.200 imagens de teste
  test_filtered.txt           imagens de teste com até 100 caixas nesse domínio (D-06)
e, em data/:
  ruod.yaml, ruodr.yaml                         treino = images/train; val e test = todas as imagens de teste
  ruod_teste_filtrado.yaml, ruodr_teste_filtrado.yaml   test = test_filtered.txt

Regra de conversão (D-07), igual para O e N:
  classe = category_id - 1; caixa recortada na borda da imagem (em pixels, com o tamanho do JSON);
  caixa descartada se largura ou altura ficar <= 0; coordenadas normalizadas com 6 casas decimais
  (mesmo formato do kit de utilitários e do YOLO.zip dos autores); arquivo vazio para imagem sem caixas.

Valida a conversão de N contra o YOLO.zip publicado pelos autores e grava o relatório em
results/preparacao/. Pode ser rodado de novo: recria os rótulos e apaga os caches do Ultralytics.

Uso:  .venv/bin/python scripts/prepare_data.py
"""

from __future__ import annotations

import datetime as dt
import os
import zipfile
from pathlib import Path

import numpy as np

from common import (
    CLASSES, DATA, DOMAINS, MAX_BOXES, RAW, RESULTS, SPLITS, TREE, ann_path, boxes_per_image,
    image_dir, load_coco, md_table, save_json,
)

OUT = RESULTS / "preparacao"
AUTHORS_YOLO_ZIP = RAW / "RUOD-R" / "Annotations" / "RUOD-R" / "YOLO" / "YOLO.zip"
TOL = 1.5e-6  # diferença tolerada na comparação com o YOLO.zip (arredondamento na 6ª casa)


def yolo_rows(ann: dict, W: int, H: int, clip: bool) -> list[float] | None:
    """Uma anotação COCO → [classe, xc, yc, w, h] normalizados; None se for descartada."""
    x, y, w, h = ann["bbox"]
    x1, y1, x2, y2 = x, y, x + w, y + h
    if clip:
        x1, x2 = min(max(x1, 0.0), W), min(max(x2, 0.0), W)
        y1, y2 = min(max(y1, 0.0), H), min(max(y2, 0.0), H)
        if x2 - x1 <= 0 or y2 - y1 <= 0:
            return None
    return [ann["category_id"] - 1, (x1 + x2) / 2 / W, (y1 + y2) / 2 / H, (x2 - x1) / W, (y2 - y1) / H]


def fmt(row: list[float]) -> str:
    return f"{int(row[0])} " + " ".join(f"{v:.6f}" for v in row[1:])


def build_tree(domain: str) -> dict:
    root = DATA / TREE[domain]
    stats: dict = {}
    for split in SPLITS:
        coco = load_coco(ann_path(domain, split))
        anns: dict[int, list] = {im["id"]: [] for im in coco["images"]}
        for a in coco["annotations"]:
            anns[a["image_id"]].append(a)
        img_dir, lbl_dir = root / "images" / split, root / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)

        expected_imgs, expected_lbls = set(), set()
        n_written = n_clipped = n_dropped = n_empty = n_links = 0
        for im in coco["images"]:
            name, stem = im["file_name"], Path(im["file_name"]).stem
            W, H = im["width"], im["height"]
            # link simbólico relativo para a imagem original (D-03)
            link, target = img_dir / name, image_dir(split) / name
            rel = os.path.relpath(target, img_dir)
            if link.is_symlink() and os.readlink(link) == rel:
                pass
            else:
                if link.exists() or link.is_symlink():
                    link.unlink()
                link.symlink_to(rel)
                n_links += 1
            expected_imgs.add(name)
            # rótulos YOLO (D-07)
            lines = []
            for a in anns[im["id"]]:
                raw = yolo_rows(a, W, H, clip=False)
                row = yolo_rows(a, W, H, clip=True)
                if row is None:
                    n_dropped += 1
                    continue
                if any(abs(p - q) > 1e-12 for p, q in zip(raw[1:], row[1:])):
                    n_clipped += 1
                lines.append(fmt(row))
            n_written += len(lines)
            n_empty += not lines
            (lbl_dir / f"{stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))
            expected_lbls.add(f"{stem}.txt")

        # remove sobras de execuções anteriores e os caches do Ultralytics (rótulos podem ter mudado)
        stale = [p for p in img_dir.iterdir() if p.name not in expected_imgs]
        stale += [p for p in lbl_dir.iterdir() if p.name not in expected_lbls]
        for p in stale:
            p.unlink()
        for cache in (root / "labels").glob("*.cache"):
            cache.unlink()

        # listas de imagens de teste (caminhos relativos à pasta da lista, formato aceito pelo Ultralytics)
        if split == "test":
            counts = boxes_per_image(coco)
            id2name = {im["id"]: im["file_name"] for im in coco["images"]}
            all_names = sorted(id2name.values())
            kept = sorted(id2name[i] for i, n in counts.items() if n <= MAX_BOXES)
            (root / "test_all.txt").write_text("".join(f"./images/test/{n}\n" for n in all_names))
            (root / "test_filtered.txt").write_text("".join(f"./images/test/{n}\n" for n in kept))
            stats["test_filtered_imagens"] = len(kept)

        stats[split] = {
            "imagens": len(coco["images"]), "links_criados_ou_corrigidos": n_links,
            "caixas_no_json": len(coco["annotations"]), "caixas_escritas": n_written,
            "caixas_recortadas": n_clipped, "caixas_descartadas": n_dropped,
            "arquivos_de_rotulo_vazios": n_empty, "sobras_removidas": len(stale),
        }

    # arquivos .yaml do Ultralytics; o caminho precisa ser absoluto, porque caminhos relativos são
    # resolvidos a partir da pasta global de datasets do Ultralytics, não da pasta do .yaml (D-03)
    names = "\n".join(f"  {i}: {c}" for i, c in enumerate(CLASSES))
    head = f"# Gerado por scripts/prepare_data.py em {dt.date.today()}. Não editar à mão.\npath: {root}\n"
    (DATA / f"{TREE[domain]}.yaml").write_text(
        head + "train: images/train\nval: images/test\ntest: test_all.txt\n" + f"names:\n{names}\n")
    (DATA / f"{TREE[domain]}_teste_filtrado.yaml").write_text(
        head + "train: images/train\nval: test_filtered.txt\ntest: test_filtered.txt\n" + f"names:\n{names}\n")
    return stats


def validate_against_authors() -> dict:
    """Compara a conversão de N com o YOLO.zip dos autores.

    1) Sem recorte, nossa fórmula deve reproduzir o zip linha a linha (mesma ordem do JSON).
    2) Com o recorte (D-07), as únicas diferenças devem ser as caixas recortadas ou descartadas.
    """
    z = zipfile.ZipFile(AUTHORS_YOLO_ZIP)
    res = {}
    for split in SPLITS:
        coco = load_coco(ann_path("N", split))
        anns: dict[int, list] = {im["id"]: [] for im in coco["images"]}
        for a in coco["annotations"]:
            anns[a["image_id"]].append(a)
        n_imgs = n_imgs_eq = n_boxes = n_boxes_eq = n_order_issue = 0
        max_diff = 0.0
        n_final_diff = 0
        for im in coco["images"]:
            stem = Path(im["file_name"]).stem
            theirs = [list(map(float, ln.split())) for ln in z.read(f"{split}/{stem}.txt").decode().split("\n") if ln.strip()]
            ours_raw = [yolo_rows(a, im["width"], im["height"], clip=False) for a in anns[im["id"]]]
            n_imgs += 1
            n_boxes += len(theirs)
            if len(theirs) != len(ours_raw):
                n_order_issue += 1
                continue
            d = np.abs(np.asarray(theirs) - np.asarray(ours_raw)) if theirs else np.zeros((0, 5))
            eq_rows = (d.max(axis=1) <= TOL) if len(d) else np.zeros(0, bool)
            if len(d):
                max_diff = max(max_diff, float(d.max()))
            n_boxes_eq += int(eq_rows.sum())
            n_imgs_eq += bool(eq_rows.all())
            ours_final = [yolo_rows(a, im["width"], im["height"], clip=True) for a in anns[im["id"]]]
            n_final_diff += sum(f is None or any(abs(p - q) > TOL for p, q in zip(f, t))
                                for f, t in zip(ours_final, theirs))
        res[split] = {
            "imagens": n_imgs, "imagens_identicas_sem_recorte": n_imgs_eq,
            "imagens_com_numero_de_linhas_diferente": n_order_issue,
            "caixas_no_zip": n_boxes, "caixas_identicas_sem_recorte": n_boxes_eq,
            "maior_diferenca_absoluta": max_diff,
            "caixas_diferentes_apos_recorte_e_descarte": n_final_diff,
        }
    return res


def check_with_ultralytics() -> dict:
    """Lê as árvores com o carregador do próprio Ultralytics e conta imagens válidas, sem rótulo,
    vazias e corrompidas (uma imagem "corrompida" seria descartada do treino)."""
    os.environ.setdefault("YOLO_OFFLINE", "1")  # sem telemetria nem downloads (D-16)
    from ultralytics.data.dataset import YOLODataset
    from ultralytics.data.utils import check_det_dataset

    res = {}
    for d in DOMAINS:
        data = check_det_dataset(str(DATA / f"{TREE[d]}.yaml"))
        for split, key in (("train", "train"), ("test", "val")):
            ds = YOLODataset(img_path=data[key], data=data, task="detect", augment=False)
            cache = np.load(Path(ds.label_files[0]).parent.with_suffix(".cache"), allow_pickle=True).item()
            nf, nm, ne, nc, n = cache["results"]
            res[f"{d}_{split}"] = {"encontradas": nf, "sem_rotulo": nm, "vazias": ne, "corrompidas": nc, "total": n,
                                   "caixas": int(sum(len(lb["bboxes"]) for lb in ds.labels))}
    return res


def main() -> None:
    R = {"gerado_em": dt.datetime.now().isoformat(timespec="seconds")}
    for d in DOMAINS:
        print(f"Montando data/{TREE[d]}/ ...")
        R[d] = build_tree(d)
    print("Validando a conversão de N contra o YOLO.zip dos autores ...")
    R["validacao_N_vs_YOLO_zip"] = validate_against_authors()
    print("Conferindo as árvores com o carregador do Ultralytics ...")
    R["ultralytics"] = check_with_ultralytics()

    md = ["# Preparação dos dados", "", f"Gerado em {R['gerado_em']} por `scripts/prepare_data.py`.", "",
          "## Rótulos convertidos (D-07)", ""]
    rows = []
    for d in DOMAINS:
        for s in SPLITS:
            v = R[d][s]
            rows.append([f"{d} ({TREE[d]}) {s}", v["imagens"], v["caixas_no_json"], v["caixas_escritas"],
                         v["caixas_recortadas"], v["caixas_descartadas"], v["arquivos_de_rotulo_vazios"]])
    md.append(md_table(["Conjunto", "Imagens", "Caixas no JSON", "Caixas escritas", "Recortadas na borda",
                        "Descartadas", "Imagens sem caixa"], rows))
    md += ["", "## Listas de teste (D-06)", ""]
    md.append(md_table(["Domínio", "test_all.txt", "test_filtered.txt (até 100 caixas)"],
                       [[f"{d} ({TREE[d]})", R[d]["test"]["imagens"], R[d]["test_filtered_imagens"]] for d in DOMAINS]))
    md += ["", "## Validação: conversão de N × YOLO.zip dos autores", "",
           "Sem recorte, a fórmula de conversão deve reproduzir o arquivo dos autores. Com o recorte, as diferenças "
           "devem se limitar às caixas recortadas ou descartadas.", ""]
    md.append(md_table(
        ["Partição", "Imagens", "Imagens idênticas (sem recorte)", "Caixas no zip", "Caixas idênticas (sem recorte)",
         "Maior diferença", "Caixas diferentes após recorte/descarte", "Imagens com nº de linhas diferente"],
        [[s, v["imagens"], v["imagens_identicas_sem_recorte"], v["caixas_no_zip"], v["caixas_identicas_sem_recorte"],
          f"{v['maior_diferenca_absoluta']:.2e}", v["caixas_diferentes_apos_recorte_e_descarte"],
          v["imagens_com_numero_de_linhas_diferente"]] for s, v in R["validacao_N_vs_YOLO_zip"].items()]))
    md += ["", "## Conferência com o carregador do Ultralytics", "",
           "\"Corrompidas\" seriam descartadas do treino; \"vazias\" são imagens sem nenhuma caixa (contam como fundo).", ""]
    md.append(md_table(["Conjunto", "Imagens", "Com rótulo", "Sem arquivo de rótulo", "Vazias", "Corrompidas", "Caixas"],
                       [[k, v["total"], v["encontradas"], v["sem_rotulo"], v["vazias"], v["corrompidas"], v["caixas"]]
                        for k, v in R["ultralytics"].items()]))
    md += ["", "Arquivos gerados: `data/ruod/`, `data/ruodr/`, `data/ruod.yaml`, `data/ruodr.yaml`, "
               "`data/ruod_teste_filtrado.yaml`, `data/ruodr_teste_filtrado.yaml` (fora do git)."]

    OUT.mkdir(parents=True, exist_ok=True)
    save_json(R, OUT / "preparacao_dados.json", indent=1)
    (OUT / "preparacao_dados.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
