"""Standardise CAR-T-treated GEO scRNA-seq series into the GB Atlas contract."""
import os, re, gzip, json, gc, glob, shutil, csv
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache")
import numpy as np, pandas as pd, scipy.sparse as sp, scipy.io as sio
import anndata as ad
from anndata.experimental import concat_on_disk

BASE = "/Users/jc-chan/Desktop/Menger/Experiment/Seq/GB Atlas"
RAW, CLEAN, LOGS = f"{BASE}/raw", f"{BASE}/clean", f"{BASE}/logs"
TMP = f"{BASE}/raw/_tmp_cart"

OBS_COLS = ['dataset', 'source', 'sample_id', 'donor_id', 'tumour_family', 'treatment',
            'timepoint', 'material', 'car_construct', 'compartment_author', 'cell_type_author']
# documented extras carried for the integration step
EXTRA_COLS = ['gsm', 'timepoint_author', 'material_author', 'car_feature_in_ref']

CAR_NAME_RE = re.compile(r'^(CAR([-_].+)?|EGFRvIII([-_].*)?|IL13(BB[Zz]|Ra2)[-_]?CAR.*|GD2[-_]?CAR.*|'
                         r'mCherry|EGFP|GFP|WPRE|iCasp9|FKBP12v36)$', re.I)


def is_transgene(fid, sym, file_uses_ensembl):
    """Transgene/custom reference entry rather than an endogenous gene."""
    if CAR_NAME_RE.match(str(sym)):
        return True
    if file_uses_ensembl and not str(fid).startswith('ENS'):
        return True
    return False


# ---------------------------------------------------------------- SOFT parsing
def parse_soft(gse):
    """gsm -> {title, source, chars{k:v}, files[]}"""
    out, cur = {}, None
    with gzip.open(f"{LOGS}/{gse}_family.soft.gz", 'rt', errors='replace') as fh:
        for line in fh:
            line = line.rstrip('\n')
            if line.startswith('^SAMPLE = '):
                cur = line.split(' = ')[1]
                out[cur] = {'title': '', 'source': '', 'chars': {}, 'files': []}
            elif cur is None:
                continue
            elif line.startswith('!Sample_title = '):
                out[cur]['title'] = line.split(' = ', 1)[1]
            elif line.startswith('!Sample_source_name_ch1 = '):
                out[cur]['source'] = line.split(' = ', 1)[1]
            elif line.startswith('!Sample_characteristics_ch1 = '):
                v = line.split(' = ', 1)[1]
                if ': ' in v:
                    k, val = v.split(': ', 1)
                    out[cur]['chars'][k.strip().lower()] = val.strip()
            elif line.startswith('!Sample_supplementary_file'):
                out[cur]['files'].append(line.split(' = ', 1)[1])
    return out


# ------------------------------------------------------------ matrix ingestion
def _find_triplet(gse, gsm):
    fs = glob.glob(f"{RAW}/{gse}/{gsm}_*")
    g = lambda pat: next((f for f in fs if f.endswith(pat)), None)
    bc = g('barcodes.tsv.gz')
    ft = g('features.tsv.gz') or g('genes.tsv.gz')
    mx = g('matrix.mtx.gz')
    return bc, ft, mx


def _gz_ok(path):
    """True if the gzip stream is complete (guards against partial downloads)."""
    try:
        with gzip.open(path, 'rb') as fh:
            while fh.read(1 << 22):
                pass
        return True
    except Exception:
        return False


def complete_gsms(gse, soft):
    """GSMs whose barcodes/features/matrix are all present AND fully downloaded."""
    good, bad = [], []
    for g in sorted(soft):
        trip = _find_triplet(gse, g)
        if not all(trip):
            if any(trip):
                bad.append((g, 'incomplete triplet'))
            continue
        if all(_gz_ok(p) for p in trip):
            good.append(g)
        else:
            bad.append((g, 'truncated gzip'))
    return good, bad


def read_features(path):
    """-> DataFrame[feature_id, symbol, ftype] in file order."""
    rows = []
    with gzip.open(path, 'rt') as fh:
        for line in fh:
            p = line.rstrip('\n').split('\t')
            fid = p[0]
            sym = p[1] if len(p) > 1 and p[1] else p[0]
            ft = p[2] if len(p) > 2 and p[2] else 'Gene Expression'
            rows.append((fid, sym, ft))
    return pd.DataFrame(rows, columns=['feature_id', 'symbol', 'ftype'])


