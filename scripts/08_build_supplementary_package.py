# -*- coding: utf-8 -*-
"""Step 08 - assemble dist/LF_Supplementary_Files (S1-S9, Table 3, Supplementary Methods, Source Data, checksums) and its zip."""
import os, sys, shutil, gzip, zipfile, hashlib, csv, json, io
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WB = ROOT
HERE = os.path.join(ROOT, 'scripts')
os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
PKG = os.path.join(ROOT, 'dist', 'LF_Supplementary_Files')
SUPP = os.path.join(ROOT, 'work', 'supp')
VERSION = 'v6'  # single source of the package version string

if os.path.exists(PKG):
    shutil.rmtree(PKG)
os.makedirs(os.path.join(PKG, 'Tables'))
os.makedirs(os.path.join(PKG, 'Source_Data'))

def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

manifest = []  # (file, rows, bytes, md5)

def add_file(path, arc, rows=''):
    dst = os.path.join(PKG, arc)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(path, dst)
    manifest.append((arc.replace('\\', '/'), rows, os.path.getsize(dst), md5(dst)))

def add_df(df, arc):
    dst = os.path.join(PKG, arc)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    df.to_csv(dst, index=False, encoding='utf-8-sig')
    manifest.append((arc.replace('\\', '/'), len(df), os.path.getsize(dst), md5(dst)))

def add_gz_csv(src, arc, nrows):
    dst = os.path.join(PKG, arc)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, 'rb') as fi, gzip.open(dst, 'wb', compresslevel=9) as fo:
        shutil.copyfileobj(fi, fo)
    manifest.append((arc.replace('\\', '/'), nrows, os.path.getsize(dst), md5(dst)))

T = 'Tables/'

# ---------------- S1: search log with search dates ----------------
s1 = pd.read_csv(os.path.join(SUPP, 'S1_search_log.csv'))
s1.insert(1, 'Search_date', '2026-12-26')
s1['Repeat_search_date'] = '2026-12-27 (same ten records)'
s1['Query'] = '("ligamentum flavum"[All Fields]) AND gse[ETYP]'
add_df(s1, T + 'Table_S1_GEO_search_log.csv')

# ---------------- S2: sample-level metadata ----------------
s2a = pd.read_csv(os.path.join(SUPP, 'S2a_GSE113212_samples.csv'))
s2a['donor_code'] = ['L1 (20 y)', 'L2 (20 y)', 'L3 (24 y)', 'L4 (19 y)', 'S1 (75 y)', 'S2 (83 y)', 'S3 (80 y)', 'S4 (82 y)']
add_df(s2a, T + 'Table_S2a_GSE113212_sample_metadata.csv')
s2b = pd.read_csv(os.path.join(SUPP, 'S2b_other_series_samples.csv'))
add_df(s2b, T + 'Table_S2b_other_series_sample_metadata.csv')

# ---------------- S3: full limma result ----------------
limma = pd.read_csv(os.path.join(WB, 'results', 'limma_full.csv'))
assert len(limma) == 16616 and int((limma.q < 0.05).sum()) == 527, len(limma)
add_df(limma, T + 'Table_S3_limma_full_16616_genes.csv')

