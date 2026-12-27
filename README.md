# lf-transcriptome-audit-code

Code, archived metadata and frozen outputs for the manuscript

> **Public ligamentum flavum transcriptomes re-examined: a donor-aware reproducibility audit of age, diagnosis and sensitivity to donor removal in GSE113212**

The repository reproduces every analysis number, table, figure, supplementary file and a clean
manuscript DOCX from public NCBI GEO / SRA records. All code paths are relative to the repository
root. The zip ships the code, the small derived inputs and the archived metadata; the **large raw
GEO files are not redistributed in the zip** (section 4). A fresh clone therefore needs one online
step, `Rscript run_all.R --download` (or the files placed in `data/` manually); after that, the
whole analysis runs offline. What `run_all.R` produces automatically is listed in section 1; final
Word styling and the PDF export are a separate manual Word step.

---

## 1. Quick start

```
# from the repository root (Rscript and Python on PATH; set RSCRIPT / PYTHON to override)
Rscript run_all.R              # full run: 00a -> (00b --check: SHA-256) -> 00c -> 00d -> 01 -> 05a -> 05 -> 03 -> 04 -> 02 -> 09
                               #   -> 02b -> 06 -> 06b -> 08 -> 07 -> 10 -> verify
Rscript run_all.R --figures    # figures, numbers, tables, package and clean DOCX from existing results/
Rscript run_all.R --download   # same as full run, but first fetch + SHA-256-verify the raw GEO files (step 00b, network)
Rscript run_all.R --search     # repeat the GEO search first (step 00, network; optional)
```
On Windows PowerShell: `.\run_all.ps1` (switches `-FiguresOnly`, `-Download`, `-Search`).

Step 00a (`scripts/00_check_environment.py`) checks the Python and R packages before anything
runs and prints the exact install line for anything missing. Every full run then calls
`scripts/00b_download_inputs.py --check`, which verifies the byte size **and SHA-256** of all 11 raw
GEO files and the 7 shipped small files in `data/`; a missing, truncated or altered input stops the
run before any analysis starts. The run creates `dist/` and appends
a timestamped log to `work/run_all.log`. At the end `run_all.R` asserts the frozen numbers
(16,616 genes, 527 hits at q < 0.05, LOO range 0–601, partitions 33 × 0 / 1 × 1 / observed 527,
50 Hallmark sets, main tables present) and the presence of every output file.

**What one command regenerates:** all analysis results (`results/`, `work/`), main-text Tables 1–3
(`work/supp/Table{1,2,3}_main.csv`), Supplementary Tables S1–S9 and Supplementary Methods,
figures, Source Data, `dist/Supplementary_Files.zip`, `work/numbers.json`,
`work/numbers_sources.json`, a clean (python-docx) `dist/LF_transcriptome_audit_v6.docx`, and the
three audit CSVs.

**What one command does not do (manual Word finalisation):** the final typographic pass in
Microsoft Word (open `dist/LF_transcriptome_audit_v6.docx` and
`dist/LF_Supplementary_Files/Supplementary-Methods.docx`, save in place) and the PDF export
(`ExportAsFixedFormat`). After exporting the Supplementary PDF, run
`python scripts/08c_finalize_supplementary.py` to refresh `MANIFEST.csv`, `checksums.md5`,
`checksums.sha256` and `Supplementary_Files.zip` so they include the PDF. No numbers change in
the Word step.

## 2. Requirements