def read_sample(gse, gsm):
    """-> (X cells x features CSR float32, barcodes, feature DataFrame)."""
    bc, ft, mx = _find_triplet(gse, gsm)
    if not (bc and ft and mx):
        raise FileNotFoundError(f"{gse}/{gsm}: incomplete triplet {bc} {ft} {mx}")
    feat = read_features(ft)
    with gzip.open(bc, 'rt') as fh:
        barcodes = [l.split('\t')[0].strip() for l in fh if l.strip()]
    M = sio.mmread(mx)                       # canonically features x cells
    M = M.tocsr() if sp.issparse(M) else sp.csr_matrix(M)
    nf, nb = len(feat), len(barcodes)
    if M.shape == (nf, nb):
        X = M.T.tocsr()
    elif M.shape == (nb, nf):
        X = M.tocsr()
    else:
        raise ValueError(f"{gsm}: mtx shape {M.shape} vs {nf} feats x {nb} barcodes")
    del M; gc.collect()
    X = X.astype(np.float32)
    X.sort_indices()
    return X, barcodes, feat


# ---------------------------------------------------------------- QC per sample
def qc_row(A, mito_mask):
    umi = np.asarray(A.X.sum(1)).ravel()
    ng = np.diff(A.X.tocsr().indptr) if sp.isspmatrix_csr(A.X) else (A.X > 0).sum(1)
    ng = np.asarray(ng).ravel()
    mito = np.asarray(A.X[:, mito_mask].sum(1)).ravel() if mito_mask.any() else np.zeros(A.n_obs)
    pct = np.where(umi > 0, 100.0 * mito / np.maximum(umi, 1), 0.0)
    return dict(n_cells=int(A.n_obs),
                median_umi=float(np.median(umi)) if A.n_obs else 0.0,
                median_genes=float(np.median(ng)) if A.n_obs else 0.0,
                median_pct_mito=float(np.median(pct)) if A.n_obs else 0.0)


# ------------------------------------------------------- per-series metadata
def meta_GSE242790(gsm, s):
    t = s['title']
    m = re.search(r'patient (\d+)', t)
    donor = f"GSE242790_pt{m.group(1)}" if m else 'unknown'
    if 'infusion product' in t.lower():
        tp, mat, tpa = 'product', 'product', 'infusion product'
    else:
        tpa = s['chars'].get('time', 'unknown')
        tp = 'pre' if 'pre' in tpa else ('post' if 'post' in tpa else 'unknown')
        mat = 'tumour_tissue' if s['chars'].get('tissue') == 'brain' else (
            'blood' if s['chars'].get('tissue') == 'blood' else 'unknown')
    return dict(donor_id=donor, tumour_family='adult_GBM', timepoint=tp, material=mat,
                car_construct='EGFRvIII', compartment_author=s['chars'].get('cell type', 'unknown'),
                cell_type_author='unknown', timepoint_author=tpa,
                material_author=s['chars'].get('tissue', 'unknown'))


def _ped_family(dx):
    d = (dx or '').lower()
    if 'dipg' in d or 'dmg' in d or 'glioma' in d:
        return 'paediatric_HGG'
    if 'ependymoma' in d:
        return 'paediatric_ependymoma'
    return 'paediatric_CNS_other'


def meta_GSE261235(gsm, s):
    t = s['title']
    tissue = s['chars'].get('tissue', 'unknown')
    dx = s['chars'].get('diagnosis', 'unknown')
    m = re.search(r'(UPN-\d+)', t)
    donor = f"GSE261235_{m.group(1)}" if m else 'unknown'
    parts = [p.strip() for p in t.split(',')]
    tpa = parts[2] if len(parts) > 2 else 'unknown'
    comp = next((p for p in parts if p.startswith('Tumor_Cells')), 'unknown')
    if tissue == 'Mixed':
        # hashtag-multiplexed pool: mixes PBMC and CAR product across donors/cycles
        return dict(donor_id='unknown', tumour_family='paediatric_CNS_mixed', timepoint='unknown',
                    material='unknown', car_construct='IL13BBz', compartment_author='unknown',
                    cell_type_author='unknown', timepoint_author='Mixed (hashtag pool)',
                    material_author='Mixed')
    if tissue == 'CAR Product':
        tp, mat = 'product', 'product'
    elif tissue == 'CSF':
        tp, mat = ('post' if re.search(r'Cycle', tpa, re.I) else 'unknown'), 'CSF'
    elif tissue == 'Tumor':
        tp = 'post' if 'post' in tpa.lower() else ('pre' if 'pre' in tpa.lower() else 'unknown')
        mat = 'tumour_tissue'
    else:
        tp, mat = 'unknown', 'unknown'
    return dict(donor_id=donor, tumour_family=_ped_family(dx), timepoint=tp, material=mat,
                car_construct='IL13BBz', compartment_author=comp, cell_type_author='unknown',
                timepoint_author=tpa, material_author=tissue)