# ---------------- S4: sensitivity ----------------
loo = pd.read_csv(os.path.join(WB, 'results', 'loo_summary.csv'))
loo.insert(1, 'donor_code', [x.split('_')[0] for x in loo['donor_removed']])
add_df(loo, T + 'Table_S4a_LOO_summary.csv')
n_loo = sum(1 for _ in open(os.path.join(WB, 'results', 'loo_per_gene.csv'), encoding='utf-8')) - 1
add_gz_csv(os.path.join(WB, 'results', 'loo_per_gene.csv'), T + 'Table_S4b_LOO_per_gene.csv.gz', n_loo)
parts = pd.read_csv(os.path.join(WB, 'results', 'partitions.csv'))
add_df(parts, T + 'Table_S4c_partition_enumeration_35.csv')
gp = pd.read_csv(os.path.join(WB, 'results', 'gene_partition_p.csv'))
gp['reaches_minimum_1_of_35'] = (gp['n_ge'] >= 35).astype(int)
add_gz_csv(os.path.join(WB, 'results', 'gene_partition_p.csv'), T + 'Table_S4d_gene_partition_probability.csv.gz', len(gp))
jk_n = sum(1 for _ in open(os.path.join(WB, 'results', 'jackknife_per_gene.csv'), encoding='utf-8')) - 1
add_gz_csv(os.path.join(WB, 'results', 'jackknife_per_gene.csv'), T + 'Table_S4e_jackknife_per_gene.csv.gz', jk_n)
# S4 summary
n_obs = int(parts.loc[parts.is_observed == True, 'n_sig'].iloc[0])
vc = parts['n_sig'].value_counts().to_dict()
s4s = pd.DataFrame([
    ['partitions enumerated (unordered)', 35, 'Table_S4c'],
    ['labelled partitions (identical to unordered pairs)', 70, 'Methods 2.4'],
    ['partitions with 0 genes at q<0.05', int(vc.get(0, 0)), 'Table_S4c'],
    ['partitions with 1 gene at q<0.05', int(vc.get(1, 0)), 'Table_S4c'],
    ['observed partition genes at q<0.05', n_obs, 'Table_S4c'],
    ['genes reaching the minimum raw partition probability 1/35', int((gp['n_ge'] >= 35).sum()), 'Table_S4d'],
    ['genes in universe', 16616, 'Table_S3'],
], columns=['quantity', 'value', 'source'])
add_df(s4s, T + 'Table_S4f_partition_summary.csv')

# ---------------- S5: Hallmark ----------------
gsea = pd.read_csv(os.path.join(WB, 'results', 'gsea_hallmark_all50.csv'))
assert len(gsea) == 50 and gsea.pathway.nunique() == 50
gsea = gsea.sort_values('padj')
add_df(gsea, T + 'Table_S5a_gsea_hallmark_all50.csv')
add_df(pd.read_csv(os.path.join(WB, 'results', 'hallmark_genesets_used.csv')), T + 'Table_S5b_hallmark_genesets_used_MD5_84ca5492.csv')
hm = pd.DataFrame([['hallmark_genesets_used.csv MD5', md5(os.path.join(WB, 'results', 'hallmark_genesets_used.csv'))],
                   ['number of Hallmark sets reported', 50],
                   ['sets with NES>0', int((gsea.NES > 0).sum())],
                   ['sets with NES<0', int((gsea.NES < 0).sum())],
                   ['sets with padj<0.05', int((gsea.padj < 0.05).sum())],
                   ['top-20 positive-NES sets with padj<0.05', int((gsea[gsea.NES > 0].sort_values('NES', ascending=False).head(20).padj < 0.05).sum())],
                   ], columns=['item', 'value'])
add_df(hm, T + 'Table_S5c_gsea_summary.csv')

# ---------------- S6: orthology ----------------
s6 = pd.read_csv(os.path.join(SUPP, 'S6_orthology_concordance.csv'))
s6b = pd.read_csv(os.path.join(SUPP, 'S6b_strict_pairs.csv'))
assert len(s6b) == 8864
add_df(s6, T + 'Table_S6a_orthology_concordance.csv')
add_df(s6b, T + 'Table_S6b_strict_one2one_pairs.csv')

