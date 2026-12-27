# =====================================================================
# Figure 2, 3, 4 regeneration from results/ (single R pipeline)
# =====================================================================
suppressPackageStartupMessages({
  library(data.table); library(ggplot2); library(patchwork); library(scales); library(ggrepel)
})
dir.create("work/figs", showWarnings = FALSE)
teal <- "#1F6F78"; orange <- "#C0632B"; red <- "#B03A2E"; blue <- "#2E6DA4"; grey <- "#9E9E9E"

full <- fread("results/limma_full.csv")
loo  <- fread("results/loo_summary.csv")
parts <- fread("results/partitions.csv")
gsea <- fread("results/gsea_hallmark_all50.csv")

## ---------- Figure 2 ----------
samples <- data.table(
  donor = c("L1_20a","L2_20b","L3_24","L4_19","S1_75","S2_83","S3_80","S4_82"),
  age = c(20,20,24,19,75,83,80,82),
  group = c(rep("young LDH",4), rep("elderly LSS",4))
)
samples[, group := factor(group, levels = c("young LDH","elderly LSS"))]
n_sig_full <- sum(full$q < 0.05)

pA <- ggplot(samples, aes(as.numeric(group), age, colour = group)) +
  geom_segment(data = samples[, .(m = mean(age)), by = group],
               aes(x = as.numeric(group) - 0.24, xend = as.numeric(group) + 0.24,
                   y = m, yend = m), inherit.aes = FALSE, linetype = 2, colour = "#555555") +
  geom_point(size = 2.6) +
  annotate("text", x = 1.5, y = 47, label = "no overlap\n59-year gap\nall eight donors male",
           colour = "#A03B2B", size = 2.7, lineheight = 1.0) +
  scale_colour_manual(values = c(teal, orange), guide = "none") +
  scale_x_continuous(breaks = c(1, 2), labels = c("young LDH\n(n=4)", "elderly LSS\n(n=4)"),
                     limits = c(0.65, 2.35)) +
  scale_y_continuous(limits = c(10, 92), breaks = seq(10, 90, 10)) +
  labs(x = NULL, y = "age (years)", title = "A  Design: age and diagnosis coincide") +
  theme_bw(base_size = 8.5) + theme(panel.grid.minor = element_blank(),
                                    plot.title = element_text(size = 9, face = "bold"))

loo[, lab := paste0(sub("_.*", "", donor_removed), "\n", age_removed)]
loo[, removed := factor(lab, levels = lab)]
loo[, grp := ifelse(group_removed == "LDH", "young LDH donor removed", "elderly LSS donor removed")]

pB <- ggplot(loo, aes(removed, n_sig, fill = grp)) +
  geom_col(width = 0.7) +
  geom_hline(yintercept = n_sig_full, linetype = 2, colour = "#444444") +
  geom_text(aes(label = n_sig), vjust = -0.35, size = 2.6) +
  annotate("text", x = 0.55, y = n_sig_full + 70, hjust = 0, size = 2.6,
           label = paste0("all 8 donors: ", n_sig_full, " genes")) +
  scale_fill_manual(values = c(orange, teal), name = NULL) +
  scale_y_continuous(limits = c(0, 790), expand = expansion(mult = c(0, 0.02))) +
  labs(x = "donor removed (letter = group, number = age, y)", y = "genes at q < 0.05",
       title = "B  Leave-one-donor-out") +
  theme_bw(base_size = 8.5) +
  theme(panel.grid.minor = element_blank(), panel.grid.major.x = element_blank(),
        legend.position = "bottom", legend.direction = "vertical",
        legend.key.size = unit(0.35, "cm"), legend.margin = margin(0, 0, 0, 0),
        legend.text = element_text(size = 7.2),
        plot.title = element_text(size = 9, face = "bold"))

