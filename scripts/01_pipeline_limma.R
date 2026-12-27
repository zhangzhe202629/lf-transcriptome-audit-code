# =====================================================================
# GSE113212 unified R re-analysis pipeline (frozen rules)
# R 4.2.3, limma 3.54.2, fgsea 1.24.0, msigdbr 7.5.1
# =====================================================================
suppressPackageStartupMessages({
  library(limma); library(data.table); library(jsonlite)
})
set.seed(20261226)
dir.create("results", showWarnings = FALSE)

## ---- 0. sample sheet -------------------------------------------------
samples <- data.frame(
  gsm   = c("GSM3100386","GSM3100387","GSM3100388","GSM3100389",
            "GSM3100390","GSM3100391","GSM3100392","GSM3100393"),
  donor = c("L1_20a","L2_20b","L3_24","L4_19","S1_75","S2_83","S3_80","S4_82"),
  age   = c(20,20,24,19,75,83,80,82),
  group = c(rep("LDH",4), rep("LSS",4)),
  stringsAsFactors = FALSE
)
samples$group <- factor(samples$group, levels = c("LDH","LSS"))

## ---- 1. parse Agilent Feature Extraction files -----------------------
read_fe <- function(path){
  con <- gzfile(path, "rt"); ln <- readLines(con, warn = FALSE); close(con)
  i0 <- grep("^FEATURES\t", ln)[1]
  txt <- paste(c(ln[i0], ln[(i0 + 1):length(ln)]), collapse = "\n")
  dt <- fread(text = txt, sep = "\t", header = TRUE, quote = "", fill = TRUE, showProgress = FALSE)
  dat <- dt[get(names(dt)[1]) == "DATA"]
  keep <- c("FeatureNum","ControlType","ProbeName","gProcessedSignal",
            "gIsSaturated","gIsFeatNonUnifOL","gIsBGNonUnifOL","gIsFeatPopnOL",
            "gIsPosAndSignif","gIsWellAboveBG")
  out <- dat[, ..keep]
  out[, gProcessedSignal := as.numeric(gProcessedSignal)]
  out[, gIsWellAboveBG := as.integer(gIsWellAboveBG)]
  out[, ControlType := as.integer(ControlType)]
  out
}

raw_list <- lapply(samples$gsm, function(g) {
  message("reading ", g)
  read_fe(file.path("data", paste0(g, ".txt.gz")))
})
names(raw_list) <- samples$gsm

## probe universe: probes present in the GEO series matrix (35,789)
mat_ids <- readLines("data/GSE113212_probe_ids.txt")
probes  <- sort(unique(mat_ids))

## well-above-background flag matrix (restricted to GEO matrix probes)
well <- sapply(samples$gsm, function(g) {
  d <- raw_list[[g]][ProbeName %in% probes]
  d <- d[!duplicated(ProbeName)]
  setNames(d$gIsWellAboveBG, d$ProbeName)[probes]
})
well[is.na(well)] <- 0L
keep_probe <- rowSums(well) >= 4

sig <- sapply(samples$gsm, function(g) {
  d <- raw_list[[g]][ProbeName %in% probes]
  d <- d[!duplicated(ProbeName)]
  setNames(d$gProcessedSignal, d$ProbeName)[probes]
})
sig <- sig[keep_probe, , drop = FALSE]
message("probes passing well-above-background filter (>=4/8): ", nrow(sig))

## log2 + quantile normalisation
expr_probe <- log2(sig)
colnames(expr_probe) <- samples$gsm
expr_probe <- normalizeBetweenArrays(expr_probe, method = "quantile")

## ---- 2. probe -> gene collapse ---------------------------------------
annot <- fread("data/GPL17077_annot.tsv", sep = "\t", header = TRUE)
annot <- annot[ProbeName %in% rownames(expr_probe) & !is.na(Symbol) & Symbol != ""]
annot <- annot[!duplicated(ProbeName)]
message("annotated filtered probes: ", nrow(annot))

ex <- data.table(ProbeName = rownames(expr_probe),
                 mean_expr = rowMeans(expr_probe),
                 expr_probe)
