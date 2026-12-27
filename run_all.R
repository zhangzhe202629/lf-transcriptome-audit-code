#!/usr/bin/env Rscript
# =====================================================================
# One-command reproduction of every analysis output, table, figure and a clean manuscript DOCX
# (v6 code base).  Final Word/PDF formatting is a separate manual step (README, Word finalisation).
# Run from the repository root:
#   Rscript run_all.R               # full offline run: 00a -> (00b --check: input SHA-256) -> 00c -> 00d -> 01 -> 05a -> 05 -> 03 -> 04
#                                   #   -> 02 -> 09 -> 02b -> 06 -> 06b -> 08 -> 07 -> 10 -> verify
#   Rscript run_all.R --figures     # figures + numbers + tables + package from existing results/
#   Rscript run_all.R --download    # additionally fetch raw GEO inputs first (step 00b, network)
#   Rscript run_all.R --search      # additionally repeat the GEO search (step 00, network)
# Requirements: R 4.2.3 with limma 3.54.2, fgsea 1.24.0, msigdbr 7.5.1, data.table,
#   jsonlite, ggplot2, patchwork, ggrepel, scales, BiocParallel, statmod;
#   Python >=3.8 with python-docx, pandas, openpyxl, xlrd, lxml (environment/requirements.txt).
#   Step 00a checks both stacks before anything else runs.
# Inputs: data/ ships the small derived inputs (SHA-256 pinned in 00b, checked automatically at the
#   start of every full run); 00b fetches and SHA-256-verifies the large raw
#   files (README section 2).  The zip does not contain those raw files, so a fresh clone needs
#   either `--download` once (network) or the raw files placed in data/ manually.
# =====================================================================
root <- normalizePath(".", mustWork = TRUE); setwd(root)
dir.create("work", showWarnings = FALSE); dir.create("dist", showWarnings = FALSE)
logf <- file.path("work", "run_all.log")
say <- function(...) {
  msg <- paste0("[", format(Sys.time(), "%H:%M:%S"), "] ", paste0(..., collapse = ""))
  cat(msg, "\n"); cat(msg, "\n", file = logf, append = TRUE); flush.console()
}
rscript <- file.path(R.home("bin"), if (.Platform$OS.type == "windows") "Rscript.exe" else "Rscript")
python  <- Sys.getenv("PYTHON", unset = "python")
run <- function(cmd, args, label) {
  say("RUN  ", label); t0 <- Sys.time()
  st <- system2(cmd, args)
  el <- round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 2)
  say("DONE ", label, " | exit=", st, " | ", el, " min")
  if (!identical(as.integer(st), 0L)) stop("step failed: ", label)
}
args <- commandArgs(trailingOnly = TRUE)
fig_only <- "--figures" %in% args
do_dl    <- "--download" %in% args
do_search<- "--search" %in% args

## ---- environment check (step 00a) -----------------------------------
Sys.setenv(RSCRIPT = rscript)
run(python, "scripts/00_check_environment.py", "00a environment check (Python + R packages)")

if (do_search) run(python, "scripts/00_search_geo.py", "00  GEO search (network)")
if (do_dl)     run(python, "scripts/00b_download_inputs.py", "00b download raw inputs (network)")

if (!fig_only) {
  need <- c(file.path("data", sprintf("GSM3100%s.txt.gz", c("386","387","388","389","390","391","392","393"))),
            "data/GSE113212_probe_ids.txt", "data/GPL17077_annot.tsv",
            "data/GSE205215_Control_vs_ISC.csv", "data/GSE274589_RAW.tar",
            "data/GSE113212_series_matrix.txt.gz", "data/bm_q1_symbols.tsv",
            "data/bm_q2_rabbit.tsv", "data/bm_q3_rabbit_symbols.tsv", "meta/gds_esummary.json")
  miss <- need[!file.exists(need)]
  if (length(miss)) stop("missing inputs (run with --download or see README section 2):\n  ", paste(miss, collapse = "\n  "))
  ## automatic input verification: byte size + SHA-256 of all 11 raw files and 6 shipped derived inputs
  run(python, "scripts/00b_download_inputs.py --check", "00b input verification (size + SHA-256)")
  run(python, "scripts/00c_inventory_tables.py", "00c inventory tables S1/S2/S8")
  run(python, "scripts/00d_rebuild_derived.py", "00d derived-input rebuild checks (probe ids; rabbit CSV values)")
  run(rscript, "scripts/01_pipeline_limma.R", "01  GSE113212 limma + LOO + partitions + GSEA")
  run(rscript, "scripts/05a_build_probe_matrices.R", "05a probe matrices")
  run(rscript, "scripts/05_probe_filter_scan.R", "05  probe-filter scan")
  run(python, "scripts/03_rabbit_orthology.py", "03  rabbit orthology concordance")
  run(python, "scripts/04_gse274589_qc.py", "04  GSE274589 QC + models")
}
run(rscript, "scripts/02_figures.R", "02  Figures 3-5 (base layout)")
run(python, "scripts/09_source_data.py", "09  figure source data")
run(rscript, "scripts/02b_figures_fig1_fig2.R", "02b Figures 1-2 (v6 layout)")
run(python, "scripts/06_make_numbers.py", "06  work/numbers.json")
run(python, "scripts/06b_build_main_tables.py", "06b main-text Tables 1-3 from source records (CSV)")
run(python, "scripts/08_build_supplementary_package.py", "08  Supplementary Tables + Methods + ZIP")
run(python, "scripts/07_build_manuscript_docx.py", "07  manuscript DOCX (dist/)")
run(python, "scripts/10_number_audit.py", "10  number audit")

## ---- hard checks on the frozen numbers -----------------------------
say("VERIFY")
lf <- read.csv("results/limma_full.csv"); stopifnot(nrow(lf) == 16616L, sum(lf$q < 0.05) == 527L)
loo <- read.csv("results/loo_summary.csv"); stopifnot(nrow(loo) == 8L, min(loo$n_sig) == 0L, max(loo$n_sig) == 601L)
pt <- read.csv("results/partitions.csv"); obs <- pt[pt$is_observed == TRUE, "n_sig"]
stopifnot(nrow(pt) == 35L, obs == 527L, sum(pt$n_sig == 0) == 33L, sum(pt$n_sig == 1) == 1L)
gs <- read.csv("results/gsea_hallmark_all50.csv"); stopifnot(nrow(gs) == 50L)
rq <- jsonlite::fromJSON("work/rabbit_results.json")
req <- c("work/supp/S1_search_log.csv", "work/supp/S9_number_map.csv",
         "work/supp/Table1_main.csv", "work/supp/Table2_main.csv", "work/supp/Table3_main.csv",
         "work/supp/Table_3_audit_checklist.csv",
         "work/numbers_sources.json",
         "work/figs/Figure1.png", "work/figs/Figure5.png",
         "dist/LF_Supplementary_Files/MANIFEST.csv", "dist/Supplementary_Files.zip",
         "dist/LF_transcriptome_audit_v6.docx", "work/Number_audit_v6.csv")
stopifnot(all(file.exists(req)))
say("checks passed: 16616 genes | 527 hits | LOO 0-601 | partitions 33x0, 1x1, 527 | Hallmark 50")
say("ALL DONE - analysis outputs in results/, work/, supplementary_tables/, dist/;")
say("           final Word/PDF still need the manual Word finalisation step (README).")