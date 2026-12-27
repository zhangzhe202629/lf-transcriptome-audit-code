# One-command reproduction on Windows PowerShell (analysis outputs, tables, figures, clean DOCX;
# final Word styling / PDF export is a manual Word step - see README)
# Usage:
#   .\run_all.ps1                  full run (00a -> 00c -> 01 -> ... -> 06b -> ... -> 10 -> verify)
#   .\run_all.ps1 -FiguresOnly     figures + numbers + tables + package from existing results/
#   .\run_all.ps1 -Download        fetch + SHA-256-verify the raw GEO inputs first (network)
#   .\run_all.ps1 -Search          repeat the GEO search first (network)
param([switch]$FiguresOnly, [switch]$Download, [switch]$Search)
$ErrorActionPreference = 'Stop'
$rscript = if ($env:RSCRIPT) { $env:RSCRIPT } else { 'C:\Program Files\R\R-4.2.3\bin\x64\Rscript.exe' }
$a = @()
if ($FiguresOnly) { $a += '--figures' }
if ($Download)    { $a += '--download' }
if ($Search)      { $a += '--search' }
& $rscript 'run_all.R' @a