| Component | Version used for the frozen outputs | Install / check |
|---|---|---|
| R | 4.2.3; limma 3.54.2, fgsea 1.24.0, msigdbr 7.5.1 (Hallmark H, 50 sets), data.table 1.15.4, jsonlite 1.8.8, ggplot2 3.5.1, patchwork 1.2.0, ggrepel 0.9.5, scales 1.3.0, BiocParallel 1.32.6, statmod 1.5.0 | `environment/R_package_versions.csv`; minimum versions enforced by step 00a |
| Python | >= 3.8 (verified with 3.13.16): python-docx 1.2.0, pandas 3.1.2, openpyxl 3.1.5, xlrd 2.0.1 (legacy BIFF8 `.xls`), lxml 6.2.1 | `python -m pip install -r environment/requirements.txt` (minimums) or `-r environment/requirements.lock.txt` (exact pins) |
| Python, download | standard library only (`urllib`, `ssl`, `hashlib`); no curl needed; optional `certifi` for TLS-inspecting networks | `python scripts/dl_any.py URL --check-tls` |
| Word (manual step only) | Microsoft Word 16 for the final re-save / PDF export | not required for numbers |

**Exact environment locks** (generated from, and matching, the environment that produced the frozen
outputs):

* Python: `environment/requirements.lock.txt` pins the five direct packages and their transitive
  dependencies (`==`). `python -m pip install -r environment/requirements.lock.txt`.
* R: `environment/renv.lock` (lockfile format v1, R 4.2.3) was written by
  `environment/make_renv_lock.R` with `renv::lockfile_create()`/`renv::lockfile_write()` and contains
  the 11 packages the pipeline calls (`limma`, `fgsea`, `msigdbr`, `data.table`, `jsonlite`,
  `ggplot2`, `patchwork`, `ggrepel`, `scales`, `BiocParallel`, `statmod`) **plus their dependency
  closure** (54 package records, versions and sources). `renv::restore(lockfile = "environment/renv.lock")`
  rebuilds it in a clean library; `environment/validate_renv_lock.R` performs exactly that check in an
  empty temporary library (all 54 recorded versions must match — separator `-`/`.` normalised —
  and the 11 pipeline packages must load). The lock was created with `lockfile_create(force = TRUE)`
  rather than `renv::snapshot()` because the shared library on the build machine also contains
  unrelated GitHub-installed packages, which `snapshot()` refuses; the older
  `R_package_versions.csv` is kept as a plain-text version record.
* Conda (optional alternative recipe, not used by CI): `environment/environment.yml` pins
  `r-base=4.2.3` (Bioconductor 3.16), `python>=3.10,<3.14`, installs the 11 R packages from
  conda-forge/bioconda and the five Python packages inline via pip. Its linux-64 dependency solve
  was verified (python 3.13.16, r-base 4.2.3, limma 3.54.0, fgsea 1.24.0, BiocParallel 1.32.5,
  msigdbr 7.5.1, ggplot2 3.5.1, data.table 1.15.4, jsonlite 1.8.8, patchwork 1.2.0, ggrepel 0.9.5,
  scales 1.3.0, statmod 1.5.0). `environment/make_environment.R` regenerates the plain-text R files.
* `environment/restore_renv_lock.R <lockfile> <library-dir>` restores the lockfile into a persistent
  library (used by the `r-full` CI job); `environment/validate_renv_lock.R` is the throw-away
  clean-library check used by the `renv-lock` and `windows` jobs.

Validation of the lockfile was run locally on R 4.2.3 / Windows: fresh-library restore succeeded,
54/54 package versions matched and 11/11 core packages loaded (`VALIDATE_RENV_LOCK: PASS`).

## 3. Repository layout

