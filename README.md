# GB Atlas — pan-brain-cancer CD44-locus payload screen

Reproducible environment and recovered source for the screen originally run as
Claude Science session **`b22443e5`** ("Brain Cancer Atlas & CAR-T Engineering
Plan", 2026-09-21 → 2026-09-27).

The goal of the original screen: across human paediatric/adult glioblastoma,
diffuse midline glioma and neuroblastoma — with and without CAR-T treatment —
rank candidate molecules to knock into the **CD44 locus** of a pan-brain-cancer
CAR-T cell, for co-injection with iPSC-derived (yolk-sac origin) macrophages into
NSG mice.

> **Status: environment only.** Nothing in the analysis has been re-run here. The
> pipeline is staged for step-by-step execution — see
> [Running the screen](#running-the-screen).

---

## Quick start

```bash
# rebuild the environment (exact, from the lockfile)
bash env/setup_env.sh

# activate it
source env/gbm-sc/bin/activate

# or call it directly without activating
./env/gbm-sc/bin/python env/verify_env.py
```

`env/setup_env.sh --resolve` re-resolves the newest compatible versions from
`env/requirements.txt` and refreshes the lockfile.

---

## Environment

| | |
|---|---|
| Env name | `gbm-sc` (matches the original session) |
| Python | 3.12.14, arm64, uv-managed interpreter |
| Manager | [`uv`](https://docs.astral.sh/uv/) |
| Location | `env/gbm-sc/` (git-ignored, rebuildable) |
| Pins | `env/requirements.lock.txt` (66 packages) |

Key versions: `scanpy 1.12.4`, `anndata 0.13.4`, `numpy 2.5.3`, `pandas 3.0.6`,
`scipy 1.18.1`, `h5py 3.16.0`, `pyarrow 25.0.1`, `pydeseq2 0.5.4`,
`igraph 1.0.0`, `leidenalg 0.12.0`.

**Why `uv` and not conda?** The miniconda install on this machine is an x86_64
build on an arm64 host — `conda` fails with `bad CPU type in executable`. `uv` is
native arm64 and pins the interpreter itself, so the env does not depend on
whichever `python3.12` happens to be on `PATH`.

`env/verify_env.py` goes past import checks and exercises the exact APIs the
screen uses: the scanpy QC→normalise→log1p→HVG→PCA→neighbours→**leiden
(`flavor="igraph"`)**→`score_genes` path, `anndata.io.read_elem` /
`sparse_dataset` for chunked h5ad reads, and PyDESeq2's `DeseqDataSet` /
`DeseqStats`.

---

## Layout

```
GB Atlas/
├── env/                     environment definition + build & provenance tooling
│   ├── setup_env.sh           rebuild the env (exact or re-resolved)
│   ├── requirements.txt       direct dependencies
│   ├── requirements.lock.txt  full pinned resolution
│   ├── verify_env.py          import + functional checks
│   ├── extract_session.py     rebuild code/ + docs/ from the session export
│   ├── push_github.sh         create the private repo and push the code layer
│   └── gbm-sc/                the venv itself (git-ignored)
│
├── code/                    pipeline source recovered from the session
│   ├── sccount.py             chunked compartment × gene statistics from h5ad
│   ├── spatial_score.py       Visium candidate-localisation scoring
│   ├── make_manifest.py       build / verify data/MANIFEST.csv
│   └── build_browser.py       builds the interactive payload browser HTML
│
├── docs/                    plan, rubric, memo, and the full session record
│   ├── plan_rerank_v2.json    the approved analysis plan
│   ├── scoring_rubric.md      the frozen scoring rubric
│   ├── cd44_payload_ranking.md the ranked decision memo
│   ├── atlas_inventory.csv    every dataset considered, selected or excluded
│   ├── SESSION_TRANSCRIPT.txt  321 steps: code paired with recorded output
│   └── SESSION_CODE_ONLY.txt   the same steps, code only
│
├── raw/     source h5ad + GEO downloads          (~22 G, not in git)
├── clean/   QC'd / harmonised per-dataset h5ad   (~19 G, not in git)
├── atlas/   assembled atlas + screen outputs     (~13 G, not in git)
├── data/    MANIFEST.csv — hash + accession for all 323 data files
├── logs/    fetch manifests, QC tables, build_cart.py
├── ref/     external annotation (UniProt, CellPhoneDB) — re-fetchable
└── results/ figures/ and tables/ from re-runs
```

---

## Data

The sequencing payloads are **already on disk** and are **not committed as git
blobs**. 54 G across 323 files, with single files up to 7.6 G.

That is past the point where git is useful: plain git would roughly double
on-disk usage (≈110 G against 121 G free) and be unpushable, and Git LFS on
GitHub caps objects at 2 G each — six files here exceed that. So the repo tracks
**code, configuration and provenance**, and the data is identified by content
hash and accession in `data/MANIFEST.csv`. `.gitattributes` documents how to
switch a subtree to LFS if you later want that.

```bash
./env/gbm-sc/bin/python code/make_manifest.py                # build (hashes 54 G)
./env/gbm-sc/bin/python code/make_manifest.py --check        # verify hashes
./env/gbm-sc/bin/python code/make_manifest.py --check --quick  # size-only, fast
./env/gbm-sc/bin/python code/make_manifest.py --relabel      # refresh provenance
```

Every file over 50 M resolves to a source:

| Source | Files | Size | |
|---|---|---|---|
| CELLxGENE | 10 | 22.5 G | 5 discovery atlases, keyed by collection hash |
| GEO | 204 | 18.5 G | 5 CAR-T trial series, keyed by GSE accession |
| derived | 93 | 13.0 G | `atlas/` assemblies — regenerate, do not re-fetch |

| Tier | Datasets |
|---|---|
| Discovery (naive) | Core GBmap `c888b684`; paediatric HGG `843c1459` + myeloid `4fa18826`; neuroblastoma `afae4675` + macrophage `7b95971d` (all CELLxGENE) |
| Treated (CAR-T) | GEO `GSE242790` (EGFRvIII + pembrolizumab), `GSE261235` (IL13BBz), `GSE186802` (GD2/H3K27M), `GSE255850` (IL13Rα2, product), `GSE284343` (GD2, product) |
| Spatial (Visium) | GEO `GSE237183`, `GSE341225`, `GSE268577`, `GSE280990`, `GSE306506`, `GSE332618` — *not currently on disk* |

The harmonised copies in `clean/` drop the collection hash from their filename, so
the manifest maps them back to their upstream accession by name.
`docs/atlas_inventory.csv` records all 21 candidate datasets with the reason for
each exclusion; `logs/download_urls.tsv` and `logs/fetch.sh` hold the original
fetch commands.

---

## Publishing

`env/push_github.sh` creates a **private** GitHub repo and pushes the code layer
(44 files, ~4.7 MB). It refuses to run on a dirty tree, lists exactly what will
be published, and asks before pushing.

```bash
gh auth login              # one interactive step, do this first
bash env/push_github.sh    # or: bash env/push_github.sh my-repo-name
```

The data directories never leave the machine — they are git-ignored, and only
their hashes and accessions are in `data/MANIFEST.csv`.

---

## Running the screen

Nothing has been re-run. `docs/SESSION_TRANSCRIPT.txt` is the execution record —
321 steps, each with the code and the output it produced — so any step can be
replayed and its numbers checked against what the session actually got.

Broad shape of the original run:

1. **Inventory + rubric** — freeze the dataset list and scoring rubric
   (`docs/atlas_inventory.csv`, `docs/scoring_rubric.md`).
2. **Compartment reference** — `code/sccount.py` builds compartment × gene
   detection/abundance matrices from each naive atlas by chunked h5ad reads.
3. **Treated contrast** — cluster and annotate the CAR-T trial matrices, then
   contrast treated TME against naive.
4. **Screens** — myeloid-restriction screen, intrinsic (T-cell pseudobulk, DE via
   PyDESeq2) screen, ligand–receptor gap screens (CellPhoneDB), absent-ligand
   screen.
5. **Spatial term** — `code/spatial_score.py` scores candidate localisation
   across Visium sections.
6. **Score + rank** — apply the frozen rubric, test rank stability under
   reweighting (`scorecard.csv`, `rank_stability.csv`).
7. **Report** — `code/build_browser.py` emits the interactive browser;
   `docs/cd44_payload_ranking.md` is the ranked memo.

### Caveats for a faithful re-run

- **`build_browser.py` is the four-tab version.** The session's final five-tab
  browser was produced by patching the template with inline python (transcript
  steps ~248–255 and ~293–303), not through the file editor, so those patches are
  in the transcript rather than in the file. `env/extract_session.py --check`
  reports this.
- **Spatial data is absent.** The Visium series above are not on disk, so the
  spatial term cannot be recomputed until they are fetched.
- **Reference downloads are absent.** UniProt (`uniprot_human.tsv.gz`) and
  CellPhoneDB tables need re-fetching into `ref/`.
- **Artifact bytes are not in the export.** The export carries artifact
  *metadata* only, so the 60 output artifacts (figures, screen tables, scorecard)
  are not recoverable from it — they have to be regenerated by re-running.
- **Library versions have moved on.** The session did not record its exact pins;
  this env uses current releases of the same libraries. `numpy 2.x` / `pandas
  3.x` behaviour differences are the most likely source of numeric drift.

---

## Provenance

`code/` and `docs/` are **generated**, not hand-written. `env/extract_session.py`
replays the session's file-edit history from the export
(`b22443e5_2026-09-28T08-06-48.json`, committed) to recover each file's final
state; all 24 edits replay cleanly. Reconstructed sizes match the recorded
artifact sizes byte-for-byte for `plan_rerank_v2.json` (12522),
`scoring_rubric.md` (4744) and `spatial_score.py` (4139).

Regenerate at any time:

```bash
./env/gbm-sc/bin/python env/extract_session.py --check   # dry run
./env/gbm-sc/bin/python env/extract_session.py           # write
```
