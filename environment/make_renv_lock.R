# Build environment/renv.lock from the R library actually used for the v6 build.
# Run from the repository root:  Rscript environment/make_renv_lock.R
# Then validate the lockfile in an empty library:  Rscript environment/validate_renv_lock.R
# (We use lockfile_create() rather than renv::snapshot() because the shared library also holds
#  unrelated GitHub-installed packages, which snapshot() refuses; only the 11 pipeline packages
#  and their dependency closure are recorded.)
pk <- c("limma", "fgsea", "msigdbr", "data.table", "jsonlite", "ggplot2",
        "patchwork", "ggrepel", "scales", "BiocParallel", "statmod")
ip <- installed.packages()
deps <- tools::package_dependencies(pk, db = ip, recursive = TRUE)
allpk <- sort(unique(c(pk, unlist(deps, use.names = FALSE))))
allpk <- intersect(allpk, rownames(ip))
cat("packages to lock:", length(allpk), "\n")
lf <- renv::lockfile_create(packages = allpk, libpaths = .libPaths(), project = getwd(), force = TRUE)
# lockfile_create() leaves the CRAN URL as the placeholder "@CRAN@"; write the real URL so that
# renv::restore() works without extra options.
lf$R$Repositories <- list(CRAN = "https://cloud.r-project.org")
renv::lockfile_write(lf, file = "environment/renv.lock")
cat("written environment/renv.lock (", length(lf$Packages), "packages; R ",
    lf$R$Version, "; Bioconductor ", lf$Bioconductor$Version, ")\n", sep = "")