```
run_all.R  run_all.ps1           single entry point
CODE_MAP.csv                     manuscript item -> script -> input -> output -> checked value
README.md                        this file
LICENSE  CITATION.cff  .zenodo.json  checksums.sha256
scripts/                         00a ... 10 (table below)
data/                            small archived inputs (section 4); large raw files fetched by 00b
meta/                            archived GEO/SRA metadata extracts (E-utilities JSON, series-matrix headers,
                                 parsed SRA records, GSE289694 SRA XML, SOFT headers) = primary records for S1, S2, S8
results/                         frozen R outputs (limma_full, LOO, partitions, GSEA, probe scan, RDS)
work/                            frozen numbers.json + numbers_sources.json, qc274589.json, rabbit_results.json,
                                 supp/ CSV (incl. Table1-3_main.csv), figs/ PNG + source_data/ CSV, audit CSVs, run_all.log
supplementary_tables/            published Supplementary Tables under their final file names
tests/                           unittest suite (Python only): downloader --only selection, dl_any,
                                 06b main tables, numbers provenance, Figure 5B Source Data, 07+10 rebuild
.github/workflows/ci.yml         CI: python (ubuntu tests + rebuild + audit), windows (tests + rebuild +
                                 renv.lock restore), renv-lock (clean-library restore), r-full (renv.lock
                                 environment restored into .renv/lib; raw GEO download + complete pipeline);
                                 no job is allowed to fail silently
environment/                     sessionInfo.txt, R_package_versions.csv, python_packages.txt, requirements.txt,
                                 requirements.lock.txt, renv.lock, environment.yml, make_environment.R,
                                 make_renv_lock.R, validate_renv_lock.R, restore_renv_lock.R
dist/                            created by the run: LF_Supplementary_Files/, Supplementary_Files.zip,
                                 LF_transcriptome_audit_v6.docx
```

## 4. Inputs

**Shipped in `data/`** (small; the offline run needs these plus the raw files below):
`GSE113212_probe_ids.txt` (35,789 probes), `GPL17077_annot.tsv` (probe annotation),
`bm_q1_symbols.tsv`, `bm_q2_rabbit.tsv`, `bm_q3_rabbit_symbols.tsv` (Ensembl BioMart release
116 exports), `GSE205215_Control_vs_ISC.csv` (deposited rabbit table, cached values),
`GSE113212_series_matrix.txt.gz` (589,130 bytes).

**Fetched online by `scripts/00b_download_inputs.py`** (NCBI GEO HTTPS; byte size **and SHA-256**
verified; the canonical URL/size/SHA-256 list is the `FILES` table in that script):

| Local file in `data/` | GEO URL (real deposited file name) | Size (bytes) |
|---|---|---|
| `GSM3100386.txt.gz` | `https://ftp.ncbi.nlm.nih.gov/geo/samples/GSM3100nnn/GSM3100386/suppl/GSM3100386_150514_1_1_young_Flavum_8.txt.gz` | 3,222,126 |
| `GSM3100387.txt.gz` | `.../GSM3100387/suppl/GSM3100387_150514_2_1_young_Flavum_19.txt.gz` | 3,219,281 |
| `GSM3100388.txt.gz` | `.../GSM3100388/suppl/GSM3100388_150514_2_2_young_Flavum_12.txt.gz` | 3,222,220 |
| `GSM3100389.txt.gz` | `.../GSM3100389/suppl/GSM3100389_150514_2_4_young_Flavum_23.txt.gz` | 3,190,214 |
| `GSM3100390.txt.gz` | `.../GSM3100390/suppl/GSM3100390_150514_1_2_old_Flavum_10.txt.gz` | 3,220,987 |
| `GSM3100391.txt.gz` | `.../GSM3100391/suppl/GSM3100391_150514_1_3_old_Flavum_16.txt.gz` | 3,187,068 |
| `GSM3100392.txt.gz` | `.../GSM3100392/suppl/GSM3100392_150514_1_4_old_Flavum_18.txt.gz` | 3,198,535 |
| `GSM3100393.txt.gz` | `.../GSM3100393/suppl/GSM3100393_150514_2_3_old_Flavum_20.txt.gz` | 3,190,436 |
| `GSE113212_series_matrix.txt.gz` | `https://ftp.ncbi.nlm.nih.gov/geo/series/GSE113nnn/GSE113212/matrix/GSE113212_series_matrix.txt.gz` | 589,130 |
| `GSE274589_RAW.tar` | `https://ftp.ncbi.nlm.nih.gov/geo/series/GSE274nnn/GSE274589/suppl/GSE274589_RAW.tar` | 37,427,200 |
| `GSE205215_tmm_Control_vs_ISC.xlsx` | `https://ftp.ncbi.nlm.nih.gov/geo/series/GSE205nnn/GSE205215/suppl/GSE205215_tmm_Control_vs_ISC.xlsx` | 7,232,990 |

