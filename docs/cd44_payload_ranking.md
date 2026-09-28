# Two payloads for the CD44 locus of a pan-brain CAR-T cell

Rebuilt end-to-end from human data. Nothing was inherited from the earlier pass in this
project: the atlases were re-downloaded, every compartment label was re-derived, every
percentage recomputed from raw counts, and the two payloads nominated previously entered
this screen with no standing. The rubric was written and frozen before any candidate gene
was looked at ([scoring_rubric.md]).

---

## The two picks

| | Payload | Class | Score | Rank across five weightings |
|---|---|---|---|---|
| **1** | **Secreted MERTK ectodomain** (native human MERTK ECD, no transmembrane or kinase domain) | secreted, acting on TAM | 13.3 / 17 | 1st in 3 of 5, never below 4th |
| **2** | **U6–shRNA knockdown of TSC22D3 (GILZ)** | CAR-T-intrinsic | 12.5 / 17 | 1st in 4 of 5, never below 3rd |

They are given one per class because that is how the constraint was set: a secreted or
membrane payload must act on TAM, while an intrinsic payload has no functional limit. The
two classes are scored on the same evidence but their totals are not directly comparable —
the spatial term cannot apply to a payload that never leaves the T cell.

Closest alternatives, either of which could displace a pick: **soluble CSF1R ectodomain**
(12.4, Class A) and **shTNFAIP3 / A20** (12.3, Class B).

---

## What the data are

| Tier | Material | Scale |
|---|---|---|
| Treatment-naive | Adult GBM (Core GBmap), paediatric HGG/DMG, high-risk neuroblastoma | 1,112,436 cells and nuclei, 48 donors, 3 tumour families |
| CAR-T-treated | GSE242790 (EGFRvIII + pembrolizumab, adult GBM; tumour pre/post, blood, product) and GSE261235 (IL13BBζ locoregional, paediatric ependymoma and DMG; tumour pre/post, CSF, product) | 260,143 cells, 12 patients, 2 CAR targets |
| Spatial | Visium across adult GBM, paediatric DMG, DIPG brainstem, medulloblastoma, neuroblastoma | 38 sections, 98,069 spots, 5 families |

Two genome-wide screens were run on this: a myeloid-directed screen over 17,532 genes
scored for restriction to the TAM compartment and breadth across tumour families, and an
intrinsic screen in tumour-infiltrating T cells (PyDESeq2 on sample-level pseudobulk,
12,724 genes tested in both trials).

---

## Pick 1 — secreted MERTK ectodomain

**What it is.** The native human MERTK extracellular region expressed as a soluble protein
from the CD44 locus, secreted by the CAR-T cell. It binds GAS6 and PROS1 and blocks
engagement of MERTK on tumour-associated macrophages. No synthetic binder, no humanisation,
no novel sequence — a truncation of a human protein.

**Why it wins.**

- **Myeloid-restricted in all three families.** MERTK is detected in 31.2% of adult GBM TAM,
  70.4% of paediatric HGG/DMG TAM and 65.6% of neuroblastoma TAM, against 3.5% / 15.7% / 5.5%
  of malignant cells and 0.6% / 13.9% / 5.2% of T cells. The restriction index (myeloid minus
  the highest of malignant, T-cell and vascular) is 27.1 / 46.4 / 44.7 — positive in every
  family. Only 60 of 17,532 genes clear that bar in all three, and only 34 of those are
  reachable by anything a T cell can secrete or display.
- **It is one of the few axes that intensifies after CAR-T in both trials.** MERTK rises from
  23.1% to 32.2% of tumour myeloid cells after EGFRvIII CAR-T, and the direction is positive
  in the IL13BBζ trial as well. This matters because most of the canonical suppressive axis
  moves in opposite directions in the two trials (below).
- **It sits where it has to.** Across 38 Visium sections MERTK is enriched in TAM-high over
  TAM-low spots in all five tumour families, including medulloblastoma, which contributed no
  single-cell data to the screen.
- **Consistent across donors.** 90% of 48 donors have MERTK in ≥25% of their TAM.
- **Ligand is present and is not restricted to a compartment your model lacks.** GAS6 is
  detected in 40.5% / 24.8% / 31.5% of TAM and 12.4% / 5.7% / 11.2% of malignant cells;
  PROS1 in 8.7% / 17.0% / 16.7% of TAM and 10.4% / 21.1% / 16.7% of malignant cells. Both
  ligands are supplied by the two human cell types you co-inject, so the trap has something
  to bind in an NSG mouse.