ex <- merge(ex, annot[, .(ProbeName, Symbol)], by = "ProbeName")
setorder(ex, Symbol, -mean_expr, ProbeName)
ex_g <- ex[!duplicated(Symbol)]
expr_gene <- as.matrix(ex_g[, samples$gsm, with = FALSE])
rownames(expr_gene) <- ex_g$Symbol
colnames(expr_gene) <- samples$gsm
message("unique gene symbols after collapse: ", nrow(expr_gene))
genes <- rownames(expr_gene)

## ---- 3. differential expression (full model, 4 vs 4) ------------------
fit_de <- function(mat, grp, nm){
  design <- model.matrix(~ grp)
  fit <- lmFit(mat, design)
  fit <- eBayes(fit)
  tt <- topTable(fit, coef = 2, number = Inf, sort.by = "none")
  tt$gene <- rownames(tt)
  tt$q <- p.adjust(tt$P.Value, method = "BH")
  tt
}
design_full <- model.matrix(~ samples$group)
fit_full <- eBayes(lmFit(expr_gene, design_full))
tt_full <- topTable(fit_full, coef = 2, number = Inf, sort.by = "none")
tt_full$gene <- rownames(tt_full)
tt_full$q <- p.adjust(tt_full$P.Value, method = "BH")
full <- data.table(gene = tt_full$gene, logFC = tt_full$logFC, AveExpr = tt_full$AveExpr,
                   t = tt_full$t, P.Value = tt_full$P.Value, q = tt_full$q, B = tt_full$B)
full[, sig := q < 0.05]
message("full model: q<0.05 = ", sum(full$sig),
        " (up ", sum(full$sig & full$logFC > 0), ", down ", sum(full$sig & full$logFC < 0), ")")
fwrite(full, "results/limma_full.csv")
saveRDS(expr_gene, "results/expr_gene.rds")

## ---- 4. leave-one-donor-out (8 models) --------------------------------
loo_list <- list()
for (i in seq_len(nrow(samples))) {
  keep <- setdiff(seq_len(nrow(samples)), i)
  grp <- droplevels(samples$group[keep])
  mat <- expr_gene[, keep, drop = FALSE]
  tt  <- fit_de(mat, grp, samples$gsm[i])
  tt$donor_removed <- samples$donor[i]
  tt$age_removed <- samples$age[i]
  tt$group_removed <- as.character(samples$group[i])
  tt$sig <- tt$q < 0.05
  loo_list[[i]] <- tt
}
loo <- rbindlist(loo_list)
fwrite(loo, "results/loo_per_gene.csv")

## per-model summary
m <- merge(loo, full[, .(gene, full_logFC = logFC, full_t = t, full_q = q, full_sig = sig)], by = "gene")
loo_sum <- m[, .(
  n_sig = sum(sig),
  n_up  = sum(sig & logFC > 0),
  n_down = sum(sig & logFC < 0),
  t_cor_pearson = cor(t, full_t),
  t_cor_spearman = cor(t, full_t, method = "spearman"),
  rank_cor_spearman_t = cor(t, full_t, method = "spearman"),
  sign_flip_frac_full_sig = mean(sign(logFC[full_sig]) != sign(full_logFC[full_sig])),
  retain_n = sum(full_sig & sig & sign(logFC) == sign(full_logFC)),
  retain_den = sum(full_sig),
  retention = sum(full_sig & sig & sign(logFC) == sign(full_logFC)) / sum(full_sig),
  retention_anydir = sum(full_sig & sig) / sum(full_sig)
), by = .(donor_removed, age_removed, group_removed)]
fwrite(loo_sum, "results/loo_summary.csv")

## jackknife range per gene (over 8 deletion models)
jk <- loo[, .(
  jk_logFC_min = min(logFC), jk_logFC_max = max(logFC),
  jk_logFC_range = max(logFC) - min(logFC),
  jk_t_min = min(t), jk_t_max = max(t),
  jk_t_range = max(t) - min(t),
  worst_donor_logFC = donor_removed[which.max(abs(logFC - full$logFC[match(gene[1], full$gene)]))],
  jk_q_max = max(q), jk_q_min = min(q)
), by = gene]
jk <- merge(jk, full[, .(gene, full_logFC = logFC, full_t = t, full_q = q, full_sig = sig)], by = "gene")
fwrite(jk, "results/jackknife_per_gene.csv")