GEO stores the eight GSE113212 raw files under descriptive names (for example
`GSM3100386_150514_1_1_young_Flavum_8.txt.gz`); `00b` downloads each real URL and saves it locally
as `data/GSM31003xx.txt.gz`, the short name the analysis scripts read. The earlier draft of this
README listed `.../suppl/GSM31003xx.txt.gz` URLs; those names do not exist on the server and have
been replaced by the deposited names above.

`scripts/dl_any.py URL SIZE OUT [--workers N] [--chunk BYTES] [--sha256 HEX] [--check-tls]` is a
pure-Python (urllib) Range downloader: resumable blocks in `OUT.chunks/`, retries with backoff,
byte-size and SHA-256 verification, and removal of the chunk directory and partial output on
failure. `--check-tls` tests the HTTPS handshake and prints remediation if the local Python trust
store cannot verify NCBI's certificate.

Usage of the downloader:
```
python scripts/00b_download_inputs.py                 # verify everything (size + SHA-256) and fetch what is missing
python scripts/00b_download_inputs.py --check         # verify only, never downloads (exit 1 on any failure); same as --verify
python scripts/00b_download_inputs.py --shipped       # verify only the 7 files shipped in data/ (offline checkout / CI)
python scripts/00b_download_inputs.py --only GSM3100386,GSE274589_RAW.tar
                                                      # subset: GSM/GSE id, local name (GSM3100386.txt.gz),
                                                      # deposited file name, or path in data/
```

`--only` accepts identifiers in any of the forms above (comma-separated); the selected files must
pass the same size + SHA-256 verification. An identifier that matches no input is an error (exit
code 2, valid ids are listed) instead of silently selecting nothing. `--only ... --check` verifies
only the selected raw files. Every verification failure (missing file, wrong size, SHA-256
mismatch) exits 1.

Derived / external files archived in `data/` (byte size and SHA-256 pinned in `DERIVED_SHA` in
`scripts/00b_download_inputs.py`; checked by `--check` and therefore by every full run):
`GSE113212_probe_ids.txt` (probe column of the series matrix), `GPL17077_annot.tsv` (from
`GPL17077.txt.gz`, streamed until `!platform_table_end`), the three BioMart exports (human symbols,
human–rabbit orthology, rabbit symbols), `GSE205215_Control_vs_ISC.csv` (sheet
`diff_Control_ISC.txt`, cached values; the deposited `.xlsx` stores log2 fold change as formulas
and must be read with `data_only=True`).

**Rebuild boundary for these derived inputs** (checked by `scripts/00d_rebuild_derived.py`, run
in every full run after 00c):

* `GSE113212_probe_ids.txt` is rebuilt **byte-identically** from the downloaded series matrix
  (`data/GSE113212_series_matrix.txt.gz`) and compared with the pinned SHA-256; probe count 35,789.
* `GSE205215_Control_vs_ISC.csv` is rebuilt from the deposited workbook
  (`data/GSE205215_tmm_Control_vs_ISC.xlsx`, sheet `diff_Control_ISC.txt`) as the 15-column subset
  C1–C3 = Control1–3, I1–I3 = ISC1–3, Ave_cont = Ave.cont, Ave_ISC = Ave.unstable and compared
  **column by column with the archived CSV** (23,408 rows; numeric tolerance 1e-9 relative, Inf/NA
  must agree). All 15 columns agree. The archived CSV is R 15-significant-digit formatting, so the
  rebuild is value-identical, not byte-identical. `00d` exits 1 on any difference; it skips a check
  (with a message) when the corresponding primary file is absent (`--figures` runs do not call 00d).