**What would make it wrong.** MERTK's spatial enrichment is the weakest of the surviving
Class A set in two families (log₂ 0.13 in DIPG brainstem and 0.14 in paediatric DMG, versus
0.61–1.60 elsewhere) — it is present in TAM but not sharply concentrated in TAM-dense
regions. And a soluble trap is a stoichiometry problem: if local GAS6 exceeds what one
edited T cell can secrete, the trap does nothing. That is the first thing the co-culture
should measure.

## Pick 2 — shRNA knockdown of TSC22D3 (GILZ)

**What it is.** A U6–shRNA cassette against TSC22D3, the glucocorticoid-induced leucine
zipper. GILZ is the effector through which glucocorticoids and IL-10 suppress NF-κB and AP-1
in T cells.

**Why it wins.**

- **It is induced in CNS T cells in both trials**: log₂ 2.20 (padj 3×10⁻⁴) in the adult GBM
  trial and log₂ 1.50 (padj 0.040) in the paediatric trial, from independent CAR products
  against different antigens.
- **Near-universal penetrance in the compartment you want to change.** TSC22D3 is detected in
  89.9% of tumour-infiltrating T cells after EGFRvIII CAR-T (43.1% in the matched infusion
  product) and 70.7% after IL13BBζ CAR-T (31.3% in product). Every one of 22 tumour or CSF
  samples has it above 10%.
- **Clinically pointed.** Brain-tumour patients receive dexamethasone, which is the direct
  inducer of GILZ. A CAR-T that cannot be muted through GILZ is a CAR-T that survives
  peri-infusion steroids — a problem specific to this disease setting.
- **Buildable and safe to build.** One Pol III cassette; knockdown is titratable by hairpin
  choice; TSC22D3 loss has no oncogenic precedent in T cells.