def meta_GSE255850(gsm, s):
    return dict(donor_id='unknown', tumour_family='adult_HGG', timepoint='product',
                material='product', car_construct='IL13BBz', compartment_author='unknown',
                cell_type_author='unknown', timepoint_author='CAR Product',
                material_author=s['chars'].get('tissue', 'CAR Product'))


def meta_GSE284343(gsm, s):
    m = re.search(r'#(\d+)', s['title'])
    donor = f"GSE284343_pt{m.group(1)}" if m else 'unknown'
    return dict(donor_id=donor, tumour_family='neuroblastoma', timepoint='product',
                material='product', car_construct='GD2_1stgen',
                compartment_author=s['chars'].get('cell type', 'unknown'),
                cell_type_author=s['chars'].get('cell line', 'unknown'),
                timepoint_author=s['chars'].get('treatment', 'CAR-T products'),
                material_author=s['chars'].get('tissue', 'Peripheral blood'))


META_FN = {'GSE242790': meta_GSE242790, 'GSE261235': meta_GSE261235,
           'GSE255850': meta_GSE255850, 'GSE284343': meta_GSE284343}


def _canon_var(gse, gsms):
    """Union feature table across a series' samples, aligned on feature_id."""
    seen, order = {}, []
    for gsm in gsms:
        _, ft, _ = _find_triplet(gse, gsm)
        if not ft:
            continue
        f = read_features(ft)
        for fid, sym, ftype in f.itertuples(index=False):
            if fid not in seen:
                seen[fid] = (sym, ftype)
                order.append(fid)
    v = pd.DataFrame([(fid, seen[fid][0], seen[fid][1]) for fid in order],
                     columns=['feature_id', 'symbol', 'ftype'])
    return v


def _make_unique_upper(sym):
    out, cnt = [], {}
    for s in sym:
        s = str(s).upper()
        if s in cnt:
            cnt[s] += 1
            out.append(f"{s}-{cnt[s]}")
        else:
            cnt[s] = 0
            out.append(s)
    return out


UNFILTERED_BC_THRESHOLD = 200_000
MIN_UMI_IF_UNFILTERED = 500


