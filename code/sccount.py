"""Compartment x gene detection/abundance statistics from CELLxGENE h5ad files,
computed by chunked reads of the raw count matrix so peak RAM stays bounded."""
import h5py, numpy as np, pandas as pd, scipy.sparse as sp
from anndata.io import read_elem, sparse_dataset

COMPARTMENT_RULES = [
    ("malignant",   ["malignant", "neoplastic", "tumor cell", "tumour cell", "glioma cell",
                     "neuroblast", "cancer", "gbm", "tumor", "opc-like", "ac-like", "mes-like",
                     "npc-like", "oc-like"]),
    ("myeloid_TAM", ["macrophage", "microglia", "microglial", "myeloid", "monocyte", "tam",
                     "mdsc", "histiocyt"]),
    ("dendritic",   ["dendritic", "pdc", "cdc"]),
    ("granulocyte", ["neutrophil", "granulocyte", "mast", "eosinophil", "basophil"]),
    ("T_NK",        ["t cell", "t-cell", "lymphocyte", "natural killer", "nk cell", "cd8", "cd4",
                     "regulatory t", "treg", "tcell"]),
    ("B_plasma",    ["b cell", "b-cell", "plasma cell", "plasmablast"]),
    ("oligo_OPC",   ["oligodendrocyte", "opc", "oligo"]),
    ("astrocyte",   ["astrocyte", "astroglia", "radial glia"]),
    ("neuron",      ["neuron", "neural", "granule cell", "purkinje", "interneuron"]),
    ("vascular",    ["endothelial", "pericyte", "mural", "smooth muscle", "fibroblast",
                     "vascular", "vlmc", "stromal", "mesenchymal stem"]),
    ("erythroid",   ["erythro", "red blood"]),
]


def harmonise(label):
    """Map a free-text or ontology cell-type label onto the harmonised compartment vocabulary."""
    s = str(label).lower().strip()
    if s in ("nan", "", "none", "unknown", "na"):
        return "unassigned"
    for name, keys in COMPARTMENT_RULES:
        for k in keys:
            if k in s:
                return name
    return "other"


def open_counts(path):
    """Return (h5py file, sparse dataset of raw counts, gene symbols, obs DataFrame, layer name)."""
    f = h5py.File(path, "r")
    layer = "raw/X" if "raw" in f and "X" in f["raw"] else "X"
    X = sparse_dataset(f[layer])
    vgrp = "raw/var" if layer.startswith("raw") else "var"
    var = read_elem(f[vgrp])
    sym = var["feature_name"].astype(str).values if "feature_name" in var.columns else var.index.astype(str).values
    obs = read_elem(f["obs"])
    return f, X, sym, obs, layer


def compartment_stats(path, compartment, donor=None, chunk=20000, per_donor_for=()):
    """Accumulate per-compartment n_cells, per-gene detection counts and count sums.

    compartment : array-like of harmonised compartment labels, one per cell
    donor       : optional array-like of donor ids, for per-donor stats on selected compartments
    Returns (wide DataFrame indexed by gene, per-donor long DataFrame or None, meta dict).
    """
    f, X, sym, obs, layer = open_counts(path)
    n, g = X.shape
    comp = np.asarray(compartment, dtype=object)
    assert len(comp) == n, (len(comp), n)
    cats = sorted(set(comp))
    ci = {c: i for i, c in enumerate(cats)}
    code = np.array([ci[c] for c in comp], dtype=np.int32)

    det = np.zeros((len(cats), g), dtype=np.int64)
    tot = np.zeros((len(cats), g), dtype=np.float64)
    ncell = np.bincount(code, minlength=len(cats)).astype(np.int64)

    pd_keys, pd_det, pd_tot, pd_n = None, None, None, None
    if donor is not None and len(per_donor_for):
        dn = np.asarray(donor, dtype=object)
        sel_mask = np.isin(comp, list(per_donor_for))
        keys = sorted({(c, dd) for c, dd in zip(comp[sel_mask], dn[sel_mask])})
        pd_keys = {k: i for i, k in enumerate(keys)}
        pd_det = np.zeros((len(keys), g), dtype=np.int32)
        pd_tot = np.zeros((len(keys), g), dtype=np.float32)
        pd_n = np.zeros(len(keys), dtype=np.int64)
        pcode = np.full(n, -1, dtype=np.int32)
        for i in range(n):
            if sel_mask[i]:
                pcode[i] = pd_keys[(comp[i], dn[i])]
        for i, c in enumerate(np.bincount(pcode[pcode >= 0], minlength=len(keys))):
            pd_n[i] = c

    maxv = 0.0
    cell_tot = np.zeros(n, dtype=np.float64)
    cell_genes = np.zeros(n, dtype=np.int32)
    for s in range(0, n, chunk):
        e = min(s + chunk, n)
        M = X[s:e]
        if not sp.isspmatrix_csr(M):
            M = sp.csr_matrix(M)
        M.eliminate_zeros()
        maxv = max(maxv, float(M.data.max()) if M.data.size else 0.0)
        cell_tot[s:e] = np.asarray(M.sum(axis=1)).ravel()
        cell_genes[s:e] = M.getnnz(axis=1)
        cc = code[s:e]
        for k in np.unique(cc):
            S = M[cc == k]
            det[k] += S.getnnz(axis=0).astype(np.int64)
            tot[k] += np.asarray(S.sum(axis=0)).ravel()
            del S
        if pd_keys is not None:
            pc = pcode[s:e]
            for k in np.unique(pc):
                if k < 0:
                    continue
                S = M[pc == k]
                pd_det[k] += S.getnnz(axis=0).astype(np.int32)
                pd_tot[k] += np.asarray(S.sum(axis=0)).ravel().astype(np.float32)
                del S
        del M
    f.close()

    rows = []
    for c, i in ci.items():
        libsize = tot[i].sum()
        rows.append(pd.DataFrame({
            "compartment": c, "gene": sym, "n_cells": ncell[i],
            "n_detected": det[i], "sum_counts": tot[i],
            "pct": 100.0 * det[i] / max(ncell[i], 1),
            "mean_cpm": 1e6 * tot[i] / max(libsize, 1.0),
        }))
    wide = pd.concat(rows, ignore_index=True)

    per_donor = None
    if pd_keys is not None:
        pr = []
        for (c, dd), i in pd_keys.items():
            if pd_n[i] < 20:
                continue
            pr.append(pd.DataFrame({"compartment": c, "donor": dd, "gene": sym,
                                    "n_cells": pd_n[i], "n_detected": pd_det[i],
                                    "pct": 100.0 * pd_det[i] / pd_n[i]}))
        per_donor = pd.concat(pr, ignore_index=True) if pr else None

    meta = {"path": path, "layer": layer, "n_cells": int(n), "n_genes": int(g),
            "max_value": maxv, "integer_counts": bool(abs(maxv - round(maxv)) < 1e-6),
            "compartments": {c: int(ncell[i]) for c, i in ci.items()},
            "median_umi": {c: float(np.median(cell_tot[comp == c])) for c in cats},
            "median_genes": {c: float(np.median(cell_genes[comp == c])) for c in cats}}
    return wide, per_donor, meta
