# Writes environment/R_package_versions.csv from the installed library (R 4.2.3)
pk <- c("limma","fgsea","msigdbr","data.table","jsonlite","ggplot2","patchwork","ggrepel",
        "BiocParallel","BiocManager","matrixStats","statmod","jsonlite","lattice")
ip <- installed.packages()[, c("Package","Version")]
out <- ip[ip[, "Package"] %in% pk, , drop = FALSE]
out <- out[order(out[, "Package"]), , drop = FALSE]
dir.create("environment", showWarnings = FALSE)
write.csv(out, "environment/R_package_versions.csv", row.names = FALSE, quote = FALSE)
cat("wrote environment/R_package_versions.csv with", nrow(out), "packages\n")
cat("R version:", R.version.string, "\n")
