#!/usr/bin/env python3
"""Build and verify the data manifest for the GB Atlas screen.

The sequencing payloads (~55 G across raw/, clean/, atlas/) are too large to
version as git blobs, so the repository tracks their *identity* instead: path,
size, SHA-256, and the CELLxGENE / GEO accession they came from. That makes the
data verifiable and re-fetchable without putting 55 G into git history.

Usage:
    ./env/gbm-sc/bin/python code/make_manifest.py                 # build manifest
    ./env/gbm-sc/bin/python code/make_manifest.py --check         # verify hashes
    ./env/gbm-sc/bin/python code/make_manifest.py --quick         # size/mtime only
    ./env/gbm-sc/bin/python code/make_manifest.py --dirs raw clean

Writes ``data/MANIFEST.csv``. Hashing 55 G takes a few minutes; use --quick for a
fast size-only pass, or --check to validate an existing manifest.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST = REPO_ROOT / "data" / "MANIFEST.csv"

# Directories holding tracked payloads, and the tier each represents.
DATA_DIRS = {
    "raw": "source download",
    "clean": "QC'd / harmonised",
    "atlas": "assembled + screen output",
    "logs": "fetch manifests / QC tables",
    "ref": "external annotation",
}

# Extensions worth hashing. Everything else in those trees is skipped.
TRACKED_SUFFIXES = {
    ".h5ad", ".h5", ".parquet", ".csv", ".tsv", ".gz", ".mtx",
    ".json", ".loom", ".soft", ".md", ".py", ".sh", ".txt",
}

SKIP_NAMES = {".DS_Store"}

# Dataset provenance, from docs/atlas_inventory.csv. CELLxGENE datasets are keyed
# by the short collection hash that appears in the filename; GEO by accession.
ACCESSION_SOURCE = {
    "c888b684": ("CELLxGENE", "Core GBmap — adult glioblastoma", "discovery-naive"),
    "843c1459": ("CELLxGENE", "Paediatric HGG, whole tissue", "discovery-naive"),
    "4fa18826": ("CELLxGENE", "Paediatric HGG, myeloid subset", "discovery-naive"),
    "afae4675": ("CELLxGENE", "High-risk neuroblastoma, whole", "discovery-naive"),
    "7b95971d": ("CELLxGENE", "Neuroblastoma, macrophage subset", "discovery-naive"),
    "GSE242790": ("GEO", "EGFRvIII CAR-T + pembrolizumab, adult GBM", "treated-CART"),
    "GSE261235": ("GEO", "IL13BBz CAR-T, paediatric CNS tumours", "treated-CART"),
    "GSE186802": ("GEO", "GD2 CAR-T, H3K27M DMG", "treated-CART"),
    "GSE255850": ("GEO", "IL13Ra2 CAR-T, product only", "treated-CART"),
    "GSE284343": ("GEO", "GD2 first-gen CAR, neuroblastoma", "treated-CART"),
}

GEO_RE = re.compile(r"(GSE\d+)")
CXG_RE = re.compile(r"_([0-9a-f]{8})\b")

# The harmonised copies in clean/ drop the collection hash from their filename, so
# map them back to their upstream accession by name.
NAME_TO_ACCESSION = {
    "native_adultGBM_GBmap": "c888b684",
    "native_pedHGG_whole": "843c1459",
    "native_pedHGG_myeloid": "4fa18826",
    "native_NBL_whole": "afae4675",
    "native_NBL_macrophage": "7b95971d",
}


def classify(rel_path: str) -> tuple[str, str, str]:
    """Return (accession, source, dataset) for a repo-relative path.

    Files under atlas/ are assembled *from* the sources, so they carry no upstream
    accession of their own and are labelled as derived instead.
    """
    stem = os.path.basename(rel_path)
    base = stem.split(".")[0]

    if rel_path.split(os.sep)[0] == "atlas":
        return "", "derived", "assembled from clean/ — regenerate, do not re-fetch"

    key = NAME_TO_ACCESSION.get(base)
    if key is None:
        for candidate in (GEO_RE.search(rel_path), CXG_RE.search(stem)):
            if candidate:
                key = candidate.group(1)
                break

    if key is None:
        return "", "", ""
    if key in ACCESSION_SOURCE:
        source, dataset, _tier = ACCESSION_SOURCE[key]
        return key, source, dataset
    return key, "GEO" if key.startswith("GSE") else "CELLxGENE", ""


def sha256_of(path: Path, chunk: int = 8 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def collect(dirs: list[str]) -> list[Path]:
    found: list[Path] = []
    for name in dirs:
        root = REPO_ROOT / name
        if not root.is_dir():
            print(f"  note: {name}/ not present, skipped")
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for fn in filenames:
                if fn in SKIP_NAMES or fn.startswith("._"):
                    continue
                p = Path(dirpath) / fn
                suffixes = {s.lower() for s in p.suffixes}
                if suffixes & TRACKED_SUFFIXES:
                    found.append(p)
    return sorted(found)


def human(n: int) -> str:
    x = float(n)
    for unit in ("B", "K", "M", "G", "T"):
        if abs(x) < 1024 or unit == "T":
            return f"{x:.1f}{unit}" if unit != "B" else f"{int(x)}B"
        x /= 1024
    return f"{x:.1f}T"


def build(dirs: list[str], *, quick: bool, workers: int) -> int:
    files = collect(dirs)
    total = sum(f.stat().st_size for f in files)
    print(f"\n{len(files)} files, {human(total)} total"
          f"{' (quick: no hashing)' if quick else ''}\n")

    rows: list[dict] = []
    done = {"n": 0, "bytes": 0}

    def work(path: Path) -> dict:
        st = path.stat()
        rel = str(path.relative_to(REPO_ROOT))
        accession, source, dataset = classify(rel)
        digest = "" if quick else sha256_of(path)
        done["n"] += 1
        done["bytes"] += st.st_size
        pct = 100.0 * done["bytes"] / total if total else 100.0
        print(f"  [{done['n']:3d}/{len(files)}] {pct:5.1f}%  {human(st.st_size):>7}  {rel}",
              flush=True)
        return {
            "path": rel,
            "bytes": st.st_size,
            "size_h": human(st.st_size),
            "sha256": digest,
            "mtime": dt.datetime.fromtimestamp(st.st_mtime, dt.UTC).isoformat(timespec="seconds"),
            "accession": accession,
            "source": source,
            "dataset": dataset,
            "role": DATA_DIRS.get(rel.split(os.sep)[0], ""),
        }

    if quick:
        rows = [work(f) for f in files]
    else:
        # hashlib releases the GIL, so threads genuinely parallelise here. Keep the
        # count modest so we don't thrash the disk on multi-GB sequential reads.
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(work, files))

    rows.sort(key=lambda r: (-r["bytes"], r["path"]))
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    fields = ["path", "bytes", "size_h", "sha256", "mtime",
              "accession", "source", "dataset", "role"]
    with MANIFEST.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    print(f"\nwrote {MANIFEST.relative_to(REPO_ROOT)}  ({len(rows)} rows, {human(total)})")
    unknown = [r for r in rows if not r["accession"] and r["bytes"] > 50 << 20]
    if unknown:
        print(f"\n{len(unknown)} large file(s) with no recognised accession:")
        for r in unknown[:12]:
            print(f"  {r['size_h']:>7}  {r['path']}")
    return 0


def relabel() -> int:
    """Re-run classify() over an existing manifest, keeping the hashes as they are."""
    if not MANIFEST.exists():
        sys.exit(f"error: no manifest at {MANIFEST}. Build it first.")
    with MANIFEST.open() as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or [])
        rows = list(reader)

    changed = 0
    for row in rows:
        accession, source, dataset = classify(row["path"])
        before = (row["accession"], row["source"], row["dataset"])
        row["accession"], row["source"], row["dataset"] = accession, source, dataset
        if before != (accession, source, dataset):
            changed += 1

    with MANIFEST.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    print(f"relabelled {changed} of {len(rows)} rows (hashes untouched)")
    unknown = [r for r in rows if not r["source"] and r["bytes"] and int(r["bytes"]) > 50 << 20]
    print(f"large files still unattributed: {len(unknown)}")
    for r in unknown[:12]:
        print(f"  {r['size_h']:>7}  {r['path']}")
    return 0


def check(*, quick: bool, workers: int) -> int:
    if not MANIFEST.exists():
        sys.exit(f"error: no manifest at {MANIFEST}. Build it first.")
    with MANIFEST.open() as fh:
        rows = list(csv.DictReader(fh))
    print(f"verifying {len(rows)} entries from {MANIFEST.relative_to(REPO_ROOT)}"
          f"{' (quick: size only)' if quick else ''}\n")

    missing: list[str] = []
    resized: list[str] = []
    changed: list[str] = []

    def verify(row: dict) -> None:
        path = REPO_ROOT / row["path"]
        if not path.exists():
            missing.append(row["path"])
            return
        if path.stat().st_size != int(row["bytes"]):
            resized.append(row["path"])
            return
        if not quick and row["sha256"]:
            if sha256_of(path) != row["sha256"]:
                changed.append(row["path"])

    with ThreadPoolExecutor(max_workers=1 if quick else workers) as pool:
        list(pool.map(verify, rows))

    for label, items in (("MISSING", missing), ("SIZE CHANGED", resized),
                         ("HASH MISMATCH", changed)):
        if items:
            print(f"{label} ({len(items)}):")
            for p in items[:20]:
                print(f"  {p}")
            if len(items) > 20:
                print(f"  ... and {len(items) - 20} more")
            print()

    bad = len(missing) + len(resized) + len(changed)
    if bad:
        print(f"FAILED: {bad} of {len(rows)} entries do not match.")
        return 1
    print(f"OK: all {len(rows)} entries match.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify an existing manifest")
    ap.add_argument("--relabel", action="store_true",
                    help="refresh accession/source/dataset columns in place, no re-hashing")
    ap.add_argument("--quick", action="store_true", help="skip SHA-256 (size/mtime only)")
    ap.add_argument("--dirs", nargs="*", default=list(DATA_DIRS),
                    help=f"directories to scan (default: {' '.join(DATA_DIRS)})")
    ap.add_argument("--workers", type=int, default=4, help="parallel hash workers")
    args = ap.parse_args()

    if args.check:
        return check(quick=args.quick, workers=args.workers)
    if args.relabel:
        return relabel()
    return build(args.dirs, quick=args.quick, workers=args.workers)


if __name__ == "__main__":
    sys.exit(main())