* `GPL17077_annot.tsv` and the three `bm_q*.tsv` BioMart exports are snapshots of external
  annotation resources (GEO platform GPL17077; Ensembl BioMart release 116, query definitions in the
  file headers). Re-querying those services later can return different content, so they are
  **archived, SHA-256-pinned inputs** (not re-derivable artifacts); their hashes are verified by
  00b on every run.
* All primary data that enter the statistical models are the 11 GEO files in the table above and
  are re-downloadable from NCBI.

Metadata archives in `meta/`: `gds_esummary.json` (10 GSE records, refreshed by step 00),
`<GSE>_series_matrix.txt.gz` headers for 7 series, `series_matrix_samples.json`,
`sra_GSE*_parsed.json`, `sra289694.xml`, `GSE205215_biosamples.txt`, `soft/` (GEO SOFT headers).
Every file in the repository zip is covered by `checksums.sha256` at the root; the original
file names, sizes and SHA-256 digests of the downloaded GEO files are listed in
`scripts/00b_download_inputs.py`.

## 5. Step-by-step what each script does

| Step | Script | Input | Output |
|---|---|---|---|
| 00a | `00_check_environment.py` | installed Python / R libraries | prints versions; exit 1 with install hints if a package is missing (minimum versions in the script) |
| 00 (optional, network) | `00_search_geo.py` | E-utilities esearch `("ligamentum flavum"[All Fields]) AND gse[ETYP]` → esummary | `meta/gds_esummary.json`; `--check` compares with the archived copy (10 records, same accessions) |
| 00b | `00b_download_inputs.py` (+ `dl_any.py`) | GEO HTTPS (real file names) | `--check` (called by every full run) verifies size + SHA-256 of the 11 raw files and the 6 other shipped inputs; without `--check` it also fetches what is missing. `--only` selects a subset by GSM/GSE id, local name, deposited name or path; unknown id → exit 2 |
| 00c | `00c_inventory_tables.py` | `meta/`, `data/GSE113212_series_matrix.txt.gz` | `work/supp/S1_search_log.csv`, `S2a_GSE113212_samples.csv`, `S2b_other_series_samples.csv`, `S8a_GSE289694_inventory.csv` (57), `S8b_GSE289693_inventory.csv` (26) |
| 00d | `00d_rebuild_derived.py` | `data/GSE113212_series_matrix.txt.gz`, `data/GSE205215_tmm_Control_vs_ISC.xlsx` (if downloaded) | rebuilds `GSE113212_probe_ids.txt` byte-identically (SHA-256 equal) and `GSE205215_Control_vs_ISC.csv` value-identically (15 columns × 23,408 rows); exit 1 on any difference |
| 01 | `01_pipeline_limma.R` | 8 GSM raw FE files, probe ids, GPL annotation | `results/limma_full.csv` (16,616; 527 hits: 309 up, 218 down), `loo_summary.csv`, `loo_per_gene.csv`, `jackknife_per_gene.csv`, `partitions.csv` (35; logFC = groupB − groupA, so the observed partition reproduces the primary LSS − LDH orientation and is checked by `stopifnot`), `gene_partition_p.csv`, `gsea_hallmark_all50.csv`, `hallmark_genesets_used.csv`, `probe_matrices.rds`, `sessionInfo.txt` |
| 05a | `05a_build_probe_matrices.R` | 8 GSM raw FE files | probe matrices for the scan |
| 05 | `05_probe_filter_scan.R` | probe matrices | `results/probe_filter_scan.csv` (k = 0…8) |
| 03 | `03_rabbit_orthology.py` | `results/limma_full.csv`, rabbit counts CSV, BioMart exports | `work/supp/S6_orthology_concordance.csv`, `S6b_strict_pairs.csv` (8,864), `work/rabbit_results.json` (incl. sensitivity tables 10/50 and mapping metadata) |
| 04 | `04_gse274589_qc.py` → `04_qc_274589_de.R` | `data/GSE274589_RAW.tar`, `results/limma_full.csv`, `data/bm_q1_symbols.tsv` | `work/qc274589.json`, `work/274589_models.json`, `work/supp/S7a`–`S7d` |
| 02 | `02_figures.R` | `results/`, `work/supp/S6b` | `work/figs/Figure3.png`–`Figure5.png` (fixed jitter seed 20261227; Figure 5B percentages computed from S6b, not typed in) |
| 09 | `09_source_data.py` | `work/supp/S1`,`S2a`; `results/`; `work/supp/S6b` | `work/figs/source_data/Fig1`–`Fig5` CSVs (8 files) |
| 02b | `02b_figures_fig1_fig2.R` | `source_data/Fig1_search_log.csv`, `results/` | `work/figs/Figure1.png`, `Figure2.png` |
| 06 | `06_make_numbers.py` | `results/`, `work/rabbit_results.json`, `work/qc274589.json`, `work/274589_models.json` | `work/numbers.json` (59 keys; no fallback constants — fails if any source file is missing) and `work/numbers_sources.json` (provenance: key → source file) |
| 06b | `06b_build_main_tables.py` | `work/supp/S1`, `S2a`, `S2b`, `S8a`, `work/274589_models.json`, `work/qc274589.json`, `results/*` | `work/supp/Table1_main.csv`, `Table2_main.csv`, `Table3_main.csv`, `Table_3_audit_checklist.csv`: every count, range and percentage computed from the source records and asserted against them |
| 08 | `08_build_supplementary_package.py` (+ `08b_build_supplementary_methods.py`) | `work/supp/*`, `results/*`, `work/qc274589.json`, `source_data/` | `dist/LF_Supplementary_Files/` (Tables S1–S9, Table S6b, Table 3 checklist, SM2, Supplementary-Methods.docx, Source_Data, README.txt (version v6), MANIFEST.csv, checksums.md5, checksums.sha256) and `dist/Supplementary_Files.zip` |
| 07 | `07_build_manuscript_docx.py` + `07b_manuscript_text.py` | `work/numbers.json`, `work/figs/Figure1–5.png`, `work/supp/Table{1,2,3}_main.csv` | `dist/LF_transcriptome_audit_v6.docx` (clean OOXML from python-docx; Tables 1–3 are read from the CSVs after asserting them against S1/S2/probe list, never typed into the script) |
| 10 | `10_number_audit.py` | DOCX, `work/numbers.json`, `work/numbers_sources.json`, `work/supp/Table*_main.csv`, `work/figs/source_data/*.csv`, `results/` | `work/Number_audit_v6.csv` (34 claims: claim → section → paragraph/cell → source file → numbers.json value), `work/Number_audit_tables.csv` (cell-by-cell DOCX vs CSV), `work/Number_audit_source_data.csv` (25 Source Data checks), `work/word_count.csv`; exit 1 on any mismatch |
| 08c (after Word export) | `08c_finalize_supplementary.py` | `dist/LF_Supplementary_Files/` incl. exported PDF | refreshed `MANIFEST.csv`, `checksums.md5`, `checksums.sha256`, `dist/Supplementary_Files.zip` |