def build_series(gse, dataset_key, gsms, per_cell_meta=None, notes=None):
    """Write clean/<dataset_key>.h5ad; return (manifest record, qc rows)."""
    soft = parse_soft(gse)
    os.makedirs(TMP, exist_ok=True)
    vcan = _canon_var(gse, gsms)
    gene_mask = (vcan['ftype'] == 'Gene Expression').values
    ab_mask = (vcan['ftype'] == 'Antibody Capture').values
    other_mask = ~(gene_mask | ab_mask)
    keep = gene_mask | other_mask                     # genes + CAR/custom features
    vkeep = vcan.loc[keep].reset_index(drop=True)
    vab = vcan.loc[ab_mask].reset_index(drop=True)
    uses_ens = bool((vcan['feature_id'].astype(str).str.startswith('ENS')).mean() > 0.5)
    transgenes = [s for f, s in zip(vkeep['feature_id'], vkeep['symbol'])
                  if is_transgene(f, s, uses_ens)]
    ab_names = _make_unique_upper(vab['symbol']) if len(vab) else []
    fid_pos = {f: i for i, f in enumerate(vcan['feature_id'])}
    keep_idx = np.where(keep)[0]
    ab_idx = np.where(ab_mask)[0]

    var = pd.DataFrame({
        'feature_id': vkeep['feature_id'].values,
        'ensembl_id': [f if str(f).startswith('ENSG') else '' for f in vkeep['feature_id']],
        'feature_type': vkeep['ftype'].values,
        'symbol_original': vkeep['symbol'].values,
    }, index=pd.Index(_make_unique_upper(vkeep['symbol']), name=None))
    mito_mask = np.array([str(s).startswith('MT-') for s in var.index])

    tmpfiles, qc, all_int = [], [], True
    vc_acc = {c: {} for c in ['tumour_family', 'treatment', 'timepoint', 'material']}
    for gsm in gsms:
        s = soft[gsm]
        sid = sample_id_for(gse, gsm, s)
        Xs, barcodes, feat = read_sample(gse, gsm)
        # remap this sample's feature columns onto the canonical union (no matmul)
        pos = np.array([fid_pos[f] for f in feat['feature_id']], dtype=np.int64)
        Xfull = sp.csr_matrix((Xs.data, pos[Xs.indices], Xs.indptr),
                              shape=(Xs.shape[0], len(vcan)))
        del Xs; gc.collect()
        Xfull.sort_indices()
        obs_index = pd.Index(barcodes)
        n_bc = len(obs_index)
        X = Xfull[:, keep_idx].tocsr()
        AB = Xfull[:, ab_idx].toarray() if len(ab_idx) else None
        del Xfull; gc.collect()

        # unfiltered deposits: apply a minimal UMI cell call
        filt_note = 'none'
        if n_bc > UNFILTERED_BC_THRESHOLD:
            umi = np.asarray(X.sum(1)).ravel()
            sel = umi >= MIN_UMI_IF_UNFILTERED
            filt_note = f'min_umi>={MIN_UMI_IF_UNFILTERED} ({int(sel.sum())}/{n_bc} barcodes kept)'
            X = X[sel].tocsr()
            obs_index = obs_index[sel]
            if AB is not None:
                AB = AB[sel]
            del umi, sel; gc.collect()

        if X.nnz and not np.allclose(X.data, np.rint(X.data)):
            all_int = False
        f_uses_ens = bool((feat['feature_id'].astype(str).str.startswith('ENS')).mean() > 0.5)
        car_in_ref = 'yes' if any(is_transgene(f, x, f_uses_ens)
                                  for f, x in zip(feat['feature_id'], feat['symbol'])) else 'no'
        obs = pd.DataFrame(index=pd.Index([f"{sid}|{b}" for b in obs_index], name=None))
        obs['dataset'] = dataset_key
        obs['source'] = f'geo:{gse}'
        obs['sample_id'] = sid
        obs['treatment'] = 'cart'

        if per_cell_meta is not None:
            pcm = per_cell_meta(obs_index)          # DataFrame aligned to obs_index
            sel2 = pcm.notna().all(axis=1).values if len(pcm) else np.zeros(0, bool)
            if not sel2.all():
                X = X[sel2].tocsr()
                if AB is not None:
                    AB = AB[sel2]
                obs = obs.iloc[sel2]
                pcm = pcm.iloc[sel2]
                filt_note = (filt_note + '; ' if filt_note != 'none' else '') + \
                    f'author per-cell metadata coverage ({int(sel2.sum())}/{len(sel2)} barcodes kept)'
            for c in pcm.columns:
                obs[c] = pcm[c].values
            md = {c: 'per-cell' for c in pcm.columns}
        else:
            md = META_FN[gse](gsm, s)
            for k, v in md.items():
                obs[k] = v
        obs['gsm'] = gsm
        obs['car_feature_in_ref'] = car_in_ref
        obs = obs[OBS_COLS + EXTRA_COLS]
        for c in obs.columns:
            obs[c] = obs[c].astype(str).replace({'': 'unknown', 'nan': 'unknown'})
        for c in vc_acc:
            for k, v in obs[c].value_counts().items():
                vc_acc[c][str(k)] = vc_acc[c].get(str(k), 0) + int(v)

        Asamp = ad.AnnData(X=X, obs=obs, var=var.copy())
        if AB is not None and AB.shape[1]:
            Asamp.obsm['antibody_capture'] = pd.DataFrame(
                AB, index=obs.index, columns=ab_names)
        for sub, idx in obs.groupby('sample_id', observed=True).indices.items():
            qc.append(dict(gse=gse, dataset=dataset_key, gsm=gsm, sample_id=str(sub),
                           donor_id=str(obs['donor_id'].iloc[idx[0]]),
                           timepoint=str(obs['timepoint'].iloc[idx[0]]),
                           material=str(obs['material'].iloc[idx[0]]),
                           car_feature_in_ref=car_in_ref, barcode_filter=filt_note,
                           **qc_row(Asamp[idx], mito_mask)))
        tf = f"{TMP}/{dataset_key}__{gsm}.h5ad"
        Asamp.write_h5ad(tf, compression='gzip')
        tmpfiles.append(tf)
        del Asamp, X, AB, feat; gc.collect()
        print(f"  {gse} {gsm} {sid}: {len(obs)} cells  filter={filt_note}", flush=True)
        del obs; gc.collect()

    out = f"{CLEAN}/{dataset_key}.h5ad"
    if os.path.exists(out):
        os.remove(out)
    if len(tmpfiles) == 1:
        shutil.move(tmpfiles[0], out)
    else:
        concat_on_disk(tmpfiles, out, axis=0, join='inner', merge='same', uns_merge='same')
    for tf in tmpfiles:
        if os.path.exists(tf):
            os.remove(tf)

    uns = dict(is_raw_counts=bool(all_int), transgene_features=list(transgenes),
               antibody_capture_features=list(ab_names), notes=notes or '',
               source=f'geo:{gse}', dataset=dataset_key)
    stamp_uns(out, uns)
    n_cells, n_genes = h5ad_shape(out)
    rec = dict(file=out, dataset=dataset_key, source=f'geo:{gse}', gse=gse,
               n_cells=n_cells, n_genes=n_genes, n_samples=len(gsms),
               is_raw_counts=bool(all_int), obs_value_counts=vc_acc,
               author_label_columns=['compartment_author', 'cell_type_author'],
               transgene_features=list(transgenes),
               antibody_capture_features=list(ab_names), notes=notes or '')
    return rec, qc