**What would make it wrong.** GILZ is not myeloid- or tumour-restricted (it is high in normal
T cells too), so the knockdown lowers a general brake rather than a tumour-specific one; the
cost is autonomy from physiological restraint, which is also the mechanism of toxicity. The
effect size is the smallest of the top Class B set (its restriction/effect term, 1.54, is
below A20's 2.29) — it wins on penetrance and consistency, not on magnitude.

**The alternative.** shTNFAIP3 (A20) has the larger effect (log₂ 3.71 and 1.80; detected in
88.4% and 90.5% of tumour T cells) and ranks within one place of GILZ under every weighting.
It is demoted only on graft safety: A20 is a haploinsufficient tumour suppressor whose
biallelic loss drives lymphoma, which is a different class of risk in an infused product.
If you want the bigger effect and are willing to cap knockdown depth and run insertional/
clonality monitoring, swap pick 2 for A20.

---

## The finding that changes the design

**The canonical suppressive TAM axis does not behave consistently after CAR-T.** Comparing
post- to pre-treatment tumour myeloid cells: in the adult GBM trial SPP1, CD163, CSF1R,
TREM2, GAS6 and MERTK all rise; in the paediatric trial CSF1R (54.3 → 35.4%), TREM2
(37.3 → 23.9%), LGALS3 (87.4 → 57.9%), MRC1 (33.6 → 18.2%) and SIRPA (52.7 → 42.1%) all
fall. The only program that moves the same way in both is a type-I interferon response —
CXCL10, IFIT1/2/3, ISG15, RSAD2, OASL, MX1 — in TAM and in T cells alike.

Two consequences. First, any payload justified by "CAR-T makes the TAM more suppressive"
rests on one trial. Second, a payload that depends on the interferon state being absent will
be fighting the treatment itself.

---

## Retired candidates

| Candidate | Why it lost |
|---|---|
| Soluble CSF1R ectodomain (CSF1/IL34 trap) | Receptor is excellent (restriction index 39.5–70.5) but the ligands are nearly absent: CSF1 in 4.5–7.2% and IL34 in 0–2.3% of any compartment. A trap with nothing to trap. |
| anti-TREM2 | Adult-GBM-restricted: 81.9% of GBM TAM but 10.2% in paediatric HGG and 3.9% in neuroblastoma. Not a pan-brain target. |
| anti-SIRPα / CD47 axis | CD47 fails the restriction gate everywhere (index −9.0 / −11.5 / −0.1); SIRPA passes in only 2 of 3 families. |
| GM-CSF (CSF2) agonist onto CSF2RA | Best restriction score of any Class A target (index 46.0) but ranks 1st under only one weighting and 3rd–8th under the others; GM-CSF also drives CRS and can expand suppressive myeloid. Reported as conditional. |
| Dominant-negative TGFBR2 | TGF-β target genes (SMAD7, SKIL, SERPINE1) rise in the adult GBM trial only and are flat or negative in the paediatric one. The axis is not reproducibly active. |
| Adenosine axis (ADORA2A knockdown, CD73 blockade) | ADORA2A unchanged in both trials; NT5E detected in 1–4% of TAM and falls in CNS T cells. |
| shZC3H12A (Regnase-1) | Reproducible (log₂ 2.80 and 1.16) but detected in only 16–19% of tumour-infiltrating T cells, half the samples below threshold. Despite its literature profile it ranks 15th–17th of 25 here on human penetrance. |
| U6–shAHR (the earlier pass's rank 2) | Does not reproduce. AHR induction is significant in the adult GBM trial (padj 1×10⁻⁴) and not in the paediatric trial (padj 0.43); AHRR, the readout of AHR activity, moves the opposite way (log₂ −3.65). IDO1 is detected in ≤1.3% of any compartment. |
| shCTLA4, shLAG3 | Reproducible but already addressable pharmacologically; both rank mid-pack. |
| 26 myeloid genes that pass every expression gate | SPI1, SYK, LYN, HCK, TFEC, REL, RBM47, MKNK1 and 18 others are myeloid-restricted and pan-brain but cytosolic or nuclear. They are real biology and no payload a T cell can deliver will reach them. Listed in `myeloid_screen_genomewide.csv` under the modality column. |

**Pan-brain vs restricted.** Both picks are pan-brain. MERTK clears the restriction and
breadth gates in all three single-cell families and is TAM-enriched in all five spatial
families. TSC22D3 is induced in both CAR-T trials, which span adult GBM, ependymoma and DMG.
Neither claim extends to medulloblastoma at single-cell resolution — no human medulloblastoma
single-cell atlas was available in CELLxGENE, so that family rests on spatial data alone.

---

## Falsification plan for your tri-injection model

**Before any mouse — the three-way co-culture.** CD44-edited CAR-T + yolk-sac iPSC-macrophage
+ human tumour line, at a macrophage:T ratio matching what you will inject.

1. *Does the trap bind anything?* Measure GAS6 and PROS1 in the co-culture supernatant by
   ELISA at 24 and 72 h, with and without the sMERTK arm. If free GAS6 is not reduced, the
   payload is under-dosed and nothing downstream is interpretable. This is the cheapest way
   to kill pick 1.
2. *Does the macrophage change?* Flow for MERTK, CD163, CSF1R and HLA-DR on the iMacs at 72 h;
   phospho-AKT/ERK downstream of MERTK if you can. Expect reduced MERTK pathway output, not
   necessarily reduced MERTK surface protein.
3. *Does the T cell benefit?* IFN-γ and IL-2 in supernatant, CAR-T expansion and tumour-cell
   killing at E:T 1:1 and 1:5, in the presence versus absence of iMacs. The payload must
   improve killing *only* when macrophages are present — if it helps without them, the
   mechanism attributed to it is wrong.
4. *For pick 2, add dexamethasone.* Run the GILZ-knockdown arm ± 1 µM dexamethasone. The
   prediction is specific: the knockdown should preserve IFN-γ and proliferation under
   steroid, and do comparatively little without it. If the knockdown helps equally in both,
   you are not seeing the GILZ mechanism.
5. *Stoichiometry check.* Quantify secreted MERTK-ECD (anti-MERTK ELISA on supernatant) and
   compare molar output per T cell against measured GAS6. A trap that is 100-fold
   under-stoichiometric in a dish will be worse in a tumour.

**NSG arms.** Tumour line + iMacs + CAR-T, four arms: unedited CAR-T, CD44-KO CAR-T,
CD44-KO + sMERTK, CD44-KO + shGILZ. Read out at a fixed early timepoint (day 10–14, before
survival separates) with tumour burden, CAR-T number and phenotype in tumour, and iMac
phenotype — the phenotype endpoints are what distinguish mechanism from generic potency.
A fifth arm without iMacs is the control that decides whether any benefit is macrophage-dependent.

**Results that would refute the picks.** For sMERTK: no reduction in free GAS6; or benefit
that is equal with and without iMacs. For shGILZ: no steroid-sparing effect; or loss of
persistence from unrestrained activation.

---

## Addendum — the IL-18 receptor axis (raised after the first pass, and it holds)

Both screens were built on *differential* expression, which is why neither surfaced this.
Class A asked which receptors sit on TAM; Class B asked which genes change reproducibly in
tumour-infiltrating T cells. A payload that installs a receptor the graft never had, for a
ligand that is already abundant and unchanging, is invisible to both frames. Tested
directly, the axis is supported on every measurable side.

**Ligand supply is the most TAM-exclusive in the whole screen.** IL18 is detected in 56.6% /
41.9% / 54.6% of TAM in adult GBM, paediatric HGG/DMG and neuroblastoma, against 2.1% /
3.0% / 4.0% of malignant cells, 1.9% / 7.3% / 4.9% of T cells and 1.3% / 3.5% / 7.0% of
vascular cells — restriction index 34.6, passing all three families, and enriched in
TAM-high spots in all five spatial families. Among the 94 annotated cytokines and
chemokines, it is the only one that clears every gate.

**The ligand survives treatment and the decoy retreats.** In tumour myeloid cells IL18 goes
33.8 → 32.9% after EGFRvIII CAR-T and 45.2 → 37.1% after IL13BBζ CAR-T, while IL18BP — the
soluble decoy that would otherwise sequester it — falls in both trials, 13.4 → 6.3% and
11.0 → 4.7%. The concern that CAR-T-driven interferon would induce IL18BP and neutralise the
axis is not what the data show. NLRP3 rises in tumour myeloid in both trials (32.9 → 45.0%
and 48.3 → 52.3%), so the machinery that matures pro-IL-18 is present and increasing.

**The graft is the missing half.** In the infusion products you would actually edit, IL18R1
is detected in 10.5% (adult GBM trial) and 13.4% (paediatric trial) of T cells, and IL18RAP —
the signalling chain — in 1.6% and 9.0%. Downstream wiring is intact in the same cells:
MYD88 40.0%, IRAK4 41.1%, TRAF6 16.0%. The pathway is disconnected at the receptor, not
below it.

**Where it ranks.** Scored on the same rubric: restriction 2.30, breadth 3.0, CAR-T
persistence 0.95, spatial 1.19, donor consistency 1.83, plus the two judgement terms —
total 11.3, third in Class B behind shTSC22D3 (12.5) and shTNFAIP3 (12.3), ahead of every
other intrinsic candidate. It ranks 3rd–7th across the five weightings. It does not displace
either pick on score, but it is the only candidate on the list that *adds* a signal rather
than removing a brake, so it is the natural third arm rather than a substitute.

**What would make it wrong.**

- Transcript is not mature cytokine. Pro-IL-18 requires inflammasome cleavage and release,
  and the inflammasome components are convincingly detected only in the adult GBM atlas
  (NLRP3 24.4%, CASP1 43.3%, PYCARD 71.0%); in the two single-nucleus atlases they sit at
  3–19%, which is as likely to be depth as biology. Nothing here shows released IL-18 protein.
- In your model the ligand must come from the iPSC-macrophages. Malignant cells contribute
  2–4%, so if your yolk-sac iMacs are not inflammasome-competent under co-culture conditions
  there is no ligand at all. Measure mature IL-18 in the three-way supernatant by ELISA
  before committing — that single assay decides this payload.
- It is the largest cassette on the shortlist: two native CDS (~1.0 and ~1.6 kb) P2A-linked.
  Test whether IL18RAP alone suffices, since IL18R1 is already present on 10–13% of product
  T cells and IL18RAP is the chain that is nearly absent.
- IL-18 signalling drives IFN-γ and a Th1 program; sustained high tone can accelerate
  differentiation and exhaustion, and adds CRS risk in a patient. The compensating property
  is that an overexpressed receptor is silent without ligand, so there is no tonic signal
  in the product — which also means it will do nothing in a TAM-poor model.

## Class C — a systematic search for "ligand rich, receptor missing"

The IL-18 case suggested a general screen, so it was run. Every CellPhoneDB ligand–receptor
pair was resolved to gene symbols (complexes to their subunits, limiting subunit taken),
1,526 protein-ligand pairs were tested, and two things were measured for each: how much of
the ligand the tumour supplies, and how much of the cognate receptor the CAR-T product
carries.

**Gates.** Ligand detected in ≥25% of the TAM *or* malignant compartment in at least 2 of 3
tumour families — the two sources that exist in an NSG co-injection — and the limiting
receptor chain present on under 20% of infusion-product T cells. **102 pairs pass.** A
knowledge-based valence call was then made for each (24 stimulatory, 35 inhibitory, 12
neutral, 31 unclassified); the valence for the four shortlisted candidates was reviewed by
hand, the rest were not.

| Install | To sense | Ligand supply (GBM / pHGG / NB) | Receptor on product | Score | Rank range |
|---|---|---|---|---|---|
| **TNFRSF13C (BAFF-R)** | BAFF (TNFSF13B) from TAM | 59.2 / 28.6 / 36.3% | 1.0% | **12.62** | 1–2 |
| **CCR5** | CCL4 | 69.8 / 25.4 / 9.1% | 3.6% | **12.49** | 1–3 |
| **IL18R1 + IL18RAP** | IL-18 from TAM | 56.6 / 41.9 / 54.6% | 9.0% | **12.01** | 1–3 |
| CD94/NKG2C (KLRD1+KLRC2) | HLA-E | 91.1 / 38.5 / 40.4% | 3.2% | 8.94 | 4 |

**BAFF-R is the new find.** BAFF is TAM-restricted and pan-brain, it *rises* in tumour
myeloid cells after CAR-T in both trials (log₂ +0.84 and +0.27), and BAFF-R sits on 1.0% of
product T cells. BAFF-R signals through non-canonical NF-κB, a survival input distinct from
the CD28/4-1BB axis the CAR already provides, and the receptor is 184 aa — the smallest
payload anywhere on these shortlists, which matters for a size-constrained donor. It has
never been used this way, which is both the appeal and the risk: unlike IL-18R there is no
precedent for BAFF-R function in a T cell, so the co-culture must show signalling before
anything else is believed.

**CCR5 is a trafficking payload, not an effector one.** CCL4 has the strongest CAR-T
induction of any ligand in the screen (log₂ +1.30 and +1.98, i.e. the CAR-T recruit through
the very axis they would then read), but supply fails in neuroblastoma (9.1%) so the claim
is CNS-restricted, and the benefit is homing rather than function.

**CD94/NKG2C is scored and rejected.** HLA-E supply is the highest in the class, but the
receptor needs DAP12 (TYROBP), present on 0.4% of the adult-trial product, and HLA-E is
expressed on essentially all healthy cells — an activating receptor for it has no tumour
selectivity.

**The mirror-image result is worth stating.** The classic beneficial axes fail the *supply*
side, not the receptor side: IL-12 (2.2 / 0.6 / 1.1%), CXCL9 (0.9 / 0.5 / 1.2%), 4-1BBL
(8.2 / 1.7 / 0.7%), OX40L (0.9 / 1.1 / 1.2%), CD70 (1.4 / 6.0 / 0.7%) and ICOSL (11.1 / 1.8 /
1.4%) are all nearly absent from these tumours, and their receptors are *already* high on
the product (IL12RB1 49.7%, CXCR3 52.0%, CD27 68.0%, ICOS 62.0%). Installing more receptor
for a ligand that is not there would do nothing. "Supply-rich, receptor-missing" is rare
precisely because evolution put the receptors where the ligands are.

## Correction — target versus payload, and cis versus trans

Two classification errors were found on review and are fixed here.

**1. Class A listed targets as if they were payloads.** The myeloid screen ranks genes
*expressed on the macrophage*. TLR2 scored 10.65 and was presented as a candidate — but TLR2
is a receptor on TAM; knocking TLR2 into a T cell does nothing to a macrophage. The same
applies to MSR1, CD163, ITGAX, FCGR2A, CLEC7A and every other surface target on that list.
Each Class A row now carries three explicit fields: the **payload** you would actually knock
in, **where it acts**, and the **protein format**. Of the 60 genes passing the pan-brain
gates: 1 resolves to a native receptor ectodomain used as a ligand trap, 9 to a native ligand
used as an agonist, 19 require a synthetic binder and are therefore not native proteins, and
31 are not reachable by any payload.

**2. Class B contained 355 trans-acting rows.** A cis payload acts inside or on the CAR-T.
CD40LG was filed there with "over-expression" as the intervention — but CD40L is a T-cell
ligand that acts on CD40 on myeloid cells, so over-expressing it is a myeloid-directed
payload, not an intrinsic one. Every secreted or ligand gene whose nominated intervention was
over-expression is now flagged `TRANS`; knockdowns of secreted genes are labelled as a cis
intervention with a trans consequence. On the data, CD40LG is a weak payload anyway: CD40 is
detected in 17.3% / 5.0% / 6.9% of TAM across the three families, failing the pan-brain gate.

**A new class follows from the fix.** If the payload is a native ligand the CAR-T expresses,
the screen should be run on the *receptor*'s presence on TAM, not the ligand's. 167 native
human ligands pair with a receptor detected in ≥2 families. Only **30 are usable**, because
usability requires that *agonising* that receptor is what you want:

| Native ligand payload | TAM receptor | Receptor detection (GBM / pHGG / NB) | Note |
|---|---|---|---|
| **CSF2 (GM-CSF)** | CSF2RA | 51.5 / 54.0 / 56.5% | best-supported native myeloid-directed payload; GM-CSF toxicity is the limit |
| **IFNG** | IFNGR1 / IFNGR2 | 69.0 / 38.8 / 47.4 and 58.8 / 56.4 / 51.5% | CAR-T already secrete IFN-γ on activation, so the increment is small |
| C3, F10 | ITGAM | 25.1 / 24.2 / 25.8% | complement/integrin agonism, mechanism least clear |
| IFNA family | IFNAR1 | 32.8 / 26.6 / 29.6% | redundant with the interferon program CAR-T already induce |

**87 of the 167 are the opposite** — supplying the native ligand would make the macrophage
worse (CSF1 and IL34 onto CSF1R, GAS6 and LGALS3 onto MERTK, LGALS9 onto HAVCR2, C5 onto
C5AR1). For those the correct payload is a trap or a blocking binder, which is exactly what
the rank-1 pick does.

**The two headline picks survive the audit unchanged.** The secreted MERTK ectodomain is a
native receptor ectodomain whose target is the *ligand* GAS6/PROS1; it never contacts the
macrophage, and the receptor whose signalling it denies — MERTK — is the one the screen showed
to be TAM-restricted in all three families. That framing was already correct, and it is the
only native-protein trap on the pan-brain list. One caveat the correction exposes: GAS6's own
restriction index is 26.2 / 8.8 / −6.2, so in neuroblastoma GAS6 is supplied by malignant
cells as much as by TAM, and the trap there is not TAM-specific. shTSC22D3 and shTNFAIP3 are
knockdowns of a cytosolic and a cytosolic-nuclear regulator inside the T cell — cis by
construction, unaffected.

## Correction — target versus payload, and cis versus trans

Two classification errors were found on review and are fixed here.

**1. Class A listed targets as if they were payloads.** The myeloid screen ranks genes
*expressed on the macrophage*. TLR2 scored 10.65 and was presented as a candidate — but TLR2
is a receptor on TAM; knocking TLR2 into a T cell does nothing to a macrophage. The same
applies to MSR1, CD163, ITGAX, FCGR2A, CLEC7A and every other surface target on that list.
Each Class A row now carries three explicit fields: the **payload** you would actually knock
in, **where it acts**, and the **protein format**. Of the 60 genes passing the pan-brain
gates: 1 resolves to a native receptor ectodomain used as a ligand trap, 9 to a native ligand
used as an agonist, 19 require a synthetic binder and are therefore not native proteins, and
31 are not reachable by any payload.

**2. Class B contained 355 trans-acting rows.** A cis payload acts inside or on the CAR-T.
CD40LG was filed there with "over-expression" as the intervention — but CD40L is a T-cell
ligand that acts on CD40 on myeloid cells, so over-expressing it is a myeloid-directed
payload, not an intrinsic one. Every secreted or ligand gene whose nominated intervention was
over-expression is now flagged `TRANS`; knockdowns of secreted genes are labelled as a cis
intervention with a trans consequence. On the data, CD40LG is a weak payload anyway: CD40 is
detected in 17.3% / 5.0% / 6.9% of TAM across the three families, failing the pan-brain gate.

**A new class follows from the fix.** If the payload is a native ligand the CAR-T expresses,
the screen should be run on the *receptor*'s presence on TAM, not the ligand's. 167 native
human ligands pair with a receptor detected in at least 2 families. Only **30 are usable**,
because usability requires that *agonising* that receptor is what you want:

| Native ligand payload | TAM receptor | Receptor detection (GBM / pHGG / NB) | Note |
|---|---|---|---|
| **CSF2 (GM-CSF)** | CSF2RA | 51.5 / 54.0 / 56.5% | best-supported native myeloid-directed payload; GM-CSF toxicity is the limit |
| **IFNG** | IFNGR1 / IFNGR2 | 69.0 / 38.8 / 47.4 and 58.8 / 56.4 / 51.5% | CAR-T already secrete IFN-γ on activation, so the increment is small |
| C3, F10 | ITGAM | 25.1 / 24.2 / 25.8% | complement/integrin agonism, mechanism least clear |
| IFNA family | IFNAR1 | 32.8 / 26.6 / 29.6% | redundant with the interferon program CAR-T already induce |

**87 of the 167 are the opposite** — supplying the native ligand would make the macrophage
worse (CSF1 and IL34 onto CSF1R, GAS6 and LGALS3 onto MERTK, LGALS9 onto HAVCR2, C5 onto
C5AR1). For those the correct payload is a trap or a blocking binder, which is exactly what
the rank-1 pick does.

**The two headline picks survive the audit unchanged.** The secreted MERTK ectodomain is a
native receptor ectodomain whose target is the *ligand* GAS6/PROS1; it never contacts the
macrophage, and the receptor whose signalling it denies — MERTK — is the one the screen showed
to be TAM-restricted in all three families. That framing was already correct, and it is the
only native-protein trap on the pan-brain list. One caveat the correction exposes: GAS6's own
restriction index is 26.2 / 8.8 / −6.2, so in neuroblastoma GAS6 is supplied by malignant
cells as much as by TAM and the trap there is not TAM-specific. shTSC22D3 and shTNFAIP3 are
knockdowns of a cytosolic and a cytosolic-nuclear regulator inside the T cell — cis by
construction, unaffected.

## Limitations, stated plainly

- **The treated arm is two trials, and they disagree.** Only GSE242790 and GSE261235 carry
  human tumour tissue during CAR-T therapy; three further deposits (GSE255850, GSE284343,
  GSE305987) are CAR-T product only and cannot speak to the microenvironment. GSE186802
  (GD2 DMG, CSF and product) was identified but not analysed — its transfer from NCBI stalled
  repeatedly, and with two trials already meeting the cross-trial consistency requirement the
  third arm was dropped rather than left half-loaded.
- **The paediatric treated arm is thin.** Its pre-treatment tumour sample is a single patient
  (429 myeloid cells, 43 T cells) and pre- and post-treatment material was sorted differently
  (whole/myelin-depleted versus CD45-sorted), so compartment *proportions* are not comparable
  pre to post. Only within-compartment detection rates were used.
- **Depth differs by family.** Two of three naive atlases are single-nucleus (median 3,300 and
  5,300 UMI per nucleus) against whole-cell adult GBM data; detection rates are therefore
  compared within family, never across. Paediatric DMG is the shallowest spatial series
  (median 5,051 UMI per spot, 3 sections) and its enrichment estimates are the least certain.
- **Ambient contamination was excluded, not corrected.** Tumour T-cell pseudobulk is heavily
  contaminated by myeloid transcripts (C1QA/B/C, TREM2, SPP1, APOE top the raw list). 1,176
  myeloid-like and 3,099 malignant-like genes were flagged and removed from candidate
  nomination rather than deconvolved; a real T-cell-intrinsic gene that happens to be
  myeloid-high would have been discarded with them.
- **Two of seven scoring terms are judgement, not measurement.** Coupling to the CD44 knockout
  and buildability/graft safety were assigned by hand with written reasons in `scorecard.csv`.
  Dropping them changes the Class B order (A20 overtakes GILZ) but not the Class A pick.
- **NSG removes compartments that generated part of the signal.** B cells, NK cells, host
  endothelium and host microglia contribute to the human atlases and are absent from your
  model. Both picks were checked for ligand or substrate supply from tumour and macrophage
  alone; nothing else was.
- **Protein annotation is transcript-level throughout.** Detection of a transcript is not
  surface protein, and for a shed receptor such as MERTK the distinction matters.
- **Not assessed:** per-gene dispersion diagnostics, batch-effect modelling beyond the
  per-study design term, and any protein-level validation.