parts[, obs := is_observed == TRUE | is_observed == "TRUE"]
cnt <- parts[, .N, by = .(bucket = n_sig)]
obs_val <- parts[obs == TRUE]$n_sig[1]
cnt[, isobs := bucket == obs_val]
pC <- ggplot(cnt, aes(bucket, N)) +
  geom_col(data = cnt[isobs == FALSE], fill = "#8A9296", width = 14) +
  geom_col(data = cnt[isobs == TRUE], fill = "#C0504D", width = 14) +
  geom_text(data = cnt[isobs == FALSE & N > 1], aes(label = paste0(N, " of 35 partitions\nhave 0 genes")),
            vjust = -0.3, hjust = 0, size = 2.6, nudge_x = 8) +
  geom_text(data = cnt[isobs == FALSE & N == 1], aes(label = "1 partition\nhas 1 gene"),
            vjust = -0.3, hjust = 0, size = 2.6, nudge_x = 12) +
  geom_text(data = cnt[isobs == TRUE], aes(label = paste0("observed split\n", bucket, " genes")),
            vjust = -0.3, hjust = 1, size = 2.6, colour = "#A03B2B", nudge_x = -8) +
  annotate("text", x = 70, y = 8.2, hjust = 0, size = 2.6,
           label = "minimum raw partition probability = 1/35 = 0.0286") +
  scale_x_continuous(breaks = c(0, 100, 200, 300, 400, 500), limits = c(-12, 560)) +
  scale_y_continuous(limits = c(0, 40), breaks = seq(0, 35, 5)) +
  labs(x = "genes at q < 0.05 in a 4-vs-4 relabelling", y = "number of partitions (of 35)",
       title = "C  Exact label partition") +
  theme_bw(base_size = 8.5) + theme(panel.grid.minor = element_blank(),
                                    plot.title = element_text(size = 9, face = "bold"))

fig2 <- (pA | pB | pC) + plot_layout(widths = c(1.0, 1.35, 1.25)) +
  plot_annotation(title = "GSE113212: a 4-vs-4 bulk comparison whose signal depends on single donors",
                  theme = theme(plot.title = element_text(size = 10, face = "bold", hjust = 0.5)))
ggsave("work/figs/Figure2.png", fig2, width = 1500/150, height = 640/150, dpi = 150, bg = "white")

## ---------- Figure 3 volcano ----------
v <- copy(full)
v[, y := -log10(q)]
v[, cat := ifelse(q < 0.05 & logFC > 0, "higher in elderly LSS",
                  ifelse(q < 0.05 & logFC < 0, "lower in elderly LSS", "not significant"))]
v[, cat := factor(cat, levels = c("higher in elderly LSS","lower in elderly LSS","not significant"))]
lab_genes <- c("CHRM3","TGFB1","BMPR1B","COL13A1","MYADML","GABRD","AMTN","OR52E8")
lab <- v[gene %in% lab_genes]
setorder(v, -y)
set.seed(20261227)   # ggrepel label placement is stochastic without a fixed seed
p3 <- ggplot(v, aes(logFC, y, colour = cat)) +
  geom_point(size = 0.7, alpha = 0.75) +
  geom_vline(xintercept = 0, linetype = 3, colour = "#777777") +
  geom_hline(yintercept = -log10(0.05), linetype = 2, colour = "#333333") +
  geom_text_repel(data = lab, aes(label = gene), size = 3, colour = "black",
                  min.segment.length = 0, segment.size = 0.3, box.padding = 0.4, max.overlaps = 20) +
  annotate("text", x = -7.8, y = 0.74, hjust = 0, colour = red, size = 3.0,
           label = paste0("higher in elderly LSS (n=", sum(v$q < 0.05 & v$logFC > 0), ")")) +
  annotate("text", x = -7.8, y = 0.63, hjust = 0, colour = blue, size = 3.0,
           label = paste0("lower in elderly LSS (n=", sum(v$q < 0.05 & v$logFC < 0), ")")) +
  annotate("text", x = -7.8, y = 0.52, hjust = 0, colour = "#9E9E9E", size = 3.0,
           label = "not significant") +
  scale_colour_manual(values = c(red, blue, "#BDBDBD"), guide = "none") +
  labs(x = "log2 fold change, elderly LSS vs young LDH", y = expression(-log[10]~"adjusted P"),
       title = "GSE113212: 4 elderly LSS vs 4 young LDH donors (all male)") +
  theme_bw(base_size = 11) + theme(panel.grid.minor = element_blank())
ggsave("work/figs/Figure3.png", p3, width = 1188/150, height = 1057/150, dpi = 150, bg = "white")

## ---------- Figure 4 Hallmark top-20 positive NES ----------
g <- gsea[NES > 0][order(-NES)][1:20]
g[, label := gsub("_", " ", sub("^HALLMARK_", "", pathway))]
g[, label := paste0(toupper(substr(label,1,1)), tolower(substr(label,2,nchar(label))))]
g[, label := gsub("Tgf", "TGF", label)]
g[, label := gsub("Mtorc1", "mTORC1", label)]
g[, label := gsub("Il6 jak stat3", "IL6/JAK/STAT3", label)]
g[, label := gsub("Il2 stat5", "IL2/STAT5", label)]
g[, label := gsub("P53", "p53", label)]
g[, label := gsub("Kras", "KRAS", label)]
g[, label := gsub("Wnt beta catenin", "WNT/beta-catenin", label)]
g[, fdr := ifelse(padj < 0.001, "FDR < 0.001", paste0("FDR = ", sprintf("%.3f", padj)))]
g[, label := factor(label, levels = rev(label))]
p4 <- ggplot(g, aes(NES, label)) +
  geom_col(fill = teal, width = 0.72) +
  geom_text(aes(label = paste0(sprintf("%.2f", NES), " (", fdr, ")")), hjust = -0.05, size = 3) +
  scale_x_continuous(limits = c(0, max(g$NES) * 1.42), expand = expansion(mult = c(0, 0.02))) +
  labs(x = "normalised enrichment score, elderly LSS vs young LDH", y = NULL,
       title = "Hallmark gene sets, GSE113212 (4 vs 4, age and diagnosis aligned)") +
  theme_classic(base_size = 11) + theme(plot.title = element_text(hjust = 0.5))