# ---------------- S7: GSE274589 ----------------
add_file(os.path.join(SUPP, 'S7a_GSE274589_library_QC.csv'), T + 'Table_S7a_GSE274589_library_QC.csv', 6)
add_file(os.path.join(SUPP, 'S7b_GSE274589_models.csv'), T + 'Table_S7b_GSE274589_DExpression_models.csv', 2)
q = json.load(open(os.path.join(WB, 'work', 'qc274589.json'), encoding='utf-8'))
conc = pd.DataFrame(q['concordance'])
conc.to_csv(os.path.join(PKG, T, 'Table_S7c_GSE274589_concordance.csv'), index=False)
manifest.append((T + 'Table_S7c_GSE274589_concordance.csv', len(conc), os.path.getsize(os.path.join(PKG, T, 'Table_S7c_GSE274589_concordance.csv')), md5(os.path.join(PKG, T, 'Table_S7c_GSE274589_concordance.csv'))))
g7d = os.path.join(SUPP, 'S7d_GSE274589_gene_level.csv.gz')
if os.path.exists(g7d):
    add_file(g7d, T + 'Table_S7d_GSE274589_gene_level.csv.gz', '')
# S7 pipeline description
s7p = pd.DataFrame([
    ['input', 'gene-level FPKM per library, summed from the deposited exon-level table per gene_id (GSM8453278-GSM8453283; T01-T06); no re-quantification from reads'],
    ['file formats', 'T01, T03, T04, T05: UTF-16LE tab-delimited text with .xls extension (complete exon tables, 229,225 rows, 61,089 genes); T02, T06: BIFF8 binary .xls truncated at 65,536 rows (65,535 data rows; 17,494 genes)'],
    ['gene identifier', 'Ensembl gene ID in the deposited table; symbol from the deposited annotation; symbols converted to dates by Excel (15 cases) recovered; unannotated kept as gene ID'],
    ['matrix construction', 'union of gene IDs across the six libraries; a gene absent from a library scored as 0 (FPKM)'],
    ['expression filter', 'FPKM >= 0.1 in at least 2 of the 4 complete libraries (T01, T03, T04, T05) -> 24,910 gene IDs'],
    ['symbol collapse', 'one row per symbol, keeping the gene ID with the highest mean FPKM in the passing libraries (1,582 duplicated symbols dropped)'],
    ['genes in matrix', '23,328'],
    ['transformation', 'log2(FPKM + 1)'],
    ['between-array normalisation', 'none (deposited FPKM used as provided)'],
    ['model', 'limma lmFit(~ group), eBayes, BH; 3v3 = T01,T02,T03 vs T04,T05,T06; 2v2 = T01,T03 vs T04,T05'],
    ['within-model filter', 'rowSums(FPKM >= 0.1) >= 2 within the model libraries; all 23,328 genes pass in both models because both use only complete libraries'],
    ['why 23,328 despite 17,494 genes in T02/T06', 'T02 and T06 are truncated; missing genes are filled with 0 for those libraries but the >= 0.1 in >= 2 complete libraries rule is met through the four complete libraries'],
    ['result', 'no gene at q < 0.05 in either model (min q 0.999993 and 0.388)'],
], columns=['step', 'detail'])
add_df(s7p, T + 'Table_S7e_GSE274589_pipeline_steps.csv')

# ---------------- S8 ----------------
add_file(os.path.join(SUPP, 'S8a_GSE289694_inventory.csv'), T + 'Table_S8a_GSE289694_inventory_57_libraries.csv', 57)
add_file(os.path.join(SUPP, 'S8b_GSE289693_inventory.csv'), T + 'Table_S8b_GSE289693_inventory_26_entries.csv', 26)

