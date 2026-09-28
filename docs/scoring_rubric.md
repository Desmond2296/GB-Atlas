# Scoring rubric — frozen before any candidate gene was examined

Written at step 1 of the rebuilt analysis. Nothing from the earlier pass in this project is
carried forward: the two picks made there (secreted MERTK ectodomain, U6–shAHR) enter this
screen with no standing and must win on the same evidence as every other gene.

## What is being ranked

A payload to be knocked into the **CD44 locus of the CAR-T cell**. Two admissible classes:

- **Class A — myeloid-directed.** A secreted or membrane-displayed payload. Constraint set by
  the requester: it must act on the **TAM / monocyte / macrophage** compartment. Any protein
  format is admissible (ligand trap, dominant-negative receptor, secreted enzyme, blocking or
  agonist binder, bispecific myeloid engager) — the screen is not restricted to
  ligand–receptor pairs and not restricted to known secreted proteins.
- **Class B — CAR-T-intrinsic.** No functional restriction. Transcription factors, signalling
  components, metabolic enzymes and transporters, epigenetic regulators, RNA-binding proteins
  are all admissible, in either direction (over-expression of something lost, knockdown or
  dominant-negative of something gained, or a sensor–actuator circuit).

## Hard gates

| Gate | Class A | Class B |
|---|---|---|
| **G1 compartment restriction** | target detected in the myeloid/TAM compartment and *not* broadly in malignant, T-cell or vascular compartments. Operationalised as restriction index RI = pct(myeloid) − max(pct(malignant), pct(T_NK), pct(vascular)); RI > 20 points required | expressed in human tumour-infiltrating T cells (pct > 10 in at least one trial) — no compartment restriction required |
| **G2 pan-brain breadth** | detected in ≥ 2 of 3 discovery tumour families at pct(myeloid) ≥ 25; otherwise labelled tumour-restricted and capped below any pan-brain candidate | same threshold applied to the T-cell compartment across trials |
| **G3 CAR-T direction** | the axis must not move *against* the intended intervention after CAR-T treatment. A target that disappears post-CAR-T is disqualified; a target that intensifies scores a bonus | direction in tumour-infiltrating vs blood/product T cells must license the proposed intervention (DOWN → over-express, UP → knock down) |
| **G4 quantitative human evidence** | every number quoted must come from a compartment-resolved human count matrix computed in this analysis; no literature-asserted expression enters the score | same |
| **G5 actionability** | the payload modality must be one a T cell can physically deliver. A nuclear or cytosolic myeloid regulator is reported as a finding and explicitly marked non-actionable rather than silently dropped | payload must be expressible from one cassette |

## Soft weights (0–3 each unless stated)

1. **Myeloid restriction** (Class A) / **T-cell effect size** (Class B) — 0–3
2. **Pan-brain breadth** — number of tumour families passing, 0–3
3. **CAR-T induction** — strength and reproducibility of the treated-vs-naive shift, 0–3
4. **Spatial co-location** — enrichment in TAM-high spots across families, 0–2
5. **Donor consistency** — fraction of donors above threshold, 0–2
6. **Mechanistic coupling to the CD44 knockout** — does the payload act on the same axis the
   knockout removes, 0–2
7. **Buildability** — single cassette, correct routing, no toxicity to the graft, 0–2

Maximum 17. Ranks are reported with per-gate contributions itemised so any rank can be audited.

## Weight sensitivity

The final ranking is recomputed under four weightings — uniform, myeloid-restriction-weighted,
pan-brain-breadth-weighted, CAR-T-induction-weighted. A candidate that tops only one weighting
is reported as conditional, not as rank 1.

## Exclusions fixed in advance

- Mouse and PDX/organoid material is excluded from discovery and from validation (human-only,
  by request).
- Genes excluded by the requester: SOCS1, ZNF217.
- Cassette design and donor construction are out of scope for this pass.

## Known limitations accepted at the outset

- Neuroblastoma is extracranial; it is included as a requested tumour family but its myeloid
  compartment is not brain-resident microglia.
- Discovery atlases are single-nucleus for two of three families, which depresses detection of
  low-abundance transcripts relative to whole-cell data; comparisons are therefore made
  *within* family and the detection rates are reported with their sequencing depth.
- Most CAR-T deposits are CAR-T product or CSF rather than tumour infiltrate. Only GSE242790
  and GSE261235 carry treated tumour tissue; the treated-vs-naive TME contrast rests mainly on
  GSE242790, and this is stated wherever it is used.