Notes on statistical software wording: step 01 calls `fgsea::fgsea(..., nperm = 2000)` from fgsea
1.24.0. In that release `fgsea::fgsea` is a legacy wrapper that emits a deprecation notice and
dispatches to `fgseaSimple` (the multilevel algorithm is not used); the same is stated in the
Supplementary Methods (SM5, SM9) and in the manuscript Methods.

**Word finalisation (manual, once after the run).** Open `dist/LF_transcriptome_audit_v6.docx`
and `dist/LF_Supplementary_Files/Supplementary-Methods.docx` in Microsoft Word, save in place, and
export each to PDF with the same base name. Then run
`python scripts/08c_finalize_supplementary.py`. No numbers change in this step.

## 6. Frozen numbers (checked by `run_all.R` and step 10)

* GSE113212: 35,789 probes → 24,723 with signal in ≥ 4/8 arrays → 31,254 annotated probes →
  **16,616 symbols**; **527** genes at q < 0.05 (309 higher, 218 lower in LSS).
* Leave-one-donor-out: **0–601** genes; 5/8 models < 35; median retention 2.5% (0–75.1%);
  t correlation 0.96–0.98; no sign flip. Donor codes L1–L4 (GSM3100386–389; 20, 20, 24, 19 y),
  S1–S4 (GSM3100390–393; 75, 83, 80, 82 y).
