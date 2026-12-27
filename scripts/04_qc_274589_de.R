# GSE274589: limma 3v3 and 2v2 models on gene-level FPKM (log2(FPKM+1))
suppressPackageStartupMessages({library(limma); library(jsonlite)})
mat <- read.csv("work/274589_gene_fpkm.csv", check.names = FALSE, stringsAsFactors = FALSE)
st <- fromJSON("work/qc274589_stage1.json")
libs <- c("T01","T02","T03","T04","T05","T06")
restrict <- function(libs) {
  m <- as.matrix(mat[, libs]); rownames(m) <- mat$symbol
  m <- m[rowSums(m >= 0.1) >= 2, , drop = FALSE]
  log2(m + 1)
}
run <- function(sel_ctrl, sel_over, tag) {
  L <- c(sel_ctrl, sel_over)
  x <- restrict(L)
  g <- factor(c(rep("control", length(sel_ctrl)), rep("over_expression", length(sel_over))),
              levels = c("control", "over_expression"))
  fit <- eBayes(lmFit(x, model.matrix(~ g)))
  tt <- topTable(fit, coef = 2, number = Inf, sort.by = "none")
  tt$q <- p.adjust(tt$P.Value, "BH")
  out <- data.frame(gene = rownames(tt), logFC = tt$logFC, t = tt$t, P = tt$P.Value, q = tt$q)
  write.csv(out, sprintf("work/274589_de_%s.csv", tag), row.names = FALSE, quote = FALSE)
  list(model = ifelse(tag == "3v3", "3v3_all_six", "2v2_passing"),
       control = paste(sel_ctrl, collapse = ","), over = paste(sel_over, collapse = ","),
       genes = nrow(out), nsig = sum(out$q < 0.05),
       nup = sum(out$q < 0.05 & out$logFC > 0), ndown = sum(out$q < 0.05 & out$logFC < 0),
       minq = min(out$q), medp = median(out$P), limma = as.character(packageVersion("limma")))
}
ctrl <- libs[1:3]; over <- libs[4:6]
pc <- intersect(st$passing, ctrl); po <- intersect(st$passing, over)
cat("passing:", st$passing, "| 2v2 control:", pc, "| 2v2 over:", po, "\n")
res <- list(run(ctrl, over, "3v3"), run(pc, po, "2v2"))
write(toJSON(res, auto_unbox = TRUE, pretty = TRUE, digits = 8), "work/274589_models.json")
print(do.call(rbind, lapply(res, function(x) data.frame(model = x$model, genes = x$genes, nsig = x$nsig,
      nup = x$nup, ndown = x$ndown, minq = x$minq))))
