"""Funções compartilhadas pelos scripts da replicação do RUOD-R.

Este módulo não é executado diretamente: os outros scripts o importam. Assim, regras como
"pareamento a IoU >= 0,5" e "filtro de mais de 100 caixas" ficam definidas num lugar só e
valem igual em todas as análises.

Domínios: "O" = anotações originais do RUOD; "N" = anotações novas do RUOD-R.
Caixas sempre no formato COCO: [x, y, largura, altura] em pixels, com (x, y) no canto superior esquerdo.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
RESULTS = ROOT / "results"

SPLITS = ("train", "test")
DOMAINS = ("O", "N")
TREE = {"O": "ruod", "N": "ruodr"}  # pastas no formato do Ultralytics, dentro de data/
CLASSES = [
    "holothurian", "echinus", "scallop", "starfish", "fish",
    "corals", "diver", "cuttlefish", "turtle", "jellyfish",
]  # category_id = posição + 1, igual nos dois JSONs

MAX_BOXES = 100  # Seção V-B: saem do teste as imagens com MAIS de 100 caixas (D-06)
SIZE_REF = (800, 600)  # legendas das Tabelas 1 e 8: "All images are resized to 800 × 600" (D-15)
SIZE_ANNOT = (1920, 1080)  # resolução da reanotação (Seção III-A); é a que reproduz a Tabela 1 (A-13)
SMALL, MEDIUM = 32**2, 96**2  # limites de área do COCO: pequeno < 32², médio < 96², grande >= 96²


# ---------------------------------------------------------------- caminhos e leitura


def ann_path(domain: str, split: str) -> Path:
    """JSON COCO de um domínio ("O" ou "N") e partição ("train" ou "test")."""
    if domain == "O":
        # idêntico (mesmo md5) a RUOD-R/Annotations/RUOD annotations/ (D-02)
        return RAW / "RUOD" / "RUOD_ANN" / f"instances_{split}.json"
    if domain == "N":
        return RAW / "RUOD-R" / "Annotations" / "RUOD-R" / "COCO" / f"instances_{split}.json"
    raise ValueError(domain)


def filtered_ann_path(split: str) -> Path:
    """JSON do "Filtered RUOD-R" publicado pelos autores (só para comparação)."""
    return RAW / "RUOD-R" / "Annotations" / "Filtered RUOD-R" / "COCO" / f"instances_{split}.json"


def image_dir(split: str) -> Path:
    return RAW / "RUOD" / "RUOD_pic" / split


def load_coco(path: Path | str) -> dict:
    with open(path) as f:
        return json.load(f)


def save_json(obj, path: Path | str, indent: int | None = None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=indent, ensure_ascii=False)


def md5(path: Path | str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- caixas, IoU e pareamento


def boxes_by_image(coco: dict) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    """{image_id: (caixas (n, 4) xywh, classes (n,))}, incluindo imagens sem caixas."""
    tmp: dict[int, list] = {im["id"]: [] for im in coco["images"]}
    for a in coco["annotations"]:
        tmp[a["image_id"]].append((*a["bbox"], a["category_id"]))
    out = {}
    for iid, rows in tmp.items():
        arr = np.asarray(rows, dtype=np.float64).reshape(-1, 5)
        out[iid] = (arr[:, :4], arr[:, 4].astype(int))
    return out


def iou_xywh(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Matriz de IoU (len(a), len(b)) entre caixas xywh."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    ax1, ay1 = a[:, 0:1], a[:, 1:2]
    ax2, ay2 = ax1 + a[:, 2:3], ay1 + a[:, 3:4]
    bx1, by1 = b[:, 0], b[:, 1]
    bx2, by2 = bx1 + b[:, 2], by1 + b[:, 3]
    iw = np.clip(np.minimum(ax2, bx2) - np.maximum(ax1, bx1), 0, None)
    ih = np.clip(np.minimum(ay2, by2) - np.maximum(ay1, by1), 0, None)
    inter = iw * ih
    union = a[:, 2:3] * a[:, 3:4] + b[:, 2] * b[:, 3] - inter
    return np.where(union > 0, inter / np.where(union > 0, union, 1), 0.0)


def match(iou: np.ndarray, thr: float = 0.5, method: str = "greedy") -> list[tuple[int, int]]:
    """Pareamento um-para-um entre linhas e colunas de uma matriz de IoU, só com IoU >= thr.

    greedy: aceita os pares em ordem decrescente de IoU (cada caixa entra em no máximo um par);
    hungarian: escolhe os pares que maximizam a soma dos IoUs.
    """
    if iou.size == 0:
        return []
    if method == "greedy":
        r, c = np.nonzero(iou >= thr)
        order = np.argsort(-iou[r, c], kind="stable")
        used_r, used_c, pairs = set(), set(), []
        for k in order:
            i, j = int(r[k]), int(c[k])
            if i not in used_r and j not in used_c:
                used_r.add(i)
                used_c.add(j)
                pairs.append((i, j))
        return pairs
    if method == "hungarian":
        from scipy.optimize import linear_sum_assignment

        cost = np.where(iou >= thr, -iou, 1.0)
        rr, cc = linear_sum_assignment(cost)
        return [(int(i), int(j)) for i, j in zip(rr, cc) if iou[i, j] >= thr]
    raise ValueError(method)


def match_annotations(
    orig: tuple[np.ndarray, np.ndarray],
    new: tuple[np.ndarray, np.ndarray],
    thr: float = 0.5,
    class_aware: bool = True,
    method: str = "greedy",
) -> list[tuple[int, int, float]]:
    """Casa as caixas O com as caixas N de uma imagem. Retorna (índice em O, índice em N, IoU).

    class_aware=True só aceita pares da mesma classe (Tabela 2); False aceita qualquer classe (Figura 7).
    """
    (bo, co), (bn, cn) = orig, new
    iou = iou_xywh(bo, bn)
    if class_aware and iou.size:
        iou = np.where(co[:, None] == cn[None, :], iou, 0.0)
    return [(i, j, float(iou[i, j])) for i, j in match(iou, thr, method)]


# ---------------------------------------------------------------- filtros e subconjuntos


def boxes_per_image(coco: dict) -> Counter:
    cnt = Counter({im["id"]: 0 for im in coco["images"]})
    cnt.update(a["image_id"] for a in coco["annotations"])
    return cnt


def subset_images(coco: dict, keep_ids) -> dict:
    keep_ids = set(keep_ids)
    out = {k: v for k, v in coco.items() if k not in ("images", "annotations")}
    out["images"] = [im for im in coco["images"] if im["id"] in keep_ids]
    out["annotations"] = [a for a in coco["annotations"] if a["image_id"] in keep_ids]
    return out


def filter_max_boxes(coco: dict, max_boxes: int = MAX_BOXES) -> tuple[dict, list[int]]:
    """Remove imagens com mais de max_boxes caixas; mesma regra de anno_utils.coco.filter dos autores."""
    cnt = boxes_per_image(coco)
    drop = sorted(i for i, n in cnt.items() if n > max_boxes)
    return subset_images(coco, set(cnt) - set(drop)), drop


# ---------------------------------------------------------------- reescala para 800×600 (D-15)


def scale_coco(coco: dict, size=SIZE_REF, clamp: bool = True) -> dict:
    """Reescala as anotações como se as imagens tivessem size = (largura, altura), sem manter a proporção.

    Mesmo critério de anno_utils.coco.resize (to_size, clamp=True) dos autores: x e w escalam por
    L/W, y e h por A/H, e a área passa a ser w*h. O IoU entre duas caixas não muda com essa reescala.
    """
    wt, ht = size
    out = copy.deepcopy(coco)
    scale = {}
    for im in out["images"]:
        scale[im["id"]] = (wt / im["width"], ht / im["height"])
        im["width"], im["height"] = wt, ht
    for a in out["annotations"]:
        sx, sy = scale[a["image_id"]]
        x, y, w, h = a["bbox"]
        x, y, w, h = x * sx, y * sy, w * sx, h * sy
        if clamp:
            x, y = min(max(x, 0.0), wt), min(max(y, 0.0), ht)
            w, h = max(0.0, min(w, wt - x)), max(0.0, min(h, ht - y))
        a["bbox"] = [x, y, w, h]
        a["area"] = w * h
    return out


def scale_dets(dets: list[dict], coco_images: list[dict], size=SIZE_REF) -> list[dict]:
    """Reescala detecções (formato de resultados do COCO) para o mesmo referencial de scale_coco."""
    wt, ht = size
    wh = {im["id"]: (im["width"], im["height"]) for im in coco_images}
    out = []
    for d in dets:
        if d["image_id"] not in wh:
            continue
        sx, sy = wt / wh[d["image_id"]][0], ht / wh[d["image_id"]][1]
        x, y, w, h = d["bbox"]
        out.append({**d, "bbox": [x * sx, y * sy, w * sx, h * sy]})
    return out


def size_bin(area: float) -> str:
    return "small" if area < SMALL else ("medium" if area < MEDIUM else "large")


# ---------------------------------------------------------------- pycocotools


def coco_from_dict(d: dict):
    """Objeto pycocotools.COCO a partir de um dicionário, sem as mensagens da biblioteca."""
    from pycocotools.coco import COCO

    c = COCO()
    c.dataset = copy.deepcopy(d)
    with contextlib.redirect_stdout(io.StringIO()):
        c.createIndex()
    return c


def quiet(fn, *args, **kwargs):
    """Roda fn sem as mensagens que o pycocotools imprime."""
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*args, **kwargs)


# ---------------------------------------------------------------- relatórios em Markdown


def br(v, nd: int = 3) -> str:
    """Número no padrão brasileiro: 74.904 / 0,861. Strings passam sem mudança."""
    if isinstance(v, bool) or v is None:
        return str(v)
    if isinstance(v, (int, np.integer)):
        return f"{int(v):,}".replace(",", ".")
    if isinstance(v, (float, np.floating)):
        return f"{float(v):,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(v)


def md_table(headers: list[str], rows: list[list], nd: int = 3) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(br(v, nd) for v in r) + " |" for r in rows]
    return "\n".join(lines)