def stamp_uns(path, uns):
    import h5py
    from anndata.io import write_elem
    with h5py.File(path, 'a') as f:
        for k, v in uns.items():
            if 'uns' in f and k in f['uns']:
                del f['uns'][k]
        g = f.require_group('uns')
        for k, v in uns.items():
            write_elem(g, k, v)


def h5ad_shape(path):
    import h5py
    with h5py.File(path, 'r') as f:
        sh = f['X'].attrs.get('shape')
        if sh is not None:
            return int(sh[0]), int(sh[1])
        return int(f['X'].shape[0]), int(f['X'].shape[1])


def sample_id_for(gse, gsm, s):
    bc, _, _ = _find_triplet(gse, gsm)
    if bc:
        tok = os.path.basename(bc)[len(gsm) + 1:].replace('barcodes.tsv.gz', '').strip('_')
        if gse == 'GSE261235':
            tok = re.sub(r'^BCTCSF_', '', tok)
        if tok:
            return tok
    return gsm


# ------------------------------------------------- GSE186802 per-cell metadata
def gse186802_per_cell():
    """Author per-cell table -> callable(barcode_index) -> obs DataFrame."""
    mp = f"{RAW}/GSE186802/GSE186802_CAR_T_metadata.csv.gz"
    m = pd.read_csv(mp, index_col=0)
    tp_map, mat_map = {}, {}
    for t in m['timepoint'].unique():
        if t == 'Baseline':
            tp_map[t], mat_map[t] = 'pre', 'CSF'
        elif t in ('CAR_pos', 'CAR_neg'):
            tp_map[t], mat_map[t] = 'product', 'product'
        elif re.match(r'^(ICV_)?Day\d+$', str(t)):
            tp_map[t], mat_map[t] = 'post', 'CSF'
        else:
            tp_map[t], mat_map[t] = 'unknown', 'unknown'
    tbl = pd.DataFrame({
        'sample_id': m['sample'].astype(str),
        'donor_id': 'GSE186802_' + m['patient_id'].astype(str),
        'tumour_family': 'paediatric_HGG',
        'timepoint': m['timepoint'].map(tp_map).astype(str),
        'material': m['timepoint'].map(mat_map).astype(str),
        'car_construct': 'GD2',
        'compartment_author': 'unknown',
        'cell_type_author': 'unknown',
        'timepoint_author': m['timepoint'].astype(str),
        'material_author': 'CSF (series-level) / sorted CAR product',
    }, index=m.index)

    def fn(barcode_index):
        return tbl.reindex(pd.Index([str(b) for b in barcode_index]))
    fn.table = tbl
    fn.tp_map = tp_map
    return fn