* 35 unordered 4-vs-4 partitions: observed 527 (n_up 309, n_down 218, identical to the primary
  model); **33 × 0** genes; **1 × 1** gene; minimum raw probability 1/35 = 0.0286 reached by
  3,003 genes (18.1%).
* Hallmark: **50** sets (30 NES > 0, 20 NES < 0, 24 padj < 0.05, 18/20 top positive FDR < 0.05);
  gene-set table MD5 `84ca54921d52b4f68b4d3b124d83a8e4`.
* Rabbit GSE205215: 21,048 / 23,408 finite; 9,422 one-to-one matches; 8,864 with finite rabbit
  logFC; 262 hits (172/90); 183/262 = 69.8% concordant (75.6% of human-up, 58.9% of human-down);
  rho 0.191; high-expression subset 7,088 / 203 / 73.9%.
* GSE274589: 6 libraries; T02/T06 truncated (17,494 genes) vs complete 61,089; 23,328 tested;
  minimum q 0.999993 (3v3) / 0.388 (2v2); 12,037 shared genes; 47.2% agreement (r = −0.14).
* Probe-filter scan: genes 22,231 → 14,531 and hits 100 → 610 for k = 0…8
  (`results/probe_filter_scan.csv`).

`CODE_MAP.csv` maps each manuscript table, figure and claim to its script and output.
`supplementary_tables/Table_S9_number_map.csv` is the same map in manuscript form (its script
column refers to the file names in `scripts/`).

## 7. Known limits of reproduction

* The final Word typography and PDF export are manual (section 1); `run_all.R` stops at a clean
  python-docx DOCX and a Supplementary package whose checksums must be refreshed by `08c` after the
  PDF is exported.
* The large raw GEO files are fetched online by `00b`, not redistributed; therefore the first run
  on a new machine needs network access once (or the 11 files copied into `data/`).
* `meta/` holds the metadata extracts used for S1, S2, S8; raw sequencing/array files are not
  redistributed and are fetched from GEO by step 00b.
* The documented GEO query was corrected to the string that returns the ten records on
  E-utilities: `("ligamentum flavum"[All Fields]) AND gse[ETYP]` (see step 00; `--check`
  confirms the same ten accessions).
* `Supplementary Methods S2.3` explains that the superseded v2 universe (18,243 symbols / 674
  hits) is not reproduced by the frozen pipeline; it is archived only as a historical note.

## 8. Data availability, licence, citation

