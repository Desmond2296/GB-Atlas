"""Per-section Visium scoring: TAM content per spot, then candidate detection in
TAM-high vs TAM-low spots. The TAM signature deliberately excludes every gene that
is a screen candidate, so the enrichment test is not circular."""
import glob, os, json
import numpy as np, pandas as pd, scipy.sparse as sp
import scanpy as sc

TAM_SIG = ["AIF1", "C1QA", "C1QB", "C1QC", "CD68", "ITGAM", "CYBB", "LST1", "LAPTM5", "CD14", "FCGR1A"]


def load_section(series, gsm, mode, root="raw/spatial"):
    d = f"{root}/{series}"
    if mode == "h5":
        f = glob.glob(f"{d}/{gsm}_*filtered_feature_bc_matrix.h5")
        if not f:
            return None
        A = sc.read_10x_h5(f[0])
    else:
        pre = glob.glob(f"{d}/{gsm}_*_matrix.mtx.gz")
        if not pre:
            return None
        pre = pre[0].replace("matrix.mtx.gz", "")
        A = sc.read_mtx(pre + "matrix.mtx.gz").T
        bc = pd.read_csv(pre + "barcodes.tsv.gz", header=None)[0].values
        ft = pd.read_csv(pre + "features.tsv.gz", header=None, sep="\t")
        A.obs_names = bc
        A.var_names = pd.Index(ft[1].values if ft.shape[1] > 1 else ft[0].values)
    A.var_names_make_unique()
    return A


def score_section_all(A, min_counts=200, q=(0.33, 0.67)):
    """Genome-wide version: per-gene detection and depth-normalised mean in TAM-high vs
    TAM-low spots, computed with sparse column operations rather than a per-gene loop."""
    X = A.X
    if not sp.isspmatrix_csr(X):
        X = sp.csr_matrix(X)
    tot = np.asarray(X.sum(axis=1)).ravel()
    keep = tot >= min_counts
    X, tot = X[keep], tot[keep]
    if X.shape[0] < 100:
        return None, None
    genes = pd.Index(A.var_names)
    sig_idx = [genes.get_loc(g) for g in TAM_SIG if g in genes]
    sig = np.asarray(X[:, sig_idx].sum(axis=1)).ravel() / tot * 1e4
    lo, hi = np.quantile(sig, q[0]), np.quantile(sig, q[1])
    inv = sp.diags(1.0 / tot)
    Xn = (inv @ X).tocsr() * 1e4                       # per-spot depth-normalised
    out = {}
    for lab, m in (("TAM_high", sig >= hi), ("TAM_low", sig <= lo)):
        n = int(m.sum())
        out[f"pct_{lab}"] = 100.0 * X[m].getnnz(axis=0) / max(n, 1)
        out[f"cp10k_{lab}"] = np.asarray(Xn[m].mean(axis=0)).ravel()
        out[f"n_{lab}"] = n
    df = pd.DataFrame({"gene": genes.values,
                       "pct_TAM_high": out["pct_TAM_high"], "pct_TAM_low": out["pct_TAM_low"],
                       "cp10k_TAM_high": out["cp10k_TAM_high"], "cp10k_TAM_low": out["cp10k_TAM_low"]})
    df = df[(df.pct_TAM_high > 0) | (df.pct_TAM_low > 0)]
    qc = {"n_spots": int(X.shape[0]), "median_umi": float(np.median(tot)),
          "n_high": out["n_TAM_high"], "n_low": out["n_TAM_low"]}
    return df, qc


def score_section(A, candidates, min_counts=200, q=(0.33, 0.67)):
    """Returns (per-candidate stats DataFrame, section-level QC dict)."""
    X = A.X
    if not sp.isspmatrix_csr(X):
        X = sp.csr_matrix(X)
    tot = np.asarray(X.sum(axis=1)).ravel()
    keep = tot >= min_counts
    X, tot = X[keep], tot[keep]
    if X.shape[0] < 100:
        return None, None
    genes = pd.Index(A.var_names)
    sig_idx = [genes.get_loc(g) for g in TAM_SIG if g in genes]
    sig = np.asarray(X[:, sig_idx].sum(axis=1)).ravel() / tot * 1e4      # TAM signature, depth-normalised
    lo, hi = np.quantile(sig, q[0]), np.quantile(sig, q[1])
    grp = np.where(sig >= hi, "TAM_high", np.where(sig <= lo, "TAM_low", "mid"))
    rows = []
    for g in candidates:
        if g not in genes:
            continue
        col = np.asarray(X[:, genes.get_loc(g)].todense()).ravel()
        r = {"gene": g}
        for lab in ("TAM_high", "TAM_low"):
            m = grp == lab
            r[f"pct_{lab}"] = 100.0 * (col[m] > 0).mean()
            r[f"cp10k_{lab}"] = float((col[m] / tot[m]).mean() * 1e4)
        r["n_high"], r["n_low"] = int((grp == "TAM_high").sum()), int((grp == "TAM_low").sum())
        rows.append(r)
    qc = {"n_spots": int(X.shape[0]), "median_umi": float(np.median(tot)),
          "tam_sig_genes": len(sig_idx), "tam_high_cut": float(hi), "tam_low_cut": float(lo)}
    return pd.DataFrame(rows), qc
