# Restore environment/renv.lock into an empty temporary library and verify every recorded version.
# Usage: Rscript environment/validate_renv_lock.R [environment/renv.lock]
# Environment variable RENV_REPOS_CRAN may point to a binary CRAN mirror (CI uses Posit Package Manager).
# Exit 0 only if renv::restore succeeds, every package in the lockfile is installed at the recorded
# version, and the 11 R packages called by the pipeline load from the restored library.
args <- commandArgs(trailingOnly = TRUE)
lock <- if (length(args) >= 1) args[1] else "environment/renv.lock"
lock <- normalizePath(lock, mustWork = TRUE)
lib <- tempfile("renvlib_")
dir.create(lib)
cat("lockfile:", lock, "\ntemp library:", lib, "\n")
cran <- Sys.getenv("RENV_REPOS_CRAN", unset = "https://cloud.r-project.org")
options(repos = c(CRAN = cran))
status <- tryCatch({
  renv::restore(lockfile = lock, library = lib, prompt = FALSE, repos = c(CRAN = cran))
  0L
}, error = function(e) { cat("RESTORE ERROR:", conditionMessage(e), "\n"); 1L })
lf <- renv::lockfile_read(lock)
pk <- names(lf$Packages)
bad <- character(0)
for (p in pk) {
  want <- lf$Packages[[p]]$Version
  if (!dir.exists(file.path(lib, p))) { bad <- c(bad, paste0(p, ": missing")); next }
  got <- as.character(packageVersion(p, lib.loc = lib))
  # packageVersion() reports '1.84.0-0' as '1.84.0.0'; normalise the separator before comparing
  if (!identical(gsub("-", ".", got, fixed = TRUE), gsub("-", ".", want, fixed = TRUE))) {
    bad <- c(bad, paste0(p, ": ", got, " != ", want))
  }
}
cat("packages in lockfile:", length(pk), "| mismatches:", length(bad), "\n")
if (length(bad)) cat(paste(" ", bad), sep = "\n")
core <- c("limma", "fgsea", "msigdbr", "data.table", "jsonlite", "ggplot2", "patchwork",
          "ggrepel", "scales", "BiocParallel", "statmod")
cat("-- core packages usable from restored library --\n")
for (p in core) {
  ok <- suppressPackageStartupMessages(requireNamespace(p, lib.loc = lib, quietly = TRUE))
  cat(sprintf("  %-14s %-10s %s\n", p, if (ok) as.character(packageVersion(p, lib.loc = lib)) else "-",
              if (ok) "OK" else "FAIL"))
  if (!ok) status <- 1L
}
if (length(bad)) status <- 1L
unlink(lib, recursive = TRUE)
cat("VALIDATE_RENV_LOCK:", if (status == 0L) "PASS" else "FAIL", "\n")
quit(status = status)