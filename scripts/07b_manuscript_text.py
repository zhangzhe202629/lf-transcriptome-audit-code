# -*- coding: utf-8 -*-
"""Step 07b - v6 manuscript text (sections, tables, captions).
Numbers are injected from work/numbers.json (built by scripts/06_make_numbers.py).
"""

def build(n):
    """Return dict with keys: abstract, keypoints, intro, methods, results, etc."""
    T = {}

    # ---------------- Abstract ----------------
    T['abstract_bg'] = (
        "Background: Ligamentum flavum (LF) hypertrophy contributes to lumbar spinal stenosis (LSS), but public LF "
        "transcriptomes are small, heterogeneous and confounded. We audited the resources returned by an explicit GEO "
        "search, tested the donor-level stability of GSE113212, and distilled a reusable checklist for small-n public "
        "transcriptomes."
    )
    T['abstract_methods'] = (
        "Methods: On 27 December 2026 the GEO query returned ten series; one lineage-tracing amplicon series was excluded "
        "and nine resources were inventoried. GSE113212 was re-analysed with one pre-specified R/limma pipeline (probe "
        "filter, quantile normalisation, symbol collapse) followed by gene-set-permutation GSEA against MSigDB Hallmark. "
        "Each donor was removed in turn, all 35 unordered 4-versus-4 partitions were enumerated, and rabbit GSE205215 "
        "served as a descriptive direction check."
    )
    T['abstract_results'] = (
        f"Results: GSE113212 compares four men with lumbar disc herniation (19\u201324 years) with four men with LSS "
        f"(75\u201383 years); age and diagnosis coincide and all donors are male. Of {n['N_UNIV']} genes, {n['N_DEG']} "
        f"reached q < 0.05 ({n['N_UP']} higher, {n['N_DOWN']} lower). Removing one donor left between {n['LOO_MIN']} and "
        f"{n['LOO_MAX']} genes, and five of eight deletions left fewer than 35. The observed partition produced {n['N_DEG']} "
        f"genes; 33 other partitions produced none and one produced a single gene (minimum raw partition probability "
        f"1/35 = 0.0286). Six of nine resources cannot support a donor-level LFH comparison; in rabbit, {n['RAB_CONC']}% of "
        f"matched genes changed in the same direction."
    )
    T['abstract_concl'] = (
        "Conclusions: GSE113212 is a bulk programme aligned with male age and advanced degeneration; it cannot separate age "
        "from diagnosis, and its gene list is sensitive to donor removal. A six-step donor-aware audit is reusable for other "
        "small-n public transcriptomes; secondary differential expression alone does not identify a mechanism, biomarker or "
        "drug target."
    )

    # ---------------- Key points ----------------
    T['keypoints'] = [
        "GSE113212 compares four young men with disc herniation (19\u201324 years) with four elderly men with spinal "
        "stenosis (75\u201383 years); age and diagnosis are perfectly aligned and every donor is male.",
        f"In a single R/limma pipeline, {n['N_DEG']} of {n['N_UNIV']} genes differed at q < 0.05, but the list was "
        f"highly sensitive to removal of any single donor.",
        "Across all 35 unordered 4-versus-4 partitions, only the observed partition produced a bulk gene list (527 genes "
        "at q < 0.05); one other partition produced a single gene and 33 produced none. The minimum single-gene raw "
        "partition probability is 1/35 = 0.0286.",
        "Ten GEO records were returned; after excluding a lineage-tracing amplicon series, six of nine transcriptomic "
        "resources do not support a donor-level LFH group comparison.",
        "A six-step donor-aware audit (donor structure, labelability, frozen universe, donor deletion, partition "
        "enumeration, deposit QC) is reusable for other small-n public transcriptomes.",
        "The audited resources cannot, on their own, establish an LFH mechanism, biomarker or drug target.",
    ]

    # ---------------- Introduction ----------------
    T['intro'] = [
        "Hypertrophic ligamentum flavum (LF) narrows the lumbar canal and is one of the tissue changes behind lumbar "
        "spinal stenosis (LSS) [4\u20136]. The clinical picture is familiar: older patients with claudication and a thickened "
        "ligament on MRI. What turns a ligament into a thick ligament is less clear. Mechanical load, TGF-beta signalling, "
        "myofibroblast conversion, immune crosstalk and a tendon/ligament stem-cell lineage programme have all been "
        "proposed, with variable degrees of human, lineage-tracing and perturbation support [4\u20136,10].",

        "A broad GEO query for ligamentum flavum series returned ten records on 26 December 2026; a repeat query on "
        "27 December 2026 returned the same ten records. One series (GSE289693) "
        "reports lineage-tracing amplicon data and was excluded from the transcriptomic inventory. The remaining nine "
        "resources comprise bulk, single-cell, sorted-cell and m6A-circRNA measurements across human and rabbit materials. "
        "GSE113212 is the principal LF bulk comparison with eight arrays; other single-cell resources have limited or "
        "absent controls, the mechanical-load studies are small rabbit experiments [12,13], one resource is an in-vitro "
        "perturbation, one addresses ossification, and GSE289694 is an experimental human/mouse tendon-ligament stem-cell "
        "resource rather than a matched LFH case-control study.",

        "These data have been used as if they answered questions they cannot answer. A frequent error is to treat a bulk "
        "contrast between elderly stenotic and young herniated-disc LF as a contrast of hypertrophy, and to attach pathway "
        "names to the result. Another is to count single cells as replicates. A third is to stack annotation layers that "
        "share sources and present the count as convergent evidence. The field has also moved beyond transcriptomic "
        "prioritisation: a 2026 Cell study used lineage tracing and functional experiments to define a tendon/ligament "
        "stem-cell mechanism [10], and a 2026 genetic study localised LSS heritability to a stromal program and prioritised "
        "CRLF1 and MMP14 as localisation candidates [9]. Neither design makes GSE113212 a matched hypertrophy comparison: "
        "the Cell experiments supply direct perturbation and lineage evidence, whereas GSE113212 remains a male-only bulk "
        "contrast in which age and diagnosis coincide.",

        "We therefore did not add another annotation layer. We asked three narrower questions. First, what do the public "
        "LF datasets actually contain, sample by sample? Second, how much of the GSE113212 result survives when donors are "
        "removed one at a time or labels are reassigned? Third, is the candidate programme directionally concordant in an "
        "independent mechanical-load model? The output is a methodological audit: what these data can support, and what "
        "they cannot. We also set the sequence out as a short, reusable checklist for other small-n public "
        "transcriptomes in which donor structure, age and diagnosis can be confused (Table 3).",
    ]

    # ---------------- Methods ----------------
    T['m21'] = (
        "On 26 December 2026, we searched GEO with the query (\"ligamentum flavum\"[All Fields]) AND gse[ETYP], which "
        "returned ten series. GSE289693 was excluded because it reports lineage-tracing amplicon rather than transcriptomic "
        "abundance (its 26 run-level entries are listed in Supplementary Table S8b); the other nine resources were retained for "
        "the metadata inventory. We recorded species, material, "
        "platform, number of GEO entries, repeated structure, group definition, age and sex where reported, and the unit of "
        "inference. Sample-level attributes were verified against the GEO series matrix, the series SOFT record, SRA "
        "BioSample attributes and, where available, the source publication (Supplementary Table S2). Entries, libraries, "
        "arrays, donors and animals were recorded separately; a GEO entry was not treated as an independent donor unless "
        "the metadata supported that interpretation. The search log and exclusion reasons are given in Supplementary Table S1."
    )
    T['m22'] = (
        "GSE113212 contains eight Agilent one-channel arrays (GPL17077; SurePrint G3 Human GE v2 8\u00d760K). Four samples are "
        "from young donors undergoing surgery for lumbar disc herniation (LDH) and four from elderly donors with LSS. One "
        "array was analysed per donor. Sample titles, source names and characteristics (GSM3100386\u2013GSM3100393) all report "
        "ligamentum flavum, male sex and the age stated in the series matrix (Supplementary Table S2)."
    )
    T['m231'] = (
        "Pre-processing rules were defined once and applied unchanged to the eight raw Feature Extraction files "
        "(GSM3100386\u2013GSM3100393; GPL17077 Feature Number version). The probe universe was the 35,789 probe identifiers "
        "represented in the GEO series matrix. Probes flagged well above background (gIsWellAboveBG = 1) in at least four "
        "of the eight arrays were retained; processed signals (gProcessedSignal) were log2-transformed and quantile-normalised "
        "across arrays (limma::normalizeBetweenArrays, method = 'quantile'); probes were then collapsed to gene symbols by "
        "keeping, for each symbol, the probe with the highest mean log2 expression (ties broken by probe identifier). This "
        "produced {N_UNIV} unique gene symbols (R 4.2.3; limma 3.54.2; Supplementary Methods and code)."
    )
    T['m232'] = (
        "Differential expression used limma's empirical-Bayes moderated t-test (lmFit followed by eBayes, one binary group "
        "factor with young LDH as reference) [1,8] and Benjamini\u2013Hochberg correction across genes [7]. The primary pipeline "
        "was run once on the complete {N_UNIV}-gene matrix; no second implementation (in Python or otherwise) contributed to "
        "any number reported in this paper. All sensitivity models described below were fitted with this same R pipeline."
    )
    T['m233'] = (
        "Gene-set enrichment used MSigDB Hallmark gene sets (category H; {HM_N} sets; msigdbr 7.5.1; the exact gene-set table "
        "used has MD5 {HM_MD5} and is provided as a Supplementary File) and fgsea 1.24.0 (fgseaSimple; multilevel not used) "
        "[2,3,14,16]. The ranking metric was the limma moderated t statistic for elderly LSS versus young LDH, sorted in "
        "descending order; gene sets were restricted to 15\u2013500 genes present in the {N_UNIV}-gene universe "
        "and genes were not further collapsed. fgsea permutes gene sets within the fixed ranked list (gene-set permutation, "
        "nPermSimple = 2,000), not donor labels; these P values therefore describe concentration of a gene set in the ranked "
        "list and do not license exchange of donor labels. The random seed was 20261226. All {HM_N} Hallmark sets are reported "
        "with NES, nominal P, FDR, leading-edge genes and set size (Supplementary Table S5); Figure 4 displays only the top 20 "
        "positive-NES sets."
    )
    T['m24'] = (
        "Donor-level sensitivity used the same R pipeline and the same {N_UNIV}-gene matrix. First, each donor was removed in "
        "turn (8 deletion models, 7 donors each). For every model we recorded the number of genes at q < 0.05, the correlation "
        "of moderated t statistics with the full model (Pearson and Spearman), the proportion of the full-model hit list whose "
        "log2 fold change changed sign, the proportion that remained significant in the same direction (retention), and the "
        "Spearman rank correlation across all {N_UNIV} genes. For every gene we also report the jackknife range of log2 fold "
        "change and t statistics across the eight models, and the donor whose removal produced the largest change "
        "(Supplementary Table S4). Second, we enumerated all 70 labelled partitions of the eight donors into two groups of "
        "four; complementary label assignments give identical absolute t statistics, so these correspond to (8 choose 4)/2 = "
        "35 unordered partitions. For each partition we refitted the same limma model and recorded the number of genes at "
        "q < 0.05 (global separation, Figure 2C), and for each gene the exact partition probability, defined as the fraction "
        "of the 35 partitions with |t| at least as large as observed. The minimum attainable raw value for a single gene is "
        "1/35 = 0.0286. An add-one calculation such as 2/36 is a separate conservative reporting convention, not the "
        "definition of a two-sided test. Because age, diagnosis and group labels were not randomised, these probabilities are "
        "reported as finite-design separation diagnostics and are not interpreted as biological or causal P values. Global "
        "separation and single-gene partition probabilities answer different questions and are reported separately."
    )
    T['m25'] = (
        "GSE205215 is a long-term (52-week) posterolateral-fusion rabbit model: nine LF RNA-seq libraries labelled control "
        "(n = 3), fused level (n = 3) and intervertebral stress-concentration (ISC) level (n = 3) from 70-week-old male New "
        "Zealand White rabbits [12]. Each library is one GEO entry and one SRA run; the BioSample attributes are limited to "
        "strain, age, sex and tissue, and GEO, BioSample and SRA records give no animal identifier, and the record does not "
        "state whether fused-level and ISC-level libraries came from the same "
        "animals, while each rabbit can contribute more than one spinal level. Animal "
        "pairing is therefore unresolved and libraries were not treated as independent animals; the rabbit analysis is a "
        "descriptive direction comparison only. The deposited Control-versus-ISC result table was used. Three mapping "
        "definitions were compared. The primary mapping was (i) strict one-to-one orthologues from Ensembl Compara ({ENS_VER}; "
        "one-to-one orthologues only, one-to-many, many-to-many and many-to-one mappings excluded; table in Supplementary "
        "Table S6), obtained through the Ensembl BioMart interface [15,17]. Two sensitivity mappings were (ii) upper-case "
        "symbol matching and (iii) one-to-one orthologues with a mean normalised count of at least 10 in the ISC libraries. "
        "No gene-level Mann\u2013Whitney, Fisher or "
        "permutation P values are reported from this comparison; animal-level resampling was not possible because animal "
        "identities are not documented."
    )
    T['m26'] = (
        "GSE274589 contains six libraries of cultured human LF cells (T01\u2013T06). The series title refers to RMRP, "
        "GSDMD and Gli1 SUMOylation, whereas the series overall design describes Gli1-overexpressing LF cells versus "
        "normal control; BioSample treatment attributes and Sample_description assign T01\u2013T03 to control and "
        "T04\u2013T06 to overexpression, one single-end library is deposited per well (no repeated fractions), and the "
        "sample extract protocol text is copied from a retinal study. Neither the records nor the deposited design "
        "identify the donors or the culture batches behind the six wells, so wells were not treated as independent "
        "biological replicates. We refer to the resource as a Gli1-associated "
        "perturbation whose title and design disagree, without deciding which description is correct. Per-library QC "
        "(Supplementary Table S7a) shows that T02 and T06 are legacy binary .xls workbooks truncated at the 65,536-row "
        "limit, whereas T01, T03, T04 and T05 are complete UTF-16 tab-delimited text files with an .xls extension; only "
        "the four complete libraries were retained for the two-versus-two model. Gene-level FPKM values were obtained by summing "
        "the deposited exon-level FPKM rows per gene identifier (no reads were re-quantified). A common matrix was built from the union of gene identifiers reported in any of the "
        "six libraries, with a gene absent from a truncated library scored as zero; genes with FPKM \u2265 0.1 in at least "
        "two of the four complete libraries were retained and collapsed to one row per symbol (highest mean FPKM). Values "
        "were then log2(FPKM + 1)-transformed without further between-array normalisation, and limma lmFit/eBayes with "
        "Benjamini\u2013Hochberg correction was applied within each model (Supplementary Methods). Model composition, test "
        "statistics and direction concordance with GSE113212 (Supplementary Tables S7b and S7c; gene-level data in S7d) "
        "describe the deposited files only. Because the truncation cannot be repaired from the deposited files and the "
        "mapping rate is not reported, the resource is treated as QC-limited rather than as a failed replication."
    )
    T['m27'] = (
        "All metadata extracts, per-gene results, sensitivity outputs, orthology tables and figure source data are provided "
        "as Supplementary Files (Tables S1\u2013S9). Analysis code, a README (download instructions, input file placement, "
        "software environment, run order, expected run time and memory) and a per-number mapping to scripts and outputs "
        "(Supplementary Table S9) are available at [repository DOI to be inserted before submission]. GEO metadata and series "
        "matrices were retrieved on 26 December 2026, and the search was repeated on 27 December 2026, returning the same "
        "ten records [11]."
    )

    # ---------------- Results ----------------
    T['r31'] = (
        "Table 1, Table 2 and Figure 1 summarise the nine transcriptomic resources; the excluded GSE289693 amplicon series is "
        "recorded in the search log (Supplementary Table S1). Only three resources permit a limited donor- or animal-level "
        "group comparison: GSE113212 (4 versus 4 arrays), GSE271018 (3 trauma versus 6 degenerative donors after pseudobulk) "
        "and GSE205215 (three versus three rabbit libraries, animal pairing undocumented). GSE289694 contains 57 RNA-seq "
        "libraries of sorted tendon/ligament populations: 24 human LF libraries (14 hypertrophic, 10 normal; TLSC and TLPC "
        "fractions) and 33 mouse libraries (21 hypertrophic LF, 12 untreated Achilles tendon; TLSC, TLPC and tenocyte "
        "fractions; library-level inventory in Supplementary Table S8a); no xenograft RNA-seq libraries are deposited, and the "
        "resource is not a matched disease cohort. "
        "GSE267819 has three LFH libraries without controls; GSE294458 has one LSS and one LDH library; GSE204798 has four "
        "arrays (control L3/4, fused L2/3 and L4/5, control L2/3 and L4/5, ISC L3/4) from animals that are not identified; "
        "GSE206560 reports twelve libraries for the ossification phenotype: three ossified and three non-ossified "
        "replicates, each with an m6A IP and an input library; the replicate numbers suggest IP\u2013input pairing, but "
        "donor identity is not recorded, so the six pairs are replicate-defined library pairs rather than documented "
        "donor pairs. GSE289693 comprises 26 mouse Achilles-tendon amplicon libraries from six mice across "
        "timepoints; and GSE274589 is a QC-limited in vitro experiment with discordant title and design. GSE271018 was "
        "CD45-selected (CD45+ and CD45\u2212 cells mixed 3:7), samples mixed spinal ligament/tissue context, has unequal sex "
        "composition and differs in sampling level; cell proportions cannot be inferred from it."
    )
    T['t1_caption'] = (
        "Table 1. GEO records returned by the search and transcriptomic resources assessed. Counts are GEO entries, libraries "
        "or arrays and are not automatically independent donors or animals; GSE271018 age and sex are taken from source "
        "analyses [5,9]. GSE289693 is excluded as an amplicon lineage-tracing series."
    )
    T['t1_foot'] = (
        "LDH, lumbar disc herniation; LSS, lumbar spinal stenosis; LFH, ligamentum flavum hypertrophy; ISC, intervertebral "
        "stress-concentration level; y, years; F/M, female/male; TLSC, tendon/ligament stem cell; TLPC, tendon/ligament "
        "progenitor cell. Entries are not independent donors; see Table 2 for the documented unit of inference."
    )
    T['fig1_caption'] = (
        "Figure 1. GEO entries for the nine included transcriptomic resources. Bar length is the number of GEO entries "
        "(libraries or arrays), not the number of independent donors. Teal marks resources with a limited group contrast, "
        "orange marks GSE113212, and grey marks resources without a direct donor-level LFH comparison. GSE289693 is a "
        "lineage-tracing amplicon resource and is excluded."
    )
    T['t2_caption'] = (
        "Table 2. Documented sample structure, repeated fractions and unit of inference for the nine transcriptomic "
        "resources. Counts are verified against GEO series matrices, SRA BioSample attributes and source publications "
        "(Supplementary Table S2)."
    )
    T['t2_foot'] = (
        "CD45, protein tyrosine phosphatase receptor type C; DP, distal/proximal block not resolved from public metadata; "
        "ISC, intervertebral stress-concentration level; LF, ligamentum flavum; LDH, lumbar disc herniation; LSS, lumbar "
        "spinal stenosis; TLPC, tendon/ligament progenitor cell; TLSC, tendon/ligament stem cell; UMI, unique molecular "
        "identifier. 'Descriptive only' indicates that no donor-level inferential comparison is supported by the deposited "
        "design."
    )
    T['r32'] = (
        "The eight donors are four men aged 19, 20, 20 and 24 years operated for lumbar disc herniation and four men aged "
        "75, 80, 82 and 83 years with LSS. Donors are coded L1\u2013L4 (young LDH: L1, 20 years; L2, 20 years; L3, "
        "24 years; L4, 19 years; GSM3100386\u2013GSM3100389) and S1\u2013S4 (elderly LSS: S1, 75 years; S2, 83 years; "
        "S3, 80 years; S4, 82 years; GSM3100390\u2013GSM3100393), the same codes used in Supplementary Table S4. "
        "The age gap is 59 years and the ranges do not overlap (Figure 2A). Sex is "
        "constant, so sex does not confound the comparison; the sample is restricted to men, and no inference about women "
        "can be made. Age and diagnosis, however, are perfectly aligned: any gene that changes with age or with disc "
        "degeneration will appear in this contrast, and no adjustment within these eight samples can separate them."
    )
    T['fig2_caption'] = (
        "Figure 2. GSE113212 audit. (A) Age by group; horizontal bars mark group means. (B) Genes at q < 0.05 after removing "
        "each donor (same R/limma pipeline, 7 donors per model); the dashed line is the full eight-donor result "
        "({N_DEG} genes). Bars are labelled with the removed donor's code and age: L1\u2013L4, young LDH; S1\u2013S4, "
        "elderly LSS. L1 and L2 are the two donors aged 20 years; removing L2 leaves 0 genes, whereas removing L1 leaves "
        "38. (C) Exact partition enumeration over all 35 unordered partitions of the eight donors into two groups of four: "
        "number of genes at q < 0.05 in each partition. Of the 34 partitions other than the observed one, 33 gave 0 genes "
        "and one gave 1 gene; the observed partition is shown separately. Global separation in (C) is distinct from a "
        "single-gene partition probability, which has a minimum raw value of 1/35 = 0.0286."
    )
    T['r33'] = (
        "In the single R/limma pipeline, {N_DEG} of {N_UNIV} genes reached q < 0.05; {N_UP} were higher and {N_DOWN} lower "
        "in elderly LSS (Figure 3; complete table in Supplementary Table S3). By moderated t statistic the leading genes were "
        "CHRM3 (log2 fold change 2.11, q = 0.016), MYADML (\u22123.84, q = 0.016), TGFB1 ({TGFB1_FC}, q = {TGFB1_Q}) and "
        "BMPR1B ({BMPR1B_FC}, q = {BMPR1B_Q}); the largest fold changes (AMTN +6.33; OR52E8 \u22126.19) came from genes with "
        "low average signal, and no gene remained significant in all eight deletion models (Section 3.4). Hallmark rankings were "
        "descriptive rather than independent inferential evidence: {HM_STAT} (Figure 4; all {HM_N} sets with NES, nominal P, "
        "FDR, leading-edge genes and set size in Supplementary Table S5). Because age and diagnosis coincide, these "
        "enrichments cannot be assigned uniquely to hypertrophy or ageing."
    )
    T['fig3_caption'] = (
        "Figure 3. GSE113212, elderly LSS (n = 4) versus young LDH (n = 4), all male; descriptive volcano plot. Dashed line, "
        "q = 0.05. Labelled genes are named in the text for orientation only; they are descriptive, are not stable targets, "
        "and were not selected by any criterion that survives the donor-removal analyses in Figure 2."
    )
    T['fig4_caption'] = (
        "Figure 4. Top 20 positive-normalised-enrichment Hallmark sets for elderly LSS versus young LDH (4 versus 4). Rows "
        "labelled with FDR values are descriptive fgsea output from 2,000 gene-set permutations (gene-set permutation, not "
        "donor-label permutation). The figure shows 20 of the {HM_N} Hallmark sets; all {HM_N} sets, including leading-edge "
        "genes, are reported in Supplementary Table S5. Enrichment does not resolve the age\u2013diagnosis collinearity."
    )
    T['r34a'] = (
        "Removing one donor at a time with the same R pipeline left between {LOO_MIN} and {LOO_MAX} genes at q < 0.05, "
        "against {N_DEG} with all eight donors (Figure 2B). {LOO_LE35} of the eight deletions left fewer than 35 genes. Across the "
        "eight deletion models a median of {LOO_MED_RET}% of the {N_DEG} full-model genes retained significance with the same "
        "direction (range {LOO_RMIN}% to {LOO_RMAX}%). Removing donor S4 (aged 82 years) left {BEST_N} genes and "
        "{BEST_RET}% of the list; removing donor L2 (one of the two donors aged 20 years) or donor S3 (aged 80 years) "
        "left {WORST_N} genes and {WORST_RET}%. "
        "{LOO_EXTRA} Removing a donor also reduces statistical power, so these results do not show that a single donor is "
        "biologically aberrant. They do show that the gene list is not stable to the loss of one participating donor and "
        "should not be described as donor-robust."
    )
    T['r34b'] = (
        "Across the 35 unordered 4-versus-4 partitions (70 labelled assignments; complementary assignments give identical "
        "|t| statistics), the observed partition gave {PART_OBS_N} genes at q < 0.05; 33 of the other 34 partitions gave no "
        "gene at q < 0.05 and one partition gave a single gene (Figure 2C). Under "
        "complete enumeration with the absolute moderated t statistic, the minimum raw probability for any single gene is "
        "1/35 = 0.0286{GRN_SENTENCE}. This is a finite-design property, not evidence for a specific gene, and no add-one value "
        "(for example 2/36) is used as a two-sided P value. Because the labels correspond to non-overlapping age groups and "
        "diagnosis, no sharp-exchangeability or causal interpretation is assigned to these partitions. The distribution in "
        "Figure 2C summarises global separation (how many genes reach q < 0.05 under each partition) and is not a substitute "
        "for a per-gene partition probability."
    )
    T['r35'] = (
        "The age ranges do not overlap, every donor is male, and diagnosis is perfectly aligned with age. No within-sample "
        "adjustment can separate ageing from LDH/LSS diagnosis, and overlaps with external ageing-associated gene lists "
        "cannot estimate an age-attributable fraction. The earlier overlap comparison with an ageing-associated gene list "
        "has been removed from this version because neither its provenance nor its direction could be fixed independently "
        "of the contrast, and it does not inform any conclusion."
    )
    T['r36a'] = (
        "The GSE205215 Control-versus-ISC table reports 21,048 of 23,408 genes with a finite fold change. The nine "
        "libraries are three sham, three fused-level and three ISC-level samples; no animal identifier or pairing is recorded "
        "in GEO, BioSample or SRA, so no animal-level test is possible. Using strict one-to-one orthologues ({ENS_VER}), "
        "{RAB_ORTHO} of the {N_UNIV} human genes matched a rabbit orthologue and {RAB_MATCH} had a finite rabbit fold change. "
        "{RAB_RESULT} These counts are descriptive gene-list concordance; they are not animal-level hypothesis tests and are "
        "not accompanied by gene-level Mann\u2013Whitney, Fisher or permutation P values."
    )
    T['r36b'] = (
        "This is congruence at the level of a gene set, not replication. {RAB_TWOTHIRDS} of the human list changed in the "
        "same direction under chronic load in rabbit LF, but the effects were small, roughly one third did not agree, and "
        "few human genes were themselves significant in the deposited rabbit table. Species, surgical construct, mapping "
        "definition and sample structure differ from human LFH, and the comparison carries no information about age-related "
        "degeneration. It supports mechanical load as one plausible contributor but does not identify a cell, mediator or "
        "causal gene."
    )
    T['fig5_caption'] = (
        "Figure 5. Descriptive direction check using GSE205215 (Control versus intervertebral stress-concentration level; "
        "three rabbit libraries per reported group) for strict one-to-one human-rabbit orthologues ({ENS_VER}). (A) Rabbit "
        "log2 fold change for human genes grouped by human direction (human-up n = {RAB_NUP}; human-down n = {RAB_NDN}; "
        "remaining matched n = {RAB_NREST}); the annotation is a descriptive gene-level rank correlation. (B) Share of "
        "matched genes changing in the expected direction. Gene counts are not independent animal-level replicates; animal "
        "pairing is not documented."
    )
    T['r37'] = (
        "GSE274589 comprises six libraries of cultured human LF cells (T01\u2013T06; BioSample treatment and "
        "Sample_description: T01\u2013T03 control, T04\u2013T06 overexpression). The series title refers to RMRP, GSDMD "
        "and Gli1 SUMOylation while the overall design describes a Gli1-overexpression experiment; the two descriptions "
        "are not reconciled in the record, and the sample extract protocol text is copied from a retinal study. "
        "Per-library QC (Supplementary Table S7a) showed that two libraries, T02 (control) and T06 (overexpression), are "
        "legacy binary .xls workbooks truncated at the 65,536-row limit: each reports 17,494 genes and {QC_LOW_GENES} "
        "genes at FPKM \u2265 0.1, whereas the four complete libraries (UTF-16 tab-delimited text carrying an .xls "
        "extension) report 61,089 genes and {QC_HIGH_GENES} at FPKM \u2265 0.1. All six SRA runs are single-end with "
        "similar depth ({QC_SPOT_MIN}\u2013{QC_SPOT_MAX} million spots) and no mapping rate is deposited, so the limited "
        "coverage is not explained by sequencing depth. On gene-level FPKM with limma, the three-versus-three model "
        "(T01\u2013T03 versus T04\u2013T06) and the two-versus-two model restricted to the four passing libraries "
        "(T01, T03 versus T04, T05) both tested {QC_NTEST} genes and yielded no gene at q < 0.05 (minimum q {QC_MINQ3} "
        "and {QC_MINQ2}; Supplementary Table S7b). Across {QC_NMATCH} genes shared with GSE113212, direction agreement "
        "was {QC_CONC}% with a weak negative log fold-change correlation (r = {QC_R}, rho = {QC_RHO}; Supplementary Table "
        "S7c), and {QC_HITCONC}% of the {QC_NHIT} human hits present changed in the same direction. The resource is "
        "therefore treated as QC-limited, not as a failed replication of human LF hypertrophy."
    )
    T['r38'] = (
        "Chen and colleagues used GSE271018 as a donor-resolved resource and localised LSS heritability to a stromal "
        "annotation, prioritising CRLF1 and MMP14 without claiming that either gene causes LF remodelling [9]. Hu and "
        "colleagues used lineage tracing, human/mouse cell populations and functional experiments to define a "
        "tendon/ligament stem-cell mechanism [10]. Those experimental data are a stronger causal evidence type than "
        "secondary transcriptomic annotation. Our audit addresses a different question: GSE113212 cannot serve as a matched "
        "hypertrophy replication, is age-confounded and donor-sensitive, and should not be used to strengthen either study "
        "through additional colocalisation, docking or prediction."
    )
    T['r39'] = (
        "Three documentation conflicts in the public records are worth recording because each invites over-interpretation. "
        "First, GSE274589 carries a series title about RMRP\u2013GSDMD\u2013Gli1 SUMOylation and an overall design about Gli1 "
        "overexpression; the sample titles (T01\u2013T06) carry no group label, and group membership is carried only by "
        "the BioSample treatment attribute and the Sample_description field. The resource is therefore named here as a Gli1-associated "
        "perturbation with discordant title and design, not as a test of RMRP. Second, GSE113212 is described in its series "
        "title as hypertrophy-associated and in its summary as comparing hypertrophic elderly with non-hypertrophic young "
        "ligament, yet the young samples are labelled by the depositors as lumbar disc herniation and the elderly as lumbar "
        "spinal stenosis; the contrast therefore differs in age and surgical indication as well as in hypertrophy. Third, the "
        "sample extract protocol of GSE274589 is copied verbatim from an unrelated retinal study, so the extraction text "
        "cannot be used to describe how the intima-media samples were prepared and is not relied on here."
    )

    # ---------------- Discussion ----------------
    T['d1'] = (
        "The audit gives a plain answer to the question that started this work. GSE113212 shows that elderly stenotic "
        "ligament differs from young herniated ligament in men through a bulk programme that cannot be separated from age "
        "or diagnosis. It does not show that the programme is specific to hypertrophy, and its gene list is not robust to "
        "loss of individual donors. The design cannot supply a mechanism."
    )
    T['d2'] = (
        "Three layers of confounding should be kept apart. Age and diagnosis are perfectly collinear: no elderly LDH or "
        "young LSS donors are present, so any age effect and any disease effect are indistinguishable. Sex is constant, so "
        "it does not confound the contrast, but the sample is male-only and says nothing about women. The third layer is the "
        "sampling and disease context: elderly LSS and young LDH differ in surgical indication, likely in the distribution of "
        "lumbar levels sampled, in the stage of degeneration, in ligament thickness, calcification and fibrosis, and "
        "possibly in medication, comorbidity and activity. None of these is recorded in the GEO metadata, so none can be "
        "adjusted; they travel together with age and diagnosis."
    )
    T['d3'] = (
        "This is not an argument against public re-analysis. It is an argument about what each resource can support. "
        "Donor-level inference, matched designs and honest negative results remain necessary. The unmatched LF "
        "transcriptomic resources considered here cannot separate age from disease, supply a matched control for LFH or "
        "turn association into mechanism through another annotation layer. Direct lineage and perturbation evidence now "
        "exists in the field [10], but it comes from a different experimental design rather than from GSE113212."
    )
    T['d4'] = (
        "The next study we would run follows from these gaps rather than from another database. Cases would be MRI-confirmed "
        "LF hypertrophy at surgery; controls would be age-matched, either non-hypertrophic adjacent segments in the same "
        "patient or an independent matched group, not young trauma patients. Age, sex, body-mass index, diabetes, smoking, "
        "level and instability would be balanced, and a pilot of six plus six donors would set the variance before a "
        "discovery set of at least 12 plus 12 and an independent validation set of 20 plus 20. Single-nucleus RNA and ATAC "
        "sequencing would define donor-level cell states and regulatory elements; spatial transcriptomics on intact tissue "
        "would place the candidate state among collagen, elastic fibres, calcification and immune cells; whole-tissue RNA, "
        "DIA proteomics and histology would check that the signal is not a change in cell composition. Only then would "
        "perturbation in human LF fibroblasts under cyclic stretch, with young and aged donors, and a lineage-targeted "
        "intervention in an animal model be worth doing. Genetic data would remain a secondary module, localising a stromal "
        "program rather than proving mediation. Three go/no-go gates would apply: if a matched human cohort cannot be "
        "assembled with overlapping age and sex, the multi-omics investment should not be made; if a candidate state appears "
        "only in pseudobulk from a few donors, it should not be pursued; and if two independent perturbations of the main "
        "regulator do not move the fibrotic phenotype in the same direction, or the effect cannot be rescued, the mechanism "
        "claim should be dropped."
    )
    T['d5'] = (
        "The audit sequence is not specific to ligamentum flavum. Small case-control transcriptome series in orthopaedics "
        "and beyond are often deposited library by library, with age, indication and referral pathway travelling together; "
        "the same six questions decide whether such a series can carry a group comparison before any pathway is named. The "
        "sequence is cheap: it uses deposited metadata, frozen preprocessing code and refits of the same model, and it can "
        "be run before a resource is cited as evidence. It is not a substitute for a matched design or for perturbation; it "
        "is a gate that a public resource has to pass first. Where a series passes all six steps, donor-level differential "
        "expression is a defensible description; where it fails one, the failure should be reported with the number that "
        "shows it, as we have done for GSE113212 and GSE274589."
    )

    # ---------------- Limitations ----------------
    T['lim'] = (
        "The audit covers the ten GEO records returned by the documented query and may miss unpublished, non-indexed or "
        "differently labelled data. GSE113212 has four donors per group, its age and diagnosis cannot be adjusted, and the "
        "sex composition is male-only. The donor sensitivity analysis is a power-confounded stability check: removing a "
        "donor both reduces n and changes group composition, so small counts after deletion reflect reduced power as well "
        "as donor influence. The 35-partition enumeration characterises the finite design of these eight donors and does "
        "not provide a population-level test. The rabbit comparison rests on three libraries per group with no documented "
        "animal identifier or pairing, uses a deposited result table, and is descriptive only. No formal orthology resource "
        "can repair the absence of animal-level replication. GSE274589 is limited by two libraries deposited as legacy .xls "
        "workbooks truncated at the 65,536-row limit, which cannot be repaired from the record, and by an unreported "
        "mapping rate; its two-versus-two model rests on two libraries per group. The annotation-layer tally from the earlier version was removed "
        "because its sources were overlapping and not independent."
    )

    # ---------------- Conclusion ----------------
    T['concl'] = (
        "GSE113212 is a male-only four-versus-four bulk comparison in which age and diagnosis coincide; its differing-gene "
        "list is highly sensitive to donor removal. It describes a programme associated with advanced degeneration and older "
        "age but cannot identify a mechanism of LF hypertrophy, a biomarker or a drug target. Of ten GEO records returned by "
        "the search, nine were transcriptomic resources and six could not support a donor-level LFH group comparison. "
        "Secondary mining of these unmatched series cannot replace an age- and sex-balanced human cohort with independent "
        "replication and causal perturbation. The six-step checklist in Table 3 is offered as a minimum standard for "
        "citing small-n public transcriptomes as evidence."
    )

    T['m28'] = (
        "The audit followed a fixed sequence; each step was reported whether or not it passed, and no step was added after "
        "the result was known (Table 3). Step 1, donor structure: is each GEO entry a donor, an animal, a library, a cell or "
        "a fraction, and is an individual identifier recorded that links entries to the same person or animal? Step 2, "
        "labelability: do the groups differ in more than one recorded factor (age, sex, surgical indication, tissue source), "
        "so that no within-sample adjustment can separate them? Step 3, frozen universe: is the probe or gene universe fixed "
        "before any model, reported together with its filter, and carried unchanged into every sensitivity model? Step 4, "
        "donor deletion: does the result survive removal of each donor in turn, reported as a range and not only as an "
        "average? Step 5, label dependence: how many relabellings of the same group sizes give a positive result, and what "
        "is the smallest raw per-gene partition probability? Step 6, deposit quality: are the deposited files complete and "
        "internally consistent with the title, the design and the sample attributes? The reporting boundary that follows "
        "from these answers is stated explicitly: which comparisons the metadata support and which claims they cannot carry."
    )
    T['t3_caption'] = (
        "Table 3. Six-step donor-aware audit sequence for small-n public transcriptomes, applied to the ligamentum flavum "
        "series."
    )
    T['t3_foot'] = (
        "Each step is answered from deposited metadata and refits of the same model. The order matters: a negative answer "
        "at steps 1, 2 or 3 ends a donor-level comparison before any gene list is interpreted. Numbers cited for GSE113212 "
        "and GSE274589 are given in the text and in Supplementary Tables S2, S4, S7 and S9."
    )

    # ---------------- Declarations ----------------
    T['decl'] = [
        "Funding: [To be completed by the authors before submission: funding sources and grant numbers, or 'none'.]",
        "Competing interests: [To be completed by the authors before submission: declare none, or list.]",
        "Author contributions: [To be completed by the authors before submission: CRediT roles for each author.]",
        "Ethics: This study used publicly available de-identified data; no additional ethics approval or informed consent was "
        "required.",
        "Data and code availability: GEO accessions are listed in Table 1. Derived tables, per-gene results, orthology "
        "mapping and source data are provided as Supplementary Files; analysis code, a README, environment files and "
        "checksums are provided as a versioned repository snapshot (repository DOI to be inserted by the corresponding "
        "author at submission).",
        "Acknowledgements: [To be completed by the authors before submission.]",
        "Use of generative AI: [To be completed by the authors before submission, following the target journal's policy.]",
        "Preprint, preregistration and earlier versions: [To be completed by the authors before submission.]",
        "Corresponding author ORCID: [To be inserted before submission.]",
    ]

    T['refs_new'] = [
        "14. Korotkevich G, Sukhov V, Budin N, Shpak B, Artyomov MN, Sergushichev A. Fast gene set enrichment analysis. "
        "bioRxiv. 2021. doi:10.1101/060012.",
        "15. Smedley D, Haider S, Durinck S, et al. The BioMart community portal: an innovative alternative to large, "
        "centralized data repositories. Nucleic Acids Res. 2015;43(W1):W589-W598.",
        "16. Dolgalev I. msigdbr: MSigDB gene sets for multiple organisms in a tidy data format. R package version 7.5.1. 2022.",
        "17. Durinck S, Spellman PT, Birney E, Huber W. Mapping identifiers for the integration of genomic datasets with the "
        "R/Bioconductor package biomaRt. Nat Protoc. 2009;4(8):1184-1191.",
    ]
    def _fmt(v):
        if isinstance(v, str):
            return v.format(**n)
        if isinstance(v, list):
            return [_fmt(x) for x in v]
        if isinstance(v, dict):
            return {k: _fmt(x) for k, x in v.items()}
        return v
    return _fmt(T)
