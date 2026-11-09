"""UIQM (Underwater Image Quality Measure) das imagens de teste e o subconjunto das 30% piores (Tabela 9, D-20).

UIQM = 0,0282·UICM + 0,2953·UISM + 3,5753·UIConM (Panetta, Gao e Agaian, IEEE J. Ocean. Eng., 2016),
seguindo a implementação em Python mais usada na área (FUnIE-GAN, Evaluation/uqim_utils.py, lida em
09/11/2026), vetorizada em NumPy:
  UICM    médias alfa-aparadas (10% de cada lado) e variâncias dos canais oponentes R−G e (R+G)/2−B;
  UISM    EME (blocos de 10×10) do mapa de bordas de Sobel multiplicado pelo próprio canal, ponderado por
          0,299 / 0,587 / 0,144 (R/G/B; 0,144 é o valor do código de referência, onde 0,114 seria o usual);
  UIConM  logAMEE simplificado (blocos de 10×10 sobre os três canais), como no código de referência.
Como no código de referência, a divisão em blocos é inteira e a média aparada começa em T_aL + 1.

Variantes calculadas (A-11): "256" (imagem redimensionada para 256×256 com bicúbica, como em
FUnIE-GAN/measure_uiqm.py) e "nativo" (resolução original). Para cada uma, o subconjunto são as 30% imagens de
teste com menor UIQM (1.260 de 4.200), e as contagens de caixas são comparadas com as do artigo
(7.182 em O e 14.702 em N).

Saídas em results/uiqm/: uiqm_teste.csv, subconjunto_uiqm.json e uiqm.md.
Uso:  .venv/bin/python scripts/uiqm.py [--workers 10] [--validar 5] [--so-relatorio]
      --validar N compara a versão vetorizada com uma tradução literal do código de referência em N imagens.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image
from scipy import ndimage

from common import RESULTS, ann_path, boxes_per_image, br, filter_max_boxes, image_dir, load_coco, md_table, save_json

OUT = RESULTS / "uiqm"
C1, C2, C3 = 0.0282, 0.2953, 3.5753
LAMBDAS = (0.299, 0.587, 0.144)  # como no código de referência (FUnIE-GAN)
WINDOW = 10
FRACAO = 0.30
PAPER_COUNTS = {"O": 7182, "N": 14702, "imagens": 1260, "limiar": 0.095}


# ---------------------------------------------------------------------- versão vetorizada


def mu_a(x: np.ndarray, alpha_l: float = 0.1, alpha_r: float = 0.1) -> float:
    k = x.size
    t_l, t_r = math.ceil(alpha_l * k), math.floor(alpha_r * k)
    xs = np.sort(x, kind="stable")
    return float(xs[int(t_l + 1):int(k - t_r)].sum(dtype=np.float64) / (k - t_l - t_r))


def uicm(img: np.ndarray) -> float:
    r, g, b = (img[:, :, i].ravel() for i in range(3))
    rg = r - g
    yb = (r + g) / 2 - b
    m_rg, m_yb = mu_a(rg), mu_a(yb)
    s_rg = float(np.mean((rg.astype(np.float64) - m_rg) ** 2))
    s_yb = float(np.mean((yb.astype(np.float64) - m_yb) ** 2))
    return -0.0268 * math.sqrt(m_rg ** 2 + m_yb ** 2) + 0.1586 * math.sqrt(s_rg + s_yb)


def sobel(ch: np.ndarray) -> np.ndarray:
    mag = np.hypot(ndimage.sobel(ch, 0), ndimage.sobel(ch, 1))
    m = mag.max()
    return mag * (255.0 / m) if m > 0 else mag


def block_max_min(x: np.ndarray, w: int = WINDOW):
    k1, k2 = x.shape[1] // w, x.shape[0] // w
    x = x[:k2 * w, :k1 * w]
    if x.ndim == 2:
        b = x.reshape(k2, w, k1, w)
        return b.max(axis=(1, 3)), b.min(axis=(1, 3)), k1, k2
    b = x.reshape(k2, w, k1, w, x.shape[2])
    return b.max(axis=(1, 3, 4)), b.min(axis=(1, 3, 4)), k1, k2


def eme(x: np.ndarray, w: int = WINDOW) -> float:
    bmax, bmin, k1, k2 = block_max_min(x, w)
    ok = (bmin != 0) & (bmax != 0)
    return 2.0 / (k1 * k2) * float(np.log(bmax[ok].astype(np.float64) / bmin[ok]).sum())


def uism(img: np.ndarray) -> float:
    return sum(lam * eme(sobel(img[:, :, i]) * img[:, :, i]) for i, lam in enumerate(LAMBDAS))


def uiconm(img: np.ndarray, w: int = WINDOW) -> float:
    bmax, bmin, k1, k2 = block_max_min(img, w)
    top = (bmax - bmin).astype(np.float64)
    bot = (bmax + bmin).astype(np.float64)
    ok = (top != 0) & (bot != 0) & np.isfinite(top) & np.isfinite(bot)
    r = top[ok] / bot[ok]
    return -1.0 / (k1 * k2) * float((r * np.log(r)).sum())


def get_uiqm(img: np.ndarray) -> tuple[float, float, float, float]:
    x = img.astype(np.float32)
    a, b, c = uicm(x), uism(x), uiconm(x)
    return C1 * a + C2 * b + C3 * c, a, b, c


# ---------------------------------------------------------------------- tradução literal do código de referência


def _ref_uiqm(x: np.ndarray) -> float:
    """FUnIE-GAN/Evaluation/uqim_utils.py com os laços originais (divisões k1, k2 inteiras, como no Python 2)."""
    x = x.astype(np.float32)

    def ref_mu_a(v, al=0.1, ar=0.1):
        v = sorted(v)
        k = len(v)
        tl, tr = math.ceil(al * k), math.floor(ar * k)
        return (1 / (k - tl - tr)) * sum(v[int(tl + 1):int(k - tr)])

    def ref_s_a(v, mu):
        return sum((p - mu) ** 2 for p in v) / len(v)

    def ref_uicm(x):
        r, g, b = x[:, :, 0].flatten(), x[:, :, 1].flatten(), x[:, :, 2].flatten()
        rg, yb = r - g, ((r + g) / 2) - b
        mrg, myb = ref_mu_a(rg), ref_mu_a(yb)
        return -0.0268 * math.sqrt(mrg ** 2 + myb ** 2) + 0.1586 * math.sqrt(ref_s_a(rg, mrg) + ref_s_a(yb, myb))

    def ref_eme(x, ws):
        k1, k2 = x.shape[1] // ws, x.shape[0] // ws
        w = 2. / (k1 * k2)
        val = 0
        for l in range(k1):
            for k in range(k2):
                blk = x[k * ws:ws * (k + 1), l * ws:ws * (l + 1)]
                mx, mn = np.max(blk), np.min(blk)
                if mn != 0.0 and mx != 0.0:
                    val += math.log(mx / mn)
        return w * val

    def ref_sobel(c):
        mag = np.hypot(ndimage.sobel(c, 0), ndimage.sobel(c, 1))
        mag *= 255.0 / np.max(mag)
        return mag

    def ref_uism(x):
        return sum(lam * ref_eme(np.multiply(ref_sobel(x[:, :, i]), x[:, :, i]), 10) for i, lam in enumerate(LAMBDAS))

    def ref_uiconm(x, ws):
        k1, k2 = x.shape[1] // ws, x.shape[0] // ws
        w = -1. / (k1 * k2)
        val = 0
        for l in range(k1):
            for k in range(k2):
                blk = x[k * ws:ws * (k + 1), l * ws:ws * (l + 1), :]
                mx, mn = np.max(blk), np.min(blk)
                top, bot = mx - mn, mx + mn
                if not (math.isnan(top) or math.isnan(bot) or bot == 0.0 or top == 0.0):
                    val += (top / bot) * math.log(top / bot)
        return w * val

    return C1 * ref_uicm(x) + C2 * ref_uism(x) + C3 * ref_uiconm(x, 10)


# ---------------------------------------------------------------------- execução


def load_rgb(path, size=None) -> np.ndarray:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if size:
            im = im.resize(size, Image.BICUBIC)
        return np.asarray(im)


def worker(item):
    file_name = item
    path = image_dir("test") / file_name
    q256 = get_uiqm(load_rgb(path, (256, 256)))
    qnat = get_uiqm(load_rgb(path))
    return file_name, q256, qnat


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--validar", type=int, default=0, help="compara com o código de referência em N imagens")
    ap.add_argument("--so-relatorio", action="store_true", help="refaz só o relatório a partir de uiqm_teste.csv")
    args = ap.parse_args()

    O, N = load_coco(ann_path("O", "test")), load_coco(ann_path("N", "test"))
    images = sorted(O["images"], key=lambda im: im["file_name"])

    if args.validar:
        print(f"Validando contra a tradução literal do código de referência em {args.validar} imagens (256×256)...")
        rng = np.random.default_rng(0)
        for im in rng.choice(images, size=args.validar, replace=False):
            x = load_rgb(image_dir("test") / im["file_name"], (256, 256))
            a, b = get_uiqm(x)[0], _ref_uiqm(x)
            print(f"  {im['file_name']}: vetorizado {a:.6f}  referência {b:.6f}  diferença {abs(a - b):.2e}")
        return

    if not args.so_relatorio:
        print(f"Calculando o UIQM de {len(images)} imagens de teste com {args.workers} processos...")
        res = {}
        with ProcessPoolExecutor(args.workers) as ex:
            for k, (fn, q256, qnat) in enumerate(ex.map(worker, [im["file_name"] for im in images], chunksize=8), 1):
                res[fn] = (q256, qnat)
                if k % 500 == 0:
                    print(f"  {k}/{len(images)}")
        OUT.mkdir(parents=True, exist_ok=True)
        with open(OUT / "uiqm_teste.csv", "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["file_name", "image_id", "width", "height", "uiqm_256", "uicm_256", "uism_256", "uiconm_256",
                         "uiqm_nativo", "uicm_nativo", "uism_nativo", "uiconm_nativo"])
            for im in images:
                q256, qnat = res[im["file_name"]]
                wr.writerow([im["file_name"], im["id"], im["width"], im["height"], *[f"{v:.6f}" for v in q256],
                             *[f"{v:.6f}" for v in qnat]])

    # a partir daqui, tudo sai do CSV (permite refazer o relatório sem recalcular)
    res = {}
    with open(OUT / "uiqm_teste.csv") as f:
        for r in csv.DictReader(f):
            res[r["file_name"]] = (tuple(float(r[f"{k}_256"]) for k in ("uiqm", "uicm", "uism", "uiconm")),
                                   tuple(float(r[f"{k}_nativo"]) for k in ("uiqm", "uicm", "uism", "uiconm")))

    # subconjuntos e conferência com o artigo (A-11)
    cntO, cntN = boxes_per_image(O), boxes_per_image(N)
    _, dropO = filter_max_boxes(O)
    _, dropN = filter_max_boxes(N)
    n_sel = round(FRACAO * len(images))
    summary, subsets = {}, {}
    for var, idx in (("256", 0), ("nativo", 1)):
        vals = np.array([res[im["file_name"]][idx][0] for im in images])
        order = np.argsort(vals, kind="stable")
        sel = [images[i]["id"] for i in order[:n_sel]]
        subsets[var] = sorted(sel)
        summary[var] = {
            "imagens": len(sel), "limiar_percentil_30": float(vals[order[n_sel - 1]]),
            "uiqm_min": float(vals.min()), "uiqm_mediana": float(np.median(vals)), "uiqm_max": float(vals.max()),
            "caixas_O": int(sum(cntO[i] for i in sel)), "caixas_N": int(sum(cntN[i] for i in sel)),
            "caixas_O_sem_imagens_>100": int(sum(cntO[i] for i in sel if i not in set(dropO))),
            "caixas_N_sem_imagens_>100": int(sum(cntN[i] for i in sel if i not in set(dropN))),
            "imagens_>100_em_N_no_subconjunto": len(set(sel) & set(dropN)),
        }
    a = np.array([res[im["file_name"]][0][0] for im in images])
    b = np.array([res[im["file_name"]][1][0] for im in images])
    rank_corr = float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])
    overlap = len(set(subsets["256"]) & set(subsets["nativo"]))
    save_json({"descricao": "IDs (teste) das 30% imagens com menor UIQM em cada variante (D-20). Principal: ver D-20.",
               "variantes": subsets, "resumo": summary}, OUT / "subconjunto_uiqm.json", indent=1)

    md = ["# UIQM das imagens de teste (Tabela 9, D-20, A-11)", "",
          f"Gerado em {dt.datetime.now().isoformat(timespec='seconds')} por `scripts/uiqm.py`. Implementação: "
          "tradução vetorizada de FUnIE-GAN/Evaluation/uqim_utils.py.", "",
          md_table(["", "Artigo", "256×256", "Resolução original"], [
              ["Imagens no subconjunto (30%)", PAPER_COUNTS["imagens"], summary["256"]["imagens"], summary["nativo"]["imagens"]],
              ["Limiar (percentil 30)", PAPER_COUNTS["limiar"], summary["256"]["limiar_percentil_30"],
               summary["nativo"]["limiar_percentil_30"]],
              ["UIQM mínimo / mediano / máximo", "—",
               f"{br(summary['256']['uiqm_min'])} / {br(summary['256']['uiqm_mediana'])} / {br(summary['256']['uiqm_max'])}",
               f"{br(summary['nativo']['uiqm_min'])} / {br(summary['nativo']['uiqm_mediana'])} / {br(summary['nativo']['uiqm_max'])}"],
              ["Caixas de O no subconjunto", PAPER_COUNTS["O"], summary["256"]["caixas_O"], summary["nativo"]["caixas_O"]],
              ["Caixas de N no subconjunto", PAPER_COUNTS["N"], summary["256"]["caixas_N"], summary["nativo"]["caixas_N"]],
              ["Caixas de O, sem imagens com mais de 100", "—", summary["256"]["caixas_O_sem_imagens_>100"],
               summary["nativo"]["caixas_O_sem_imagens_>100"]],
              ["Caixas de N, sem imagens com mais de 100", "—", summary["256"]["caixas_N_sem_imagens_>100"],
               summary["nativo"]["caixas_N_sem_imagens_>100"]],
              ["Imagens com mais de 100 caixas em N no subconjunto", "—",
               summary["256"]["imagens_>100_em_N_no_subconjunto"], summary["nativo"]["imagens_>100_em_N_no_subconjunto"]],
          ]), "",
          f"Concordância entre as variantes: correlação de postos {br(rank_corr)}; {br(overlap)} das {br(n_sel)} imagens "
          "aparecem nos dois subconjuntos.", "",
          "## Critérios alternativos (A-14)", "",
          "Para tentar reconstruir a seleção dos autores, as contagens de caixas das 1.260 imagens escolhidas por "
          "outros critérios. Nenhum reproduz as duas contagens do artigo (7.182 em O e 14.702 em N) ao mesmo tempo.", ""]
    rows = []
    names = {0: "UIQM", 1: "UICM", 2: "UISM", 3: "UIConM"}
    for var, idx in (("256", 0), ("nativo", 1)):
        for comp in range(4):
            v = np.array([res[im["file_name"]][idx][comp] for im in images])
            for lado, order in (("30% menores", np.argsort(v, kind="stable")), ("30% maiores", np.argsort(-v, kind="stable"))):
                sel = [images[i]["id"] for i in order[:n_sel]]
                rows.append([f"{names[comp]} ({var})", lado, sum(cntO[i] for i in sel), sum(cntN[i] for i in sel),
                             sum(cntN[i] for i in sel if i not in set(dropN))])
    rng = np.random.default_rng(0)
    ids_all = np.array([im["id"] for im in images])
    rnd = [(sum(cntO[i] for i in s_), sum(cntN[i] for i in s_)) for s_ in
           (rng.choice(ids_all, n_sel, replace=False) for _ in range(200))]
    ro, rn = np.array(rnd).T
    md.append(md_table(["Medida", "Critério", "Caixas de O", "Caixas de N", "Caixas de N sem imagens com mais de 100"],
                       [["Artigo", "30% menores UIQM", PAPER_COUNTS["O"], PAPER_COUNTS["N"], "—"], *rows,
                        ["Sorteio aleatório (200 vezes)", "média ± desvio", f"{br(ro.mean(), 0)} ± {br(ro.std(), 0)}",
                         f"{br(rn.mean(), 0)} ± {br(rn.std(), 0)}", "—"]]))
    md += [""]
    (OUT / "uiqm.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