All inputs are public NCBI GEO / SRA records (GSE113212, GSE205215, GSE204798, GSE206560,
GSE271018, GSE267819, GSE274589, GSE289693, GSE289694, GSE294458) and Ensembl BioMart exports.
Code: MIT licence (`LICENSE`); tables and text: CC BY 4.0. Citation metadata:
`CITATION.cff`. The frozen snapshot is archived on Zenodo with DOI
[10.5281/zenodo.25686921](https://doi.org/10.5281/zenodo.25686921), referenced consistently
in `.zenodo.json`, `CITATION.cff` and the manuscript.

## 9. Tests and continuous integration
```
python -m unittest discover -s tests -v      # 13 tests, Python only, about 6 s, no network
```

`tests/test_package.py` covers: `00b --only` selection in all identifier forms and exit code 2 for
an unknown id; URL/size/SHA-256 table integrity; `dl_any` argument parsing, SHA-256 helpers and
cleanup of chunks on failure; `06b` main tables equal to the archived CSVs and to S1/S2/S8a;
`numbers.json` ↔ `numbers_sources.json` provenance (59 keys, all source files exist); Figure 5B
Source Data recomputed from Figure 5A; and a rebuild of the clean DOCX (`07`) followed by the
semantic audit (`10`) that must exit 0 with 34/34 claims, 152/152 table cells and 25/25 Source Data
checks OK.

`.github/workflows/ci.yml` runs on push / pull request / manual dispatch. **No job has
`continue-on-error`; every job is required to pass.**

* job `python` (ubuntu, Python 3.13): install `environment/requirements.lock.txt`, step 00a
  `--python-only`, `compileall`, `00b --shipped` on the 7 shipped inputs (size + SHA-256), `00d`,
  the 13 unit tests, then `07` + `10` again and upload the audit CSVs, audit tables and clean DOCX
  as artifacts.
* job `windows` (windows-latest): the same Python steps (lock install, 00a, `compileall`,
  `00b --shipped`, `00d`, 13 unit tests, `07` + `10` rebuild and audit) **plus** R 4.2.3 from
  `r-lib/actions/setup-r@v2`, renv 1.0.7 and
  `Rscript environment/validate_renv_lock.R environment/renv.lock` (clean-library restore on
  Windows, where CRAN/Bioconductor binaries are used, matching the local validation). Artifacts are
  uploaded separately as `audit-outputs-windows`.
* job `renv-lock` (ubuntu-22.04, R 4.2.3, Posit Package Manager binaries for CRAN): install
  renv 1.0.7, then `Rscript environment/validate_renv_lock.R environment/renv.lock`. This restores
  all 54 packages into an empty temporary library, asserts exact versions, and loads the 11
  pipeline packages from that library. Fails the workflow on any mismatch.
* job `r-full` (ubuntu-22.04, R 4.2.3 + Python 3.13, **environment from `environment/renv.lock`,
  not conda packages**): installs system headers, runs
  `Rscript environment/restore_renv_lock.R environment/renv.lock .renv/lib`, points
  `R_LIBS_USER` at `.renv/lib`, checks in a separate step that `.renv/lib` is on `.libPaths()` and
  that limma 3.54.2, fgsea 1.24.0, msigdbr 7.5.1 are the active versions, installs
  `environment/requirements.lock.txt`, runs step 00a for R and Python, then
  `Rscript run_all.R --download` — the 11 raw GEO files are downloaded from NCBI and verified by
  size + SHA-256 (step 00b), the 6 shipped inputs and 2 rebuildable derived inputs are checked
  (00b --check, 00d), and the complete pipeline runs from raw files through limma / LOO / partitions
  / GSEA (01), probe scan (05), rabbit orthology (03), GSE274589 QC (04), figures (02/02b/09),
  numbers (06), main tables (06b), supplementary package (08), clean DOCX (07) and semantic audit
  (10) with the frozen-number assertions. Figures, audit CSVs, clean DOCX and `work/run_all.log`
  are uploaded as artifacts.

Local validation done before freezing: `Rscript run_all.R` full run exit 0 and `--figures` exit 0
with audit 34/34, 152/152, 25/25; `validate_renv_lock.R` PASS (54/54 versions, 11/11 core packages);
`restore_renv_lock.R` PASS (persistent library with 11/11 core packages). CI does not run the Word
re-save/PDF export (manual step, section 1). A successful GitHub Actions run record is produced by
the first push (the workflow file cannot trigger a runner from a local checkout).