# ---------------- S9: number map (v4 map + v5 additions) ----------------
s9 = pd.read_csv(os.path.join(SUPP, 'S9_number_map.csv'))
extra = pd.DataFrame([
    ['Partitions with 0 / 1 genes at q<0.05 among the 34 non-observed partitions', '33 / 1', 'Abstract, Key points 3, Figure 2C, 3.4', 'Table_S4c_partition_enumeration_35.csv', 'work/pipeline_limma.R step 5'],
    ['Donor codes and ages', 'L1 20, L2 20, L3 24, L4 19 (GSM3100386-389); S1 75, S2 83, S3 80, S4 82 (GSM3100390-393)', '3.2, Figure 2B, Table S2a', 'Table_S2a_GSE113212_sample_metadata.csv', 'work/pipeline_limma.R step 0'],
    ['LOO after removing L2 (20 y) / S3 (80 y) / S4 (82 y)', '0 / 0 / 601', '3.4, Figure 2B', 'Table_S4a_LOO_summary.csv', 'work/pipeline_limma.R step 4'],
    ['Probe-filter scan (no filter, k=1..8)', 'genes 22,231/19,032/17,626/17,077/16,616/16,166/15,693/15,182/14,531; DEG 100/268/436/484/527/531/589/557/610', 'Supplementary Methods S2.3', 'Table_SM2_probe_filter_scan.csv', 'work/probe_scan.R'],
    ['Old-version universe 18,243 symbols / 674 genes', 'superseded; 621 XLOC labels in archived output', 'Supplementary Methods S2.3', 'not reproduced by the frozen pipeline', 'archived output (v2)'],
    ['GSE274589 genes tested in both models', '23,328', '3.7, Table S7b', 'Table_S7b_GSE274589_DExpression_models.csv', 'work/qc_274589_de.R'],
    ['Hallmark top-20 positive NES with FDR<0.05', '18 of 20', '3.3, Figure 4', 'Table_S5a_gsea_hallmark_all50.csv', 'work/figures.R'],
    ['GEO search repeat', '2026-12-27, same ten records', '2.1, 2.7, 1', 'Table_S1_GEO_search_log.csv', 'NCBI E-utilities esearch gds'],
], columns=s9.columns)
s9v5 = pd.concat([s9, extra], ignore_index=True)
_remap = [
    ('work/pipeline_limma.R', 'scripts/01_pipeline_limma.R'),
    ('work/figures.R', 'scripts/02_figures.R'),
    ('work/probe_filter_scan.R', 'scripts/05_probe_filter_scan.R'),
    ('work/probe_scan.R', 'scripts/05_probe_filter_scan.R'),
    ('work/rabbit_analysis.py', 'scripts/03_rabbit_orthology.py'),
    ('work/qc_274589.py', 'scripts/04_gse274589_qc.py'),
    ('work/qc_274589_de.R', 'scripts/04_qc_274589_de.R'),
    ('work/build_supp.py', 'scripts/00c_inventory_tables.py'),
    ('work/sra_meta.py', 'scripts/00c_inventory_tables.py'),
    ('work/make_numbers.py', 'scripts/06_make_numbers.py'),
]
for _c in ['Script / step', 'Source file']:
    if _c in s9v5.columns:
        for _a, _b in _remap:
            s9v5[_c] = s9v5[_c].astype(str).str.replace(_a, _b, regex=False)
add_df(s9v5, T + 'Table_S9_number_map.csv')

# Table 3 audit checklist (main-text Table 3 as a separate CSV)
t3 = os.path.join(ROOT, 'work', 'supp', 'Table_3_audit_checklist.csv')
if os.path.exists(t3):
    add_file(t3, T + 'Table_3_audit_checklist.csv', 8)

# probe filter scan copy
add_file(os.path.join(WB, 'results', 'probe_filter_scan.csv'), T + 'Table_SM2_probe_filter_scan.csv', 18)

# ---------------- Source data ----------------
sd = os.path.join(WB, 'work', 'figs', 'source_data')
for f in sorted(os.listdir(sd)):
    add_file(os.path.join(sd, f), 'Source_Data/' + f, '')

# ---------------- Supplementary Methods DOCX ----------------
import importlib.util
_spec = importlib.util.spec_from_file_location('supp_methods', os.path.join(HERE, '08b_build_supplementary_methods.py'))
_mod = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_mod)
_mod.build(os.path.join(PKG, 'Supplementary-Methods.docx'))
manifest.append(('Supplementary-Methods.docx', '', os.path.getsize(os.path.join(PKG, 'Supplementary-Methods.docx')), md5(os.path.join(PKG, 'Supplementary-Methods.docx'))))

