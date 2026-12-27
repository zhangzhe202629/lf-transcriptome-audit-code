# Restore environment/renv.lock into a persistent project library (used by the r-full CI job).
# Usage: Rscript environment/restore_renv_lock.R <lockfile> <library-dir>
# RENV_REPOS_CRAN may point to a binary CRAN mirror (e.g. Posit Package Manager).
# After this script, run R with R_LIBS_USER pointing at <library-dir> so the restored versions are used.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 2) stop("usage: Rscript environment/restore_renv_lock.R <lockfile> <library-dir>")
lock <- normalizePath(args[1], mustWork = TRUE)
lib <- args[2]
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
lib <- normalizePath(lib, mustWork = TRUE)
cran <- Sys.getenv("RENV_REPOS_CRAN", unset = "https://cloud.r-project.org")
cat("restoring", lock, "\n  into", lib, "\n  CRAN", cran, "\n")
options(repos = c(CRAN = cran))
renv::restore(lockfile = lock, library = lib, prompt = FALSE, repos = c(CRAN = cran))
core <- c("limma", "fgsea", "msigdbr", "data.table", "jsonlite", "ggplot2", "patchwork",
          "ggrepel", "scales", "BiocParallel", "statmod")
bad <- core[!vapply(core, function(p) requireNamespace(p, lib.loc = lib, quietly = TRUE), logical(1))]
if (length(bad)) stop("packages not usable from restored library: ", paste(bad, collapse = ", "))
cat("RENV_LIBRARY_READY:", lib, "\n")
for (p in core) cat(sprintf("  %-14s %s\n", p, as.character(packageVersion(p, lib.loc = lib))))