ggsave("work/figs/Figure4.png", p4, width = 1232/150, height = 1009/150, dpi = 150, bg = "white")
message("figures 2-4 written")

## ---------- Figure 5 rabbit direction check ----------
pr <- fread("work/supp/S6b_strict_pairs.csv")
pr[, grp := ifelse(human_sig == 1 & human_logFC > 0, "higher in elderly LSS",
                   ifelse(human_sig == 1 & human_logFC < 0, "lower in elderly LSS", "not significant"))]
pr[, grp := factor(grp, levels = c("higher in elderly LSS","lower in elderly LSS","not significant"))]
cnt <- pr[, .N, by = grp]
setorder(cnt, grp)
pr[, x := as.numeric(grp)]
med <- pr[, .(m = median(rabbit_log2FC)), by = grp]
rho <- signif(cor(pr$human_logFC, pr$rabbit_log2FC, method = "spearman"), 3)
set.seed(20261227)   # deterministic jitter positions
p5a <- ggplot(pr, aes(x, rabbit_log2FC, colour = grp)) +
  geom_hline(yintercept = 0, linetype = 3, colour = "#666666") +
  geom_jitter(width = 0.22, size = 0.35, alpha = 0.55) +
  geom_errorbar(data = med, aes(x = as.numeric(grp), ymin = m, ymax = m), width = 0.32,
                inherit.aes = FALSE, colour = "black", linetype = 1, linewidth = 0.5) +
  annotate("text", x = 2, y = 9.2, size = 2.9, label = paste0("Spearman rho = ", rho, " (descriptive)")) +
  annotate("text", x = c(1, 2, 3), y = -5.6, size = 2.7,
           label = paste0(c("higher in elderly LSS","lower in elderly LSS","not significant"),
                          "\n(n=", cnt$N, ")")) +
  scale_colour_manual(values = c(red, blue, "#A8A8A8"), guide = "none") +
  scale_y_continuous(limits = c(-6.6, 10.2), breaks = seq(-4, 8, 2)) +
  labs(x = NULL, y = "rabbit log2 fold change, ISC level vs control",
       title = "A  Human GSE113212 genes in the rabbit load model") +
  theme_classic(base_size = 8.5) +
  theme(axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        plot.title = element_text(size = 9, face = "bold"))

## 5B values are derived from the same S6b table as panel A (no hard-coded percentages)
sig5 <- pr[human_sig == 1]
pct_up <- 100 * mean(sig5[human_logFC > 0]$rabbit_log2FC > 0)
pct_dn <- 100 * mean(sig5[human_logFC < 0]$rabbit_log2FC < 0)
conc <- data.table(group = factor(c("human-up genes\nhigher at ISC", "human-down genes\nlower at ISC"),
                                   levels = c("human-up genes\nhigher at ISC", "human-down genes\nlower at ISC")),
                   pct = c(pct_up, pct_dn), col = c("up", "down"))
p5b <- ggplot(conc, aes(group, pct, fill = col)) +
  geom_col(width = 0.55) +
  geom_hline(yintercept = 50, linetype = 2, colour = "#555555") +
  geom_text(aes(label = paste0(sprintf("%.1f", pct), "%")), vjust = -0.35, size = 3) +
  scale_fill_manual(values = c(up = red, down = blue), guide = "none") +
  scale_y_continuous(limits = c(0, 100), breaks = seq(0, 100, 20)) +
  labs(x = NULL, y = "direction agreement (%)", title = "B  Direction agreement") +
  theme_classic(base_size = 8.5) + theme(plot.title = element_text(size = 9, face = "bold"))

fig5 <- (p5a | p5b) + plot_layout(widths = c(1.55, 1))
ggsave("work/figs/Figure5.png", fig5, width = 1364/150, height = 582/150, dpi = 150, bg = "white")
message("figure 5 written")
