# -*- coding: utf-8 -*-
"""Step 08b - Supplementary Methods DOCX for the LF transcriptome audit (called by step 08)."""
import os
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = 'Times New Roman'
WB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _font(run, size=10.5, bold=False, italic=False):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.append(rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rf.set(qn(a), FONT)
    run.font.size = Pt(size); run.bold = bold; run.italic = italic


def build(out_path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)
    st = doc.styles['Normal']; st.font.name = FONT; st.font.size = Pt(10.5)

    def h(text, size=12, before=12, after=4):
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text); _font(r, size, True); return p

    def para(text, size=10.5, after=6):
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(after); p.paragraph_format.line_spacing = 1.2
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(text); _font(r, size); return p

    def bullet(text, size=10.5):
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.first_line_indent = Cm(-0.4)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run('\u2022  '); _font(r, size, True)
        r = p.add_run(text); _font(r, size); return p

    def table(df, header_bold=True, size=8):
        t = doc.add_table(rows=1 + len(df), cols=len(df.columns)); t.style = 'Table Grid'
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for ci, c in enumerate(df.columns):
            p = t.rows[0].cells[ci].paragraphs[0]; r = p.add_run(str(c)); _font(r, size, header_bold)
        for ri in range(len(df)):
            for ci, c in enumerate(df.columns):
                p = t.rows[ri + 1].cells[ci].paragraphs[0]; r = p.add_run(str(df.iloc[ri, ci])); _font(r, size)
        return t

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('Supplementary Methods'); _font(r, 15, True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('Public ligamentum flavum transcriptomes re-examined: a donor-aware audit of age, diagnosis and '
                  'sensitivity to donor removal in GSE113212'); _font(r, 10.5, False, True)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('Version of 27 December 2026'); _font(r, 9.5)

    h('SM1. Search strategy, dates and inventory')
    para("GEO was searched on 26 December 2026 with (\"ligamentum flavum\"[All Fields]) AND gse[ETYP], which returned "
         "ten series (GSE113212, GSE271018, GSE267819, GSE294458, GSE274589, GSE205215, GSE204798, GSE206560, GSE289693, "
         "GSE289694). The search was repeated on 27 December 2026 through the NCBI E-utilities esearch interface (db = gds; "
         "query '(\"ligamentum flavum\"[All Fields]) AND gse[ETYP]') and returned the same ten records; no new LF series had "
         "appeared between the two dates. GSE289693 is a lineage-tracing amplicon series and was excluded from the "
         "transcriptomic inventory (its 26 run-level entries are listed in Table S8b). Sample-level attributes were read from "
         "the GEO series matrix and SOFT record, the SRA BioSample attributes, and the source publication where accessible; "
         "Table S1, Table S2a and Table S2b record the query, inclusion decisions and attributes.")

    h('SM2. GSE113212 preprocessing (frozen rules)')
    para("Input were the eight raw Agilent Feature Extraction files deposited with GSE113212 (GSM3100386\u2013GSM3100393; "
         "GPL17077, Feature Number version). The probe universe was the 35,789 probe identifiers listed in the GEO series "
         "matrix (data/GSE113212_probe_ids.txt). Rules were fixed once, before any differential-expression model was fitted, "
         "and were not changed between the primary model, the eight leave-one-donor-out models and the 35 partition models:")
    bullet("detection filter: gIsWellAboveBG = 1 in at least 4 of the 8 arrays (24,723 probes retained);")
    bullet("signal: gProcessedSignal, log2-transformed;")
    bullet("normalisation: limma::normalizeBetweenArrays(method = 'quantile') across the eight arrays;")
    bullet("symbol annotation: GPL17077 annotation table (data/GPL17077_annot.tsv); probes without a symbol are not carried "
           "forward;")
    bullet("collapse: one row per symbol, keeping the probe with the highest mean log2 expression (ties broken by probe "
           "identifier), giving 16,616 unique gene symbols (results/expr_gene.rds; Table S3).")

    h('SM2.3 Reconciliation of the 16,616-gene universe with the earlier 18,243-symbol universe')
    para("The earlier versions (v1\u2013v3) of this manuscript reported an 18,243-symbol matrix and 674 genes at q < 0.05. "
         "An archived copy of that limma output was inspected: it has 18,243 rows, 674 at q < 0.05 (406 higher, 268 lower), "
         "and 621 of its row labels are XLOC identifiers, not HGNC symbols. The v1\u2013v3 script chain is not part of the "
         "v4/v5 repository and was not re-run; the archived output and the method statements of the earlier versions point to "
         "three differences from the frozen v5 rules:")
    bullet("annotation source: the earlier collapse used the annotation distributed with the GEO series matrix, which "
           "assigns XLOC/LOC labels to probes without a current symbol, whereas v5 uses the GPL17077 annotation and drops "
           "probes without a symbol;")
    bullet("probe universe: v5 restricts the detection filter to the 35,789 probe IDs present in the series matrix; the "
           "earlier collapse operated on the annotated Feature Extraction rows, which differ by control and unannotated "
           "probes;")
    bullet("collapse rule: the earlier matrix averaged every probe assigned to a symbol, whereas v5 keeps a single probe per "
           "symbol (highest mean expression) so that each gene is represented by one measurement.")
    para("To show how the gene count and the result depend on the detection threshold under the frozen v5 annotation and "
         "collapse rules, the threshold was scanned from no filter to 8 of 8 arrays (Table SM2, work/probe_scan.R). The gene "
         "count falls monotonically from 22,231 (no filter) to 14,531 (8 of 8), and the number of genes at q < 0.05 rises "
         "from 100 to 610. The reported 16,616-gene universe corresponds to the rule 'well above background in at least half "
         "of the arrays' (k = 4); it was not selected by searching for a preferred result. The same rule was applied "
         "unchanged to the full model, all eight deletion models and all 35 partitions, and the primary result (527 genes) is "
         "one point in this monotone scan, not an outlier.")
    scan = pd.read_csv(os.path.join(WB, 'results', 'probe_filter_scan.csv'))
    scan = scan[scan['rule'].isin(['no detection filter', 'well_above_bg>=k'])][['rule', 'threshold', 'probes_kept', 'genes', 'n_sig', 'n_up', 'n_down']]
    para('Table SM2. Probe-filter scan (GSE113212, frozen annotation and collapse).', 9.5, 2)
    table(scan)

    h('SM3. Differential expression')
    para("limma 3.54.2: design ~ group (young LDH as reference), lmFit, eBayes, topTable(coef = 2, number = Inf); "
         "Benjamini\u2013Hochberg correction across the 16,616 genes; q < 0.05 defines a hit. Full model: 527 genes (309 "
         "higher, 218 lower in elderly LSS). The complete table is Table S3.")

    h('SM4. Donor-level sensitivity analyses')
    para("Leave-one-donor-out: each of the eight donors (codes L1 20 y, L2 20 y, L3 24 y, L4 19 y, S1 75 y, S2 83 y, "
         "S3 80 y, S4 82 y; Table S2a) was removed in turn and the same limma model was refitted on the seven remaining "
         "donors of the same 16,616-gene matrix. For each model we recorded the number of genes at q < 0.05, the Pearson and "
         "Spearman correlation of moderated t statistics with the full model, the fraction of the 527 full-model hits whose "
         "log2 fold change changed sign, the number retaining q < 0.05 with the same direction (retention) and the Spearman "
         "rank correlation of t statistics across all genes (Table S4a; per-gene results Table S4b). The jackknife range of "
         "log2 fold change and t per gene is in Table S4e.")
    para("Exact partition enumeration: all 70 labelled partitions of the eight donors into two groups of four were refitted "
         "with the same model; complementary assignments give identical absolute t statistics, leaving 35 unordered partitions "
         "(Table S4c; the observed 4-vs-4 partition is partition 1, flagged is_observed = TRUE). For each partition the number "
         "of genes at q < 0.05 was recorded: the observed partition gave 527, 33 partitions gave 0 and one partition (the "
         "non-observed partition pairing L1, S1, S2, S4 against L2, L3, L4, S3) gave 1 gene. For each gene the exact "
         "partition probability was the fraction of the 35 partitions with |t| at least as large as the observed |t| "
         "(Table S4d; minimum attainable 1/35 = 0.0286; 3,003 of 16,616 genes reach it). Partition quantities are finite-"
         "design separation diagnostics, not population-level or causal P values.")

    h('SM5. Hallmark gene-set analysis')
    para("MSigDB Hallmark gene sets (category H, 50 sets) were obtained with msigdbr 7.5.1; the exact gene-set table used is "
         "Table S5b (7,322 gene-set rows; file MD5 84ca54921d52b4f68b4d3b124d83a8e4). The pipeline calls "
         "fgsea::fgsea(pathways, stats, minSize = 15, maxSize = 500, nperm = 2,000) from fgsea 1.24.0; in this release "
         "fgsea::fgsea is a legacy wrapper that emits a deprecation notice and dispatches to fgseaSimple (the multilevel "
         "algorithm is not used). The statistic was the limma moderated t (elderly LSS vs young LDH), sorted in "
         "descending order; gene sets "
         "were restricted to 15\u2013500 genes present in the 16,616-gene universe; nPermSimple = 2,000 gene-set permutations; "
         "seed 20261226. All 50 sets are reported in Table S5a with NES, nominal P, BH-adjusted P (padj), set size and "
         "leading-edge genes (30 positive NES, 20 negative NES; 24 sets at padj < 0.05; 18 of the 20 positive-NES sets shown "
         "in Figure 4 are at padj < 0.05). Figure 4 displays the top 20 positive-NES sets by NES.")

    h('SM6. Rabbit mechanical-load data (GSE205215)')
    para("GSE205215 deposited nine rabbit LF RNA-seq libraries (three control/sham, three fused level, three ISC level; "
         "70-week-old male New Zealand White rabbits). The BioSample attributes are limited to strain, age, sex and tissue; "
         "no rabbit identifier, spinal level or side is recorded in GEO, BioSample or SRA, and the record does not state "
         "whether fused-level and ISC-level libraries come from the same animals, so libraries were treated as a descriptive "
         "comparison only and no animal-level or gene-level P value was computed.")
    para("The deposited Control-versus-ISC result table (21,048 of 23,408 genes with a finite fold change) was used. Human "
         "genes were mapped to rabbit through the Ensembl BioMart interface (Ensembl Compara release 116 [15,17]). Three "
         "mapping definitions were compared: (i) strict one-to-one orthologues (primary; 9,422 of 16,616 human genes "
         "mapped; 8,864 with a finite rabbit log2 fold change; Table S6a, S6b); (ii) upper-case symbol matching (11,172 human "
         "genes; 339 of 527 hits); and (iii) one-to-one orthologues with mean normalised count \u2265 10 in the ISC libraries "
         "(7,088 genes; 203 hits). Under the primary mapping, 183 of 262 human hits (69.8%) changed in the same direction; the "
         "Spearman rank correlation across matched genes was 0.191.")

    h('SM7. GSE274589: per-library QC and FPKM-to-limma pipeline')
    para("Six libraries are deposited (T01\u2013T06; BioSample treatment and Sample_description: T01\u2013T03 control, "
         "T04\u2013T06 overexpression). Per-library files were read and inspected row by row (Table S7a). Four libraries "
         "(T01, T03, T04, T05) are UTF-16LE tab-delimited text files carrying an .xls extension, each with 229,225 exon rows "
         "and 61,089 genes. Two libraries (T02 control, T06 overexpression) are legacy BIFF8 binary workbooks truncated at "
         "the 65,536-row Excel limit (65,535 data rows; 17,494 genes; 6,762 and 6,486 genes at FPKM \u2265 0.1). A library "
         "passed QC if its exon table was complete and it reported at least 12,000 genes at FPKM \u2265 0.1.")
    para("Gene-level FPKM values were obtained by summing the exon-level FPKM rows deposited with each library per Ensembl "
         "gene identifier; no reads were re-quantified. The steps were:")
    for t in ["matrix: union of Ensembl gene IDs reported in any of the six libraries; a gene absent from a library "
              "(including the truncated T02 and T06) was scored as FPKM = 0;",
              "expression filter: FPKM \u2265 0.1 in at least 2 of the 4 complete libraries (24,910 gene IDs);",
              "symbol collapse: one row per symbol, keeping the gene ID with the highest mean FPKM in the complete "
              "libraries (1,582 duplicated symbols dropped) \u2192 23,328 genes; symbols altered by Excel date conversion "
              "(15 cases, e.g. 1-Dec) were restored;",
              "transformation: log2(FPKM + 1); no quantile or other between-array normalisation;",
              "models: limma lmFit(~ group) and eBayes with BH correction, 3v3 (T01\u2013T03 vs T04\u2013T06) and 2v2 "
              "(T01, T03 vs T04, T05); within each model the expression filter rowSums(FPKM \u2265 0.1) \u2265 2 was "
              "re-applied, and because both models contain only complete libraries all 23,328 genes were retained in both;",
              "results: no gene at q < 0.05 in either model (minimum q 0.999993 and 0.388; Table S7b); gene-level output in "
              "Table S7d; concordance with GSE113212 in Table S7c (12,037 shared genes, 47.2% direction agreement, r = "
              "\u22120.14, rho = \u22120.10, 45.5% of the 380 human hits agree in the 2v2 model)."]:
        bullet(t)
    para("Why 23,328 genes are tested although T02 and T06 report only 17,494 genes: the matrix is derived from the four "
         "complete libraries, the truncated libraries contribute zeros for genes they do not report, and the expression "
         "filter is evaluated over the complete libraries; the model therefore tests the same 23,328 genes with and without "
         "the truncated libraries. The records do not identify the donors or the culture batches behind the six wells: the "
         "BioSample attributes give treatment only, the sample titles (T01\u2013T06) carry no group label, and the sample "
         "extract protocol is copied verbatim from a retinal study. The unit of inference is therefore recorded as a "
         "well/library whose donor and culture lineage are undocumented; wells were not treated as independent biological "
         "replicates (Table 2).")

    h('SM8. Sample structure of GSE206560 and GSE204798')
    para("GSE206560: the series summary describes circRNA sequencing of six samples and the overall design two conditions "
         "with three replicates each; the 12 libraries are six m6A IP and six input libraries labelled ossified or "
         "non-ossified, rep 1\u20133. SRA records give only source_name, tissue and antibody; no donor or patient attribute is "
         "recorded. IP and input libraries share replicate numbers, which suggests pairing within replicate, but the pairing "
         "and the number of donors behind the three replicates cannot be verified from public metadata. The pairs are "
         "therefore described as replicate-defined library pairs, not as three donor pairs (Table 2). GSE204798: four arrays "
         "(control L3/4; fused L2/3 and L4/5; control L2/3 and L4/5; ISC L3/4) from animals that are not identified; the "
         "repeated-level structure is unresolved.")

    h('SM9. Software versions and environment')
    para("R 4.2.3 (2023-03-15); limma 3.54.2; fgsea 1.24.0 (fgsea::fgsea legacy wrapper dispatching to fgseaSimple; "
         "nperm = 2,000); msigdbr 7.5.1; data.table 1.15.4; jsonlite 1.8.8; BiocParallel 1.32.6; statmod 1.5.0; "
         "ggplot2 3.5.1, patchwork 1.2.0, ggrepel 0.9.5 and scales 1.3.0 for figures. Python 3.13.16 with pandas 3.1.2, "
         "python-docx 1.2.0, openpyxl 3.1.5, xlrd 2.0.1 and lxml 6.2.1 was used for file handling, QC parsing of the "
         ".xls/.xlsx depositions and generation of the Word documents; downloads use the Python standard library only "
         "(urllib). The exact R sessionInfo() is in the code repository (environment/sessionInfo.txt), the R package "
         "versions in environment/R_package_versions.csv and the Python packages in environment/requirements.txt; "
         "scripts/00_check_environment.py verifies both stacks before a run.")

    h('SM10. Code, repository and number map')
    para("The code repository (scripts 00a\u201310, README, CODE_MAP.csv, environment files, locked input checksums) "
         "reproduces every number, table and figure in the manuscript from the public GEO files. Rscript run_all.R runs "
         "the environment check, the analysis, the main-text tables and the supplementary package, and rebuilds a clean "
         "manuscript DOCX; final Word styling and the PDF export are a separate manual Word finalisation step described in "
         "the README. scripts/00b_download_inputs.py fetches the large raw GEO files and verifies their SHA-256 digests; "
         "scripts/08c_finalize_supplementary.py recomputes the package MANIFEST and SHA-256 checksums after that step. "
         "Table S9 maps each number or claim to its source file and script step. The frozen repository is archived on Zenodo at "
         "https://doi.org/10.5281/zenodo.25686921.")
    doc.save(out_path)
    return out_path


if __name__ == '__main__':
    import sys
    print(build(sys.argv[1] if len(sys.argv) > 1 else 'Supplementary-Methods.docx'))