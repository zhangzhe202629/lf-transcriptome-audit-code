# =====================================================================
# v5 figures: Figure 1 (rebuilt, no label/legend overlap) and Figure 2
# (title aligned with body text; unique donor labels for the two 20-y donors)
# Working directory: repository root (reads results/, work/supp/)
# =====================================================================
suppressPackageStartupMessages({
  library(data.table); library(ggplot2); library(patchwork); library(scales)
})
outdir <- file.path("work", "figs"); dir.create(outdir, showWarnings = FALSE, recursive = TRUE)
dir.create(outdir, showWarnings = FALSE, recursive = TRUE)
teal <- "#1F6F78"; orange <- "#C0632B"; red <- "#B03A2E"; blue <- "#2E6DA4"; grey <- "#9E9E9E"

## ---------------- Figure 1 ----------------
s1 <- fread("work/figs/source_data/Fig1_search_log.csv")
s1 <- s1[Included == "Included"]
s1[, label := c(
  GSE289694 = "GSE289694 human/mouse\nsorted stem-cell RNA-seq",
  GSE206560 = "GSE206560 human LF\nm6A-circRNA IP/input",
  GSE271018 = "GSE271018 human spinal\nligament scRNA-seq",
  GSE205215 = "GSE205215 rabbit LF\nlong-term load",
  GSE113212 = "GSE113212 human LF\nbulk array",
  GSE274589 = "GSE274589 human LF cells\nin vitro RNA-seq",
  GSE204798 = "GSE204798 rabbit LF\nshort-term load",
  GSE267819 = "GSE267819 human LF\nscRNA-seq",
  GSE294458 = "GSE294458 human LF\nscRNA-seq")[GEO_series]]
s1[, role := c(
  GSE113212 = "GSE113212 (sensitivity audit)",
  GSE271018 = "limited contrast possible",
  GSE205215 = "limited contrast possible",
  GSE274589 = "no direct donor-level LFH contrast",
  GSE206560 = "no direct donor-level LFH contrast",
  GSE204798 = "no direct donor-level LFH contrast",
  GSE267819 = "no direct donor-level LFH contrast",
  GSE294458 = "no direct donor-level LFH contrast",
  GSE289694 = "no direct donor-level LFH contrast")[GEO_series]]
s1[, role := factor(role, levels = c("limited contrast possible", "GSE113212 (sensitivity audit)",
                                      "no direct donor-level LFH contrast"))]
s1[, label := factor(label, levels = rev(label))]
s1[, GEO_entries := as.integer(GEO_entries)]

p1 <- ggplot(s1, aes(GEO_entries, label, fill = role)) +
  geom_col(width = 0.68) +
  geom_text(aes(label = GEO_entries), hjust = -0.25, size = 3.1) +
  scale_fill_manual(values = c("limited contrast possible" = teal,
                               "GSE113212 (sensitivity audit)" = orange,
                               "no direct donor-level LFH contrast" = grey),
                    name = NULL, drop = FALSE) +
  scale_x_continuous(limits = c(0, 65), breaks = seq(0, 60, 10),
                     expand = expansion(mult = c(0, 0.02))) +
  labs(x = "number of GEO entries (libraries or arrays), not independent donors", y = NULL,
       title = "GEO transcriptomic entries: library counts are not independent-donor counts") +
  theme_classic(base_size = 10) +
  theme(panel.grid.major.x = element_line(colour = "#E6E6E6", linewidth = 0.3),
        axis.text.y = element_text(size = 8.6, lineheight = 0.95),
        axis.title.x = element_text(size = 8.8, margin = margin(t = 6)),
        legend.position = "bottom", legend.direction = "horizontal",
        legend.text = element_text(size = 7.8),
        legend.key.size = unit(0.32, "cm"),
        legend.margin = margin(t = 4, b = 4),
        legend.spacing.x = unit(0.25, "cm"),
        plot.title = element_text(size = 11, face = "bold", hjust = 0.5),
        plot.margin = margin(10, 14, 8, 8))
ggsave(file.path(outdir, "Figure1.png"), p1, width = 9.0, height = 5.6, dpi = 220, bg = "white")

## ---------------- Figure 2 ----------------
full <- fread("results/limma_full.csv")
loo  <- fread("results/loo_summary.csv")
parts <- fread("results/partitions.csv")
n_sig_full <- sum(full$q < 0.05)

samples <- data.table(
  donor = c("L1_20a","L2_20b","L3_24","L4_19","S1_75","S2_83","S3_80","S4_82"),
  age = c(20,20,24,19,75,83,80,82),
  group = c(rep("young LDH",4), rep("elderly LSS",4))
)
samples[, group := factor(group, levels = c("young LDH","elderly LSS"))]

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

loo[, did := sub("_.*", "", donor_removed)]
loo[, lab := paste0(did, "\n", age_removed, " y")]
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
  labs(x = "donor removed (L1\u2013L4 LDH; S1\u2013S4 LSS; age, years)",
       y = "genes at q < 0.05",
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
  plot_annotation(
    title = "GSE113212: a 4-vs-4 bulk comparison sensitive to donor removal and group composition",
    theme = theme(plot.title = element_text(size = 10, face = "bold", hjust = 0.5)))
ggsave(file.path(outdir, "Figure2.png"), fig2, width = 1500/150, height = 640/150, dpi = 150, bg = "white")
message("v5 figures 1-2 written to ", outdir)