## ---- 5. exact partition enumeration (35 unordered 4-vs-4) -------------
idx <- combn(8, 4)
keep_part <- idx[, apply(idx, 2, function(z) 1 %in% z)]   # canonical: donor 1 in group A
stopifnot(ncol(keep_part) == 35)
part_res <- list(); part_t <- matrix(NA_real_, nrow = length(genes), ncol = 35,
                                     dimnames = list(genes, NULL))
part_sig <- matrix(FALSE, nrow = length(genes), ncol = 35,
                   dimnames = list(genes, NULL))
for (j in seq_len(ncol(keep_part))) {
  A <- keep_part[, j]; B <- setdiff(1:8, A)
  ## levels A, B -> coefficient 2 is logFC = B - A.  For the observed partition
  ## A = LDH donors (1-4) and B = LSS donors (5-8), so logFC = LSS - LDH, the same
  ## orientation as the primary model; n_up/n_down are genes higher in groupB.
  grp <- factor(ifelse(seq_len(8) %in% A, "A", "B"), levels = c("A", "B"))
  tt <- fit_de(expr_gene, grp, paste0("P", j))
  part_t[, j] <- tt$t
  part_sig[, j] <- tt$q < 0.05
  part_res[[j]] <- data.table(partition = j,
                              groupA = paste(samples$donor[A], collapse = ";"),
                              groupB = paste(samples$donor[B], collapse = ";"),
                              n_sig = sum(tt$q < 0.05),
                              n_up = sum(tt$q < 0.05 & tt$logFC > 0),
                              n_down = sum(tt$q < 0.05 & tt$logFC < 0),
                              min_P = min(tt$P.Value))
}
parts <- rbindlist(part_res)
## observed partition = the design actually sampled (donors 1-4 = LDH, 5-8 = LSS).
## Identified from the sample sheet, not from the data (never by 'largest n_sig').
stopifnot(identical(as.character(samples$group), c(rep("LDH", 4), rep("LSS", 4))))
obs_label <- which(vapply(seq_len(ncol(keep_part)), function(j) identical(sort(keep_part[, j]), 1:4), logical(1)))
stopifnot(length(obs_label) == 1L)
observed_part <- obs_label
parts[, is_observed := seq_len(35) == observed_part]
## the observed partition must reproduce the primary model exactly (same orientation)
obs_row <- parts[observed_part]
stopifnot(obs_row$n_sig == sum(full$sig),
          obs_row$n_up == sum(full$sig & full$logFC > 0),
          obs_row$n_down == sum(full$sig & full$logFC < 0),
          max(abs(part_t[, observed_part] - full$t)) < 1e-8)
fwrite(parts, "results/partitions.csv")
saveRDS(part_t, "results/partition_t_matrix.rds")

## single-gene exact partition probability (two-sided by |t|)
obs_t <- full$t
p_part <- sapply(seq_along(genes), function(i) mean(abs(part_t[i, ]) >= abs(obs_t[i]) - 1e-12))
gene_perm <- data.table(gene = genes, t_obs = obs_t, p_partition = p_part,
                        n_ge = round(p_part * 35))
fwrite(gene_perm, "results/gene_partition_p.csv")

## ---- 6. Hallmark GSEA (fgsea, gene-set permutation) --------------------
suppressPackageStartupMessages(library(fgsea))
msig <- msigdbr::msigdbr(species = "Homo sapiens", category = "H")
msig <- as.data.table(msig)
hall <- split(msig$gene_symbol, msig$gs_name)
hall <- lapply(hall, unique)
fwrite(data.table(gs_name = rep(names(hall), lengths(hall)),
                  gene_symbol = unlist(hall)), "results/hallmark_genesets_used.csv")

stats <- setNames(full$t, full$gene)
stats <- sort(stats, decreasing = TRUE)
set.seed(20261226)
## fgsea::fgsea() in fgsea 1.24.0 is a legacy wrapper: it warns and dispatches to fgseaSimple
## (multilevel not used). Kept as fgsea::fgsea() because this is the call that produced the deposited results.
gsea <- fgsea::fgsea(pathways = hall, stats = stats, minSize = 15, maxSize = 500,
                     nperm = 2000)
gsea[, leadingEdge := sapply(leadingEdge, paste, collapse = ";")]
setorder(gsea, NES)
fwrite(gsea, "results/gsea_hallmark_all50.csv")

## ---- 7. session info ---------------------------------------------------
si <- capture.output(sessionInfo())
writeLines(si, "results/sessionInfo.txt")
message("DONE")
