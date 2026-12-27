suppressPackageStartupMessages({library(data.table); library(limma)})
samples <- c("GSM3100386","GSM3100387","GSM3100388","GSM3100389","GSM3100390","GSM3100391","GSM3100392","GSM3100393")
read_fe <- function(path){
  con <- gzfile(path, "rt"); ln <- readLines(con, warn = FALSE); close(con)
  i0 <- grep("^FEATURES\t", ln)[1]
  txt <- paste(c(ln[i0], ln[(i0 + 1):length(ln)]), collapse = "\n")
  dt <- fread(text = txt, sep = "\t", header = TRUE, quote = "", fill = TRUE, showProgress = FALSE)
  dat <- dt[get(names(dt)[1]) == "DATA"]
  keep <- c("FeatureNum","ControlType","ProbeName","gProcessedSignal","gIsPosAndSignif","gIsWellAboveBG")
  out <- dat[, ..keep]
  out[, gProcessedSignal := as.numeric(gProcessedSignal)]
  out[, gIsWellAboveBG := as.integer(gIsWellAboveBG)]
  out[, gIsPosAndSignif := as.integer(gIsPosAndSignif)]
  out
}
probes <- sort(unique(trimws(readLines("data/GSE113212_probe_ids.txt"))))
sig <- matrix(NA_real_, nrow=length(probes), ncol=8, dimnames=list(probes, samples))
well <- matrix(0L, nrow=length(probes), ncol=8, dimnames=list(probes, samples))
poss <- matrix(0L, nrow=length(probes), ncol=8, dimnames=list(probes, samples))
for (g in samples){
  d <- read_fe(file.path("data", paste0(g, ".txt.gz")))
  d <- d[!duplicated(ProbeName)]
  idx <- match(probes, d$ProbeName)
  sig[,g] <- d$gProcessedSignal[idx]
  well[,g] <- d$gIsWellAboveBG[idx]; well[is.na(well[,g]), g] <- 0L
  poss[,g] <- d$gIsPosAndSignif[idx]; poss[is.na(poss[,g]), g] <- 0L
  message("read ", g)
}
saveRDS(list(sig=sig, well=well, poss=poss), "results/probe_matrices.rds")
cat("probes with any NA signal:", sum(rowSums(is.na(sig))>0), "\n")
ann <- fread("data/GPL17077_annot.tsv", sep="\t", header=TRUE)
ann <- ann[ProbeName %in% probes & !is.na(Symbol) & Symbol != ""]
cat("annotated probes:", nrow(ann), "\n")
genes <- c("LDH","LDH","LDH","LDH","LSS","LSS","LSS","LSS")
for (k in 1:8){
  kp <- rowSums(well >= 1) >= k
  m <- sig[kp, , drop=FALSE]
  if (any(rowSums(is.na(m))>0)) next
  em <- normalizeBetweenArrays(log2(m), method="quantile")
  dt <- data.table(ProbeName=rownames(em), mean_expr=rowMeans(em), em)
  dt <- merge(dt, ann[, .(ProbeName, Symbol)], by="ProbeName")
  setorder(dt, Symbol, -mean_expr, ProbeName)
  eg <- dt[!duplicated(Symbol)]
  mat <- as.matrix(eg[, samples, with=FALSE]); rownames(mat) <- eg$Symbol
  fit <- eBayes(lmFit(mat, model.matrix(~factor(genes))))
  tt <- topTable(fit, coef=2, number=Inf, sort.by="none")
  q <- p.adjust(tt$P.Value, "BH")
  cat(sprintf("k=%d  probes=%d  genes=%d  sig=%d  up=%d  down=%d\n", k, nrow(m), nrow(mat), sum(q<0.05), sum(q<0.05 & tt$logFC>0), sum(q<0.05 & tt$logFC<0)))
}
# also: IsPosAndSignif >= k
for (k in 1:8){
  kp <- rowSums(poss >= 1) >= k
  m <- sig[kp, , drop=FALSE]
  if (any(rowSums(is.na(m))>0)) next
  em <- normalizeBetweenArrays(log2(m), method="quantile")
  dt <- data.table(ProbeName=rownames(em), mean_expr=rowMeans(em), em)
  dt <- merge(dt, ann[, .(ProbeName, Symbol)], by="ProbeName")
  setorder(dt, Symbol, -mean_expr, ProbeName)
  eg <- dt[!duplicated(Symbol)]
  mat <- as.matrix(eg[, samples, with=FALSE]); rownames(mat) <- eg$Symbol
  fit <- eBayes(lmFit(mat, model.matrix(~factor(genes))))
  tt <- topTable(fit, coef=2, number=Inf, sort.by="none")
  q <- p.adjust(tt$P.Value, "BH")
  cat(sprintf("POS k=%d  probes=%d  genes=%d  sig=%d  up=%d  down=%d\n", k, nrow(m), nrow(mat), sum(q<0.05), sum(q<0.05 & tt$logFC>0), sum(q<0.05 & tt$logFC<0)))
}