# ------------------------------------------------------------------------ main
SERIES = [
    ('GSE242790', 'cart_GSE242790',
     'Adult de novo GBM, CART-EGFRvIII + pembrolizumab (Bagley et al.). Pre/post-treatment '
     'brain biopsies, post-treatment blood, plus 2 infusion-product libraries. CAR_transcript '
     'is a custom reference feature in most but NOT all libraries - see obs.car_feature_in_ref.'),
    ('GSE261235', 'cart_GSE261235',
     'Paediatric/young-adult CNS tumours (ependymoma, DIPG, DMG), IL13BBz CAR-T delivered ICV '
     '(NCT04510051). CSF on-treatment cycles, pre/post tumour, CAR product. Four GEX+FB '
     'libraries are hashtag-multiplexed pools mixing PBMC and CAR product across donors and '
     'cycles; these are left timepoint=unknown / material=unknown / donor_id=unknown and the '
     'hashtag map is written to logs/GSE261235_hashtag_map.csv for deterministic demultiplexing.'),
    ('GSE255850', 'cart_GSE255850',
     'IL13BBz (IL13Ra2-targeting) CAR-T products only, recurrent high-grade glioma majority '
     'rGBM (NCT02208362). All libraries are CAR product; donors are cell-hashing pools so '
     'donor_id is unknown per cell - UPN/hashtag map in logs/GSE255850_hashtag_map.csv.'),
    ('GSE284343', 'cart_GSE284343',
     'GD2 first-generation CAR (no costimulatory domain) products, neuroblastoma, 18-year '
     'survivor cohort. Two product types per donor: CD3-activated T cells (ATC) and '
     'EBV-specific T cells (VST); both product-only, no post-infusion material.'),
]


def main(only=None):
    os.makedirs(CLEAN, exist_ok=True); os.makedirs(LOGS, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    manifest, qc_all = [], []
    mpath = f"{LOGS}/manifest_cart.json"
    if os.path.exists(mpath):
        manifest = json.load(open(mpath))
    qpath = f"{LOGS}/qc_cart.csv"
    if os.path.exists(qpath):
        qc_all = pd.read_csv(qpath).to_dict('records')

    todo = [s for s in SERIES if only is None or s[0] in only]
    for gse, key, notes in todo:
        soft = parse_soft(gse)
        gsms, bad = complete_gsms(gse, soft)
        if bad:
            raise RuntimeError(f"{gse}: {len(bad)} sample(s) not ready: {bad}")
        if not gsms:
            print(f"SKIP {gse}: no complete triplets on disk", flush=True)
            continue
        print(f"== {gse} -> {key}: {len(gsms)} samples", flush=True)
        rec, qc = build_series(gse, key, gsms, notes=notes)
        manifest = [r for r in manifest if r.get('dataset') != key] + [rec]
        qc_all = [r for r in qc_all if r.get('dataset') != key] + qc
        json.dump(manifest, open(mpath, 'w'), indent=1)
        pd.DataFrame(qc_all).to_csv(qpath, index=False)
        print(f"   -> {rec['n_cells']} cells x {rec['n_genes']} genes; raw={rec['is_raw_counts']}",
              flush=True)

    if only is None or 'GSE186802' in (only or []):
        gse, key = 'GSE186802', 'cart_GSE186802'
        soft = parse_soft(gse)
        gsms, bad = complete_gsms(gse, soft)
        if bad:
            raise RuntimeError(f"{gse}: {len(bad)} sample(s) not ready: {bad}")
        if gsms:
            pcm = gse186802_per_cell()
            notes = ('GD2 CAR-T in H3K27M diffuse midline glioma (NCT04196413, Majzner et al.). '
                     'Single aggregated GEO library; per-cell sample/donor/timepoint taken from '
                     'the author metadata table GSE186802_CAR_T_metadata.csv.gz. timepoint '
                     'Baseline->pre (CSF), Day*/ICV_Day*->post (CSF), CAR_pos/CAR_neg->product '
                     '(sorted infusion product; verbatim label kept in obs.timepoint_author). '
                     'Reference carries CAR-MMLV / CAR-gag / CAR-pol / CAR-FKBP12v36 vector '
                     'features. Author downsampled several samples to 5000 cells.')
            print(f"== {gse} -> {key}: {len(gsms)} library, per-cell metadata", flush=True)
            rec, qc = build_series(gse, key, gsms, per_cell_meta=pcm, notes=notes)
            manifest = [r for r in manifest if r.get('dataset') != key] + [rec]
            qc_all = [r for r in qc_all if r.get('dataset') != key] + qc
            json.dump(manifest, open(mpath, 'w'), indent=1)
            pd.DataFrame(qc_all).to_csv(qpath, index=False)
            print(f"   -> {rec['n_cells']} cells x {rec['n_genes']} genes", flush=True)
        else:
            print("SKIP GSE186802: no complete triplet on disk", flush=True)
    return manifest, qc_all