# README
readme = f"""Supplementary Files - Public ligamentum flavum transcriptomes re-examined ({VERSION})
Prepared 27 December 2026

Contents
  Supplementary-Methods.docx / .pdf   Full methodological detail (search, preprocessing, universe reconciliation,
                                       limma, sensitivity, GSEA, rabbit mapping, GSE274589 FPKM pipeline, software)
  Tables/Table_S1..S9                 Supplementary Tables cited in the manuscript
  Source_Data/                        Values plotted in Figure 1-5 (one CSV per panel; Fig1 = search log)
  MANIFEST.csv                        File, rows, bytes, MD5
  checksums.md5                       MD5 checksums of every file listed in MANIFEST.csv
  checksums.sha256                    SHA-256 checksums of every file listed in MANIFEST.csv

Table key
  S1   GEO search log (query, dates, inclusion decision)
  S2a  GSE113212 sample-level metadata with donor codes L1-L4, S1-S4 (age, sex, GSM)
  S2b  Sample-level metadata for the other seven series (GSM, SRA experiment, spots)
  S3   Full limma result, 16,616 genes (gene, logFC, AveExpr, t, P.Value, q, B, sig)
  S4a  Leave-one-donor-out summary (8 models)
  S4b  Leave-one-donor-out per-gene results (gzip CSV; 8 x 16,616 rows)
  S4c  All 35 unordered 4-vs-4 partitions with n_sig and observed flag
  S4d  Exact per-gene partition probability (n_ge/35; minimum 1/35)
  S4e  Jackknife range of logFC and t per gene (gzip CSV)
  S4f  Partition summary counts (33 x 0 genes, 1 x 1 gene, observed 527)
  S5a  All 50 Hallmark sets: NES, nominal P, FDR, size, leading edge
  S5b  Exact Hallmark gene-set table used (MD5 84ca54921d52b4f68b4d3b124d83a8e4)
  S5c  GSEA summary counts
  S6a  Human-rabbit orthology concordance table
  S6b  Strict one-to-one pairs with finite rabbit logFC (8,864 rows)
  S7a  GSE274589 per-library QC (file format, truncation, genes, FPKM thresholds, SRA spots)
  S7b  GSE274589 limma models (3v3, 2v2)
  S7c  GSE274589 vs GSE113212 concordance
  S7d  GSE274589 gene-level limma output (gzip CSV)
  S7e  GSE274589 FPKM-to-limma pipeline steps
  S8a  GSE289694 inventory, 57 libraries
  S8b  GSE289693 inventory, 26 run-level entries
  S9   Map of every manuscript number to its source file and script step
  SM2  Probe-filter scan supporting the universe reconciliation (peaks -> frozen 16,616 symbols)
"""
open(os.path.join(PKG, 'README.txt'), 'w', encoding='utf-8').write(readme)

mf = pd.DataFrame(manifest, columns=['file', 'rows', 'bytes', 'md5'])
mf.to_csv(os.path.join(PKG, 'MANIFEST.csv'), index=False)
with open(os.path.join(PKG, 'checksums.md5'), 'w', encoding='utf-8') as f:
    for _, r in mf.iterrows():
        f.write(f"{r['md5']}  {r['file']}\n")
with open(os.path.join(PKG, 'checksums.sha256'), 'w', encoding='utf-8') as f:
    for r in manifest:
        f.write(f"{sha256(os.path.join(PKG, r[0]))}  {r[0]}\n")

# ---------------- zip ----------------
zip_path = os.path.join(ROOT, 'dist', 'Supplementary_Files.zip')
if os.path.exists(zip_path):
    os.remove(zip_path)
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for base, _, files in os.walk(PKG):
        for fn in sorted(files):
            full = os.path.join(base, fn)
            arc = os.path.join('Supplementary_Files', os.path.relpath(full, PKG)).replace('\\', '/')
            z.write(full, arc)
print('zipped', zip_path, os.path.getsize(zip_path), 'bytes;', len(mf), 'files')
print(mf[['file', 'rows', 'bytes']].to_string(index=False))