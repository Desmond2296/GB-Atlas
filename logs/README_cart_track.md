# CAR-T track (GEO) - acquisition + standardisation notes for the integration step

Produced by the CAR-T-treated GEO cohort track. Five series, all human, all CAR-T in
CNS/neural tumours. Every file satisfies the GB Atlas standardisation contract:
X = raw integer counts (CSR float32), var_names = unique upper-case HGNC symbols,
and the 11 required obs columns are present with no missing values.

## Files (clean/)
| file | cells | genes | GSM libraries | samples | transgene feature(s) |
|---|---|---|---|---|---|
| cart_GSE242790.h5ad | 64,013 | 36,602 | 16 | 16 | CAR_transcript (see CAVEAT) |
| cart_GSE261235.h5ad | 217,253 | 20,622 | 20 | 20 | IL13OP |
| cart_GSE186802.h5ad | 65,598 | 36,605 | 1 | 23 | CAR-MMLV, CAR-gag, CAR-pol, CAR-FKBP12v36 |
| cart_GSE255850.h5ad | 552,965 | 20,622 | 20 | 20 | IL13OP |
| cart_GSE284343.h5ad | 92,212 | 38,607 | 6 | 6 | GD2CAR |
Total 992,041 cells. treatment='cart' throughout.

## Things that will bite you during integration

1. GENE SPACE IS NOT UNIFORM. The two City of Hope series (GSE261235, GSE255850) were
   processed against a reduced ~20.6k-gene reference; GSE242790/GSE186802 use ~36.6k and
   GSE284343 ~38.6k. An inner join across all five collapses to roughly 20k genes.
   IL18R1, IL18RAP, IL18BP, IL18, LTBR, TNFRSF14, TNFRSF6B, TNFSF14 and CD44 were
   explicitly confirmed present in ALL five references, so the receptor panel survives
   an inner join.

2. GSE255850 IS HALF THE TRACK AND IS PRODUCT-ONLY. 552,965 of 992,041 CAR-T cells are
   IL13BBz infusion products from one deposit (7.6 GB on disk). Consider subsampling it
   before integration or it will dominate every CAR-T cluster.

3. GSE261235: FOUR LIBRARIES ARE HASHTAG POOLS AND ARE DELIBERATELY UNLABELLED.
   90,870 cells (GSM8138389/91/93/98) carry timepoint='unknown', material='unknown',
   donor_id='unknown'. Their pools mix PBMC with CAR product, and pre (Cycle 1 Day 0)
   with post (later cycles) - exactly the merge the project forbids. The hashtag
   antibodies are retained in obsm['antibody_capture'], and the full
   hashtag -> (donor, material, timepoint) map is in logs/GSE261235_hashtag_map.csv.
   Demultiplex from that map rather than guessing.

4. GSE255850 DONORS ARE UNRESOLVED. All 20 libraries are cell-hashing / genetic-demux
   pools of 2-7 UPNs (62 donors total), and only 29 of 68 donor-library rows carry a
   hashtag antibody. donor_id='unknown' for every cell. material and timepoint are
   unambiguous ('product'). Map in logs/GSE255850_hashtag_map.csv.

5. GSE284343 MATRICES WERE DEPOSITED UNFILTERED. 769k-956k raw barcodes per library. I
   applied a minimal total-UMI >= 500 cell call, keeping 92,212 of 5,192,195 barcodes
   (1.8%). Per-sample kept/total is in qc_cart.csv column barcode_filter. No filtered
   matrix is deposited, so some cell-calling threshold was unavoidable.

6. GSE186802 IS ONE AGGREGATED LIBRARY SPLIT BY AUTHOR METADATA. Per-cell sample,
   donor and timepoint come from GSE186802_CAR_T_metadata.csv.gz. Mapping used:
   Baseline -> pre/CSF; Day7/8/14/28 and ICV_Day2/3/5/12/14 -> post/CSF;
   CAR_pos/CAR_neg -> product/product. The verbatim author label (including the
   CAR_pos / CAR_neg sort gate, which is a direct CAR-status call) is kept in
   obs.timepoint_author. The authors downsampled several samples to exactly 5,000 cells.

7. ANTIBODY-DERIVED TAGS ARE IN obsm, NOT IN X. GSE255850 (417 features) and GSE261235
   (220) carry TotalSeq-C panels; these were moved to obsm['antibody_capture'] so that
   var_names stays a pure gene-symbol space. The panels include anti-CD258 (LIGHT),
   anti-DR3/TRAMP, anti-CD44, anti-PD-1, anti-CD62L, anti-CCR7 and the hashtags - i.e.
   directly relevant protein-level readouts for this project. Cells from libraries that
   lacked the panel carry all-zero rows there; check obs.gsm before using.

## CAR transgene detection (logs/transgene_positivity_cart.csv)
Coherent and usable in four of five series - product > post-infusion > pre, as expected:
  GSE186802 (GD2)     20.2% overall | 24.8% product | 14.6% post | 0.04% pre
  GSE261235 (IL13BBz) 23.1% overall | 54.4% product | 10.1% post | 0.25% pre
  GSE284343 (GD2)     20.8% (product only)
  GSE255850 (IL13BBz) 16.7% (product only)
The near-zero pre-infusion rates are a good internal control on the feature.

CAVEAT - GSE242790: CAR_transcript is in the reference of 13/16 libraries but detected in
only 10 cells (21 UMIs) in the entire series, all in one blood sample; and the three
libraries processed WITHOUT the feature include BOTH infusion products (P1inf, P4inf)
and sample 8986. CAR+ cells cannot be called directly in GSE242790. obs.car_feature_in_ref
records per cell whether the feature existed in that library's reference - do not read a
zero as CAR-negative where it is 'no'.

## obs schema
Required: dataset, source, sample_id, donor_id, tumour_family, treatment, timepoint,
material, car_construct, compartment_author, cell_type_author.
Documented extras: gsm, timepoint_author, material_author, car_feature_in_ref.
tumour_family values used: adult_GBM (GSE242790), adult_HGG (GSE255850, majority rGBM),
paediatric_HGG (GSE186802; DIPG/DMG donors in GSE261235),
paediatric_ependymoma (ependymoma donors in GSE261235),
paediatric_CNS_mixed (the four GSE261235 hashtag pools), neuroblastoma (GSE284343).
car_construct: EGFRvIII, IL13BBz (both City of Hope series - same IL13(E13Y)-41BB-zeta
construct), GD2 (GSE186802), GD2_1stgen (GSE284343, no costimulatory domain).

## Not done here (by instruction)
No normalisation, HVG selection, clustering, UMAP or integration. No hashtag
demultiplexing. No TCR/clonotype data ingested (contig CSVs were deliberately skipped);
they are available per-GSM in GEO if clonotype-based CAR tracking is wanted for GSE242790.
