#!/usr/bin/env python3
"""Verify the gbm-sc environment: interpreter, core imports, and the scanpy
code paths the CD44-payload screen actually exercises.

Run:  ./env/gbm-sc/bin/python env/verify_env.py
Exits non-zero if anything required is missing or broken.
"""
from __future__ import annotations

import importlib
import importlib.metadata as md
import platform
import sys

# Packages the screen imports directly, in the order they matter.
REQUIRED = [
    "numpy", "scipy", "pandas",
    "anndata", "h5py", "pyarrow",
    "scanpy", "matplotlib",
    "igraph", "leidenalg",
    "pydeseq2", "statsmodels", "sklearn",
    "numba", "joblib", "requests", "tqdm", "adjustText",
]

# Distribution names differ from import names for a few of these.
DIST = {"sklearn": "scikit-learn", "adjustText": "adjusttext", "igraph": "igraph"}


def version_of(mod_name: str) -> str:
    try:
        return md.version(DIST.get(mod_name, mod_name))
    except Exception:
        return "?"


def main() -> int:
    print(f"python   {platform.python_version()}  {platform.machine()}  ({sys.executable})")
    if sys.version_info[:2] != (3, 12):
        print(f"  WARN expected Python 3.12.x, got {platform.python_version()}")

    failures: list[tuple[str, str]] = []
    print("\nimports:")
    for name in REQUIRED:
        try:
            importlib.import_module(name)
        except Exception as exc:                      # noqa: BLE001 - report, don't raise
            failures.append((name, f"{type(exc).__name__}: {exc}"))
            print(f"  FAIL {name:12s} {type(exc).__name__}: {exc}")
        else:
            print(f"  ok   {name:12s} {version_of(name)}")

    # Exercise the specific APIs the session used, so a silently broken optional
    # backend (igraph-flavoured leiden, in particular) fails here and not mid-run.
    print("\nfunctional checks:")
    if not failures:
        try:
            import warnings

            import numpy as np
            import scanpy as sc
            from anndata import AnnData

            rng = np.random.default_rng(0)
            # Keep n_vars above calculate_qc_metrics' default percent_top=(50,100,200,500),
            # otherwise it raises IndexError on the top-segment proportions.
            adata = AnnData(rng.poisson(1.0, size=(300, 600)).astype("float32"))
            adata.var_names = [f"G{i}" for i in range(adata.n_vars)]

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                sc.pp.calculate_qc_metrics(adata, inplace=True)
                sc.pp.normalize_total(adata, target_sum=1e4)
                sc.pp.log1p(adata)
                sc.pp.highly_variable_genes(adata, n_top_genes=200)
                sc.pp.pca(adata, n_comps=10)
                sc.pp.neighbors(adata, n_neighbors=10)
                # flavor="igraph" is what the session used; needs python-igraph.
                sc.tl.leiden(adata, flavor="igraph", n_iterations=2, directed=False)
                sc.tl.score_genes(adata, gene_list=list(adata.var_names[:5]), score_name="sig")

            n_clusters = adata.obs["leiden"].nunique()
            print(f"  ok   scanpy pipeline (qc/norm/log1p/hvg/pca/neighbors/leiden/score_genes)"
                  f" -> {n_clusters} clusters")
        except Exception as exc:                      # noqa: BLE001
            failures.append(("scanpy-pipeline", f"{type(exc).__name__}: {exc}"))
            print(f"  FAIL scanpy pipeline  {type(exc).__name__}: {exc}")

        # Chunked h5ad reading is how sccount.py keeps peak RAM bounded.
        try:
            from anndata.io import read_elem, sparse_dataset  # noqa: F401
            print("  ok   anndata.io.read_elem / sparse_dataset (chunked h5ad reads)")
        except Exception as exc:                      # noqa: BLE001
            failures.append(("anndata.io", f"{type(exc).__name__}: {exc}"))
            print(f"  FAIL anndata.io       {type(exc).__name__}: {exc}")

        try:
            from pydeseq2.dds import DeseqDataSet  # noqa: F401
            from pydeseq2.ds import DeseqStats     # noqa: F401
            print("  ok   pydeseq2 DeseqDataSet / DeseqStats (pseudobulk DE)")
        except Exception as exc:                      # noqa: BLE001
            failures.append(("pydeseq2", f"{type(exc).__name__}: {exc}"))
            print(f"  FAIL pydeseq2         {type(exc).__name__}: {exc}")
    else:
        print("  skipped (imports failed)")

    print()
    if failures:
        print(f"FAILED ({len(failures)}):")
        for name, err in failures:
            print(f"  - {name}: {err}")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
