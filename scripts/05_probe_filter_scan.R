# =====================================================================
# Sensitivity of the gene universe and hit count to the probe filter
# Reads results/probe_matrices.rds (sig, well, poss; 35,789 x 8)
# Output: results/probe_filter_scan.csv
# Shows that no simple detection threshold reproduces the earlier
# "18,243 genes / 674 significant" numbers quoted in the first draft.
# =====================================================================
suppressPackageStartupMessages({library(data.table); library(limma)})
pm <- readRDS("results/probe_matrices.rds")
sig <- pm$sig; well <- pm$well; poss <- pm$poss
probes <- rownames(sig); samples <- colnames(sig)
ann <- fread("data/GPL17077_annot.tsv", sep = "\t", header = TRUE)
ann <- ann[ProbeName %in% probes & !is.na(Symbol) & Symbol != "", .(ProbeName, Symbol)]
genes <- factor(c(rep("LDH", 4), rep("LSS", 4)), levels = c("LDH", "LSS"))
design <- model.matrix(~ genes)

eval_rule <- function(rule, thr, keep_probe, mean_thr = NA_real_) {
  pr <- probes[keep_probe]
  em <- normalizeBetweenArrays(log2(sig[pr, , drop = FALSE]), method = "quantile")
  d <- data.table(ProbeName = pr, mean_expr = rowMeans(em), em)
  names(d)[-(1:2)] <- samples
  d <- merge(d, ann, by = "ProbeName")
  setorder(d, Symbol, -mean_expr, ProbeName)
  eg <- d[!duplicated(Symbol)]
  if (!is.na(mean_thr)) eg <- eg[mean_expr >= mean_thr]
  if (nrow(eg) < 2) return(data.table(rule = rule, threshold = thr, mean_expr_threshold = mean_thr,
                                      probes_kept = length(pr), genes = nrow(eg), n_sig = NA, n_up = NA, n_down = NA))
  m <- as.matrix(eg[, ..samples]); rownames(m) <- eg$Symbol
  tt <- topTable(eBayes(lmFit(m, design)), coef = 2, number = Inf, sort.by = "none")
  q <- p.adjust(tt$P.Value, "BH")
  data.table(rule = rule, threshold = thr, mean_expr_threshold = mean_thr,
             probes_kept = length(pr), genes = nrow(eg), n_sig = sum(q < 0.05),
             n_up = sum(q < 0.05 & tt$logFC > 0), n_down = sum(q < 0.05 & tt$logFC < 0))
}

res <- rbindlist(list(
  eval_rule("no detection filter", 0, rep(TRUE, length(probes))),
  rbindlist(lapply(1:8, function(k) eval_rule("well_above_bg>=k", k, rowSums(well) >= k))),
  rbindlist(lapply(1:8, function(k) eval_rule("pos_and_signif>=k", k, rowSums(poss) >= k))),
  rbindlist(lapply(c(3, 4, 4.5, 5, 5.5, 6), function(m) eval_rule("well_above_bg>=4 + mean_expr", 4, rowSums(well) >= 4, m)))
), use.names = TRUE)
fwrite(res, "results/probe_filter_scan.csv")
print(res)
