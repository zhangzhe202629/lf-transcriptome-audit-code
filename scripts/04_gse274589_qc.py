# =====================================================================
# GSE274589 per-library QC and descriptive comparison with GSE113212
# Input : data/GSE274589_RAW.tar  (6 x GSM8453278..83_T01..T06.t_data.xls.gz)
#         results/limma_full.csv
#         meta/GSE274589_sra_runs.json (SRA run accessions / spots / bases, from meta/sra_GSE274589.xml)
# Output: work/supp/S7a_GSE274589_library_QC.csv
#         work/supp/S7b_GSE274589_models.csv
#         work/supp/S7c_GSE274589_concordance.csv
#         work/supp/S7d_GSE274589_gene_level.csv.gz
#         work/qc274589.json
# Python 3.9, xlrd 2.0.1 (legacy BIFF8 .xls); limma step via Rscript qc_274589_de.R.
# =====================================================================
import os, re, gzip, json, tarfile, collections, math, subprocess, sys, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAR = os.path.join(ROOT, 'data', 'GSE274589_RAW.tar')
TMP = os.path.join(ROOT, 'work', 'tmp274')
SUPP = os.path.join(ROOT, 'work', 'supp')
os.makedirs(TMP, exist_ok=True); os.makedirs(SUPP, exist_ok=True)

LIBS = ['T01', 'T02', 'T03', 'T04', 'T05', 'T06']          # T01-T03 control, T04-T06 over_expression
GROUP = {'T01': 'control', 'T02': 'control', 'T03': 'control',
         'T04': 'over_expression', 'T05': 'over_expression', 'T06': 'over_expression'}
GSM = {'T01': 'GSM8453278', 'T02': 'GSM8453279', 'T03': 'GSM8453280',
       'T04': 'GSM8453281', 'T05': 'GSM8453282', 'T06': 'GSM8453283'}
SRR = {'T01': 'SRR30170735', 'T02': 'SRR30170734', 'T03': 'SRR30170733',
       'T04': 'SRR30170732', 'T05': 'SRR30170731', 'T06': 'SRR30170730'}
SPOTS = {'T01': 25857241, 'T02': 22006613, 'T03': 23960709,
         'T04': 23746133, 'T05': 22249239, 'T06': 23648147}
BASES = {'T01': 7757172300, 'T02': 6601983900, 'T03': 7188212700,
         'T04': 7123839900, 'T05': 6674771700, 'T06': 7094444100}

def parse_utf16_tsv(raw):
    txt = raw.decode('utf-16')
    lines = txt.splitlines()
    hdr = lines[0].split('\t')
    idx = {k: i for i, k in enumerate(hdr)}
    rows = []
    for l in lines[1:]:
        p = l.split('\t')
        if len(p) < len(hdr):
            continue
        rows.append((p[idx['gene_id']], p[idx['gene_name']], float(p[idx['cov']] or 0), float(p[idx['FPKM']] or 0)))
    return hdr, rows

def parse_biff(raw, tag):
    import xlrd
    fn = os.path.join(TMP, tag + '.xls')
    with open(fn, 'wb') as f:
        f.write(raw)
    wb = xlrd.open_workbook(fn)
    sh = wb.sheet_by_index(0)
    hdr = [str(x) for x in sh.row_values(0)]
    idx = {k: i for i, k in enumerate(hdr)}
    rows = []
    for r in range(1, sh.nrows):
        v = sh.row_values(r)
        if len(v) < len(hdr):
            continue
        rows.append((str(v[idx['gene_id']]), str(v[idx['gene_name']]), float(v[idx['cov']] or 0), float(v[idx['FPKM']] or 0)))
    return hdr, rows, sh.nrows, wb

# ---------------- 1. read members -------------------------------------
qc_rows, gene_fpkm, rows_per_lib = [], {}, {}
for lib in LIBS:
    mem = '%s_%s.t_data.xls.gz' % (GSM[lib], lib)
    with tarfile.open(TAR, 'r') as tf:
        raw = gzip.decompress(tf.extractfile(mem).read())
    magic = raw[:8]
    if magic[:4] == b'\xd0\xcf\x11\xe0':
        hdr, rows, nrows, wb = parse_biff(raw, lib)
        fshort = 'BIFF8 binary .xls (OLE2)'
        status = ('read OK; truncated at Excel row limit (65,536 rows = 65,535 data rows)'
                  if nrows >= 65536 else 'read OK; complete exon table')
    elif magic[:2] == b'\xff\xfe':
        hdr, rows = parse_utf16_tsv(raw)
        fshort = 'UTF-16LE tab-delimited text with .xls extension'
        status = 'read OK; complete exon table'
    else:
        raise RuntimeError('unknown format for ' + mem)
    rows_per_lib[lib] = len(rows)
    g = collections.defaultdict(lambda: [0.0, 0.0, ''])
    for gid, gname, cov, fpk in rows:
        a = g[gid]; a[0] += fpk; a[1] += cov
        if not a[2]: a[2] = gname
    gene_fpkm[lib] = {k: (v[2], v[0], v[1]) for k, v in g.items()}
    qc_rows.append(dict(library=lib, gsm=GSM[lib], group=GROUP[lib], file=mem, format=fshort,
                        read_status=status, exon_rows=len(rows), genes_reported=len(g),
                        genes_fpkm_ge_0_1=sum(1 for v in g.values() if v[0] >= 0.1),
                        genes_fpkm_ge_1=sum(1 for v in g.values() if v[0] >= 1.0),
                        genes_fpkm_gt_0=sum(1 for v in g.values() if v[0] > 0),
                        library_size_sum_fpkm=round(sum(v[0] for v in g.values()), 1),
                        library_size_sum_cov=round(sum(v[1] for v in g.values()), 1),
                        sra_run=SRR[lib], sra_spots=SPOTS[lib], sra_bases=BASES[lib],
                        sra_layout='single-end (one *_1.fq.gz per run)',
                        mapping_rate='not reported in the deposited files; not recomputable without raw reads'))
    print(lib, fshort, len(rows), len(g), qc_rows[-1]['genes_fpkm_ge_0_1'], qc_rows[-1]['genes_fpkm_ge_1'])

# pre-specified pass criterion: complete exon table AND >= 12,000 genes at FPKM >= 0.1
for r in qc_rows:
    r['qc_pass'] = ('truncated' not in r['read_status']) and r['genes_fpkm_ge_0_1'] >= 12000
    r['qc_criterion'] = 'pass = complete exon table AND >=12,000 genes at FPKM >= 0.1'
passing = [r['library'] for r in qc_rows if r['qc_pass']]
failing = [r['library'] for r in qc_rows if not r['qc_pass']]
print('pass', passing, 'fail', failing)

# ---------------- 2. gene matrix --------------------------------------
all_ids = sorted(set().union(*[set(gene_fpkm[l].keys()) for l in LIBS]))
sym = {}
for gid in all_ids:
    names = [gene_fpkm[l][gid][0] for l in LIBS if gid in gene_fpkm[l]]
    names = [n for n in names if n]
    sym[gid] = collections.Counter(names).most_common(1)[0][0] if names else gid
M = {l: {} for l in LIBS}
for l in LIBS:
    for gid, (s, fpk, cov) in gene_fpkm[l].items():
        M[l][gid] = fpk

# expressed set: FPKM >= 0.1 in at least 2 of the passing libraries
MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
DATE_RE = re.compile(r'^(\d{1,2})-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)$')
n_date_fixed = 0
for gid in all_ids:
    s = sym[gid]
    if s in ('', '.', 'NA'):
        sym[gid] = gid                       # unannotated gene_name: keep unique identifier
    else:
        m = DATE_RE.match(s)
        if m:                                # Excel-converted symbols such as "1-Dec" -> DEC1
            sym[gid] = m.group(2).upper() + m.group(1); n_date_fixed += 1
print('symbols recovered from Excel date conversion:', n_date_fixed)

# expressed set: FPKM >= 0.1 in at least 2 of the passing libraries
expr_ids = [gid for gid in all_ids if sum(1 for l in passing if M[l].get(gid, 0) >= 0.1) >= 2]
print('expressed genes (>=0.1 in >=2 passing libraries):', len(expr_ids))

# one row per symbol: keep the gene_id with the highest mean FPKM in passing libraries
best = {}
for gid in expr_ids:
    k = sym[gid].upper(); mn = sum(M[l].get(gid, 0.0) for l in passing) / len(passing)
    if k not in best or mn > best[k][1]:
        best[k] = (gid, mn)
keep_ids = set(g for g, _ in best.values())
n_dup_drop = len(expr_ids) - len(keep_ids)
expr_ids = [g for g in expr_ids if g in keep_ids]
print('genes after symbol collapse:', len(expr_ids), '(dropped', n_dup_drop, 'duplicated symbols)')

mpath = os.path.join(ROOT, 'work', '274589_gene_fpkm.csv')
with open(mpath, 'w', encoding='utf-8', newline='') as f:
    f.write('gene_id,symbol,%s\n' % ','.join(LIBS))
    for gid in expr_ids:
        f.write('%s,%s,%s\n' % (gid, sym[gid], ','.join('%.4f' % M[l].get(gid, 0.0) for l in LIBS)))

json.dump(dict(passing=passing, failing=failing, n_expr=len(expr_ids), n_dup_drop=n_dup_drop,
               n_date_fixed=n_date_fixed), open(os.path.join(ROOT, 'work', 'qc274589_stage1.json'), 'w'))

# ---------------- 3. limma in R ---------------------------------------
rscript = os.environ.get('RSCRIPT') or shutil.which('Rscript') or r'C:\Program Files\R\R-4.2.3\bin\x64\Rscript.exe'
here = os.path.dirname(os.path.abspath(__file__))
rfile = next(os.path.join(here, c) for c in ('04_qc_274589_de.R', 'qc_274589_de.R') if os.path.exists(os.path.join(here, c)))
r = subprocess.run([rscript, rfile], cwd=ROOT, capture_output=True, text=True)
print(r.stdout[-2000:]); print(r.stderr[-2000:])
if r.returncode != 0:
    sys.exit('R DE step failed')

# ---------------- 4. concordance with GSE113212 -----------------------
def read_de(path):
    d = {}
    with open(path, encoding='utf-8') as f:
        h = f.readline().rstrip('\n').split(',')
        for l in f:
            p = l.rstrip('\n').split(',')
            d[p[0]] = (float(p[1]), float(p[2]), float(p[3]), float(p[4]))   # logFC,t,P,q
    return d

de3 = read_de(os.path.join(ROOT, 'work', '274589_de_3v3.csv'))
de2 = read_de(os.path.join(ROOT, 'work', '274589_de_2v2.csv'))
human = {}
with open(os.path.join(ROOT, 'results', 'limma_full.csv'), encoding='utf-8') as f:
    h = f.readline()
    for l in f:
        p = l.rstrip('\n').split(',')
        human[p[0]] = (float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]), p[7])

def pearson(x, y):
    n = len(x); mx = sum(x)/n; my = sum(y)/n
    sx = math.sqrt(sum((a-mx)**2 for a in x)); sy = math.sqrt(sum((b-my)**2 for b in y))
    return sum((a-mx)*(b-my) for a, b in zip(x, y))/(sx*sy) if sx > 0 and sy > 0 else float('nan')

def rankdata(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0]*len(v); i = 0
    while i < len(v):
        j = i
        while j+1 < len(v) and v[order[j+1]] == v[order[i]]:
            j += 1
        avg = (i+j)/2 + 1
        for k in range(i, j+1):
            r[order[k]] = avg
        i = j+1
    return r

def spearman(x, y):
    return pearson(rankdata(x), rankdata(y))

# symbol map: upper-case, first occurrence wins
def sym_key(s): return s.strip().upper()

conc_rows = []
sym2row = {}
for sym_, v in de2.items():
    sym2row.setdefault(sym_key(sym_), []).append((sym_, v))

PC = ','.join(l for l in passing if GROUP[l] == 'control')
PO = ','.join(l for l in passing if GROUP[l] == 'over_expression')
for tag, de, members_a, members_b in [
        ('3v3_all_six', de3, 'T01,T02,T03', 'T04,T05,T06'),
        ('2v2_passing', de2, PC, PO)]:
    xs, ys, agree, n_up, n_dn, n_hit = [], [], 0, 0, 0, 0
    hits = []
    for sym_, v in de.items():
        k = sym_key(sym_)
        if k in human:
            lfc_r = v[0]; lfc_h = human[k][0]
            xs.append(lfc_h); ys.append(lfc_r)
            if lfc_r*lfc_h > 0: agree += 1
            if lfc_h > 0: n_up += 1
            else: n_dn += 1
            if human[k][5] == 'TRUE':
                n_hit += 1; hits.append((sym_, lfc_h, lfc_r))
    n = len(xs)
    r_p = pearson(xs, ys); rho = spearman(xs, ys)
    conc_rows.append(dict(model=tag, control_libraries=members_a, overexpression_libraries=members_b,
                          genes_in_model=len(de), genes_matched_to_GSE113212=n,
                          direction_agree_pct=round(100.0*agree/n, 1),
                          pearson_r_logFC=round(r_p, 3), spearman_rho_logFC=round(rho, 3),
                          n_human_hits_matched=n_hit,
                          hits_agree_pct=(round(100.0*sum(1 for s, a, b in hits if a*b > 0)/n_hit, 1) if n_hit else ''),
                          sig_q_0_05_in_model=sum(1 for v in de.values() if v[3] < 0.05)))
    print(tag, n, round(100.0*agree/n, 1), round(r_p, 3), round(rho, 3), n_hit)

# gene-level output (2v2 primary model + human)
with gzip.open(os.path.join(SUPP, 'S7d_GSE274589_gene_level.csv.gz'), 'wt', encoding='utf-8', newline='') as f:
    f.write('gene_id,symbol,T01_FPKM,T02_FPKM,T03_FPKM,T04_FPKM,T05_FPKM,T06_FPKM,'
            'logFC_2v2,t_2v2,P_2v2,q_2v2,logFC_3v3,t_3v3,P_3v3,q_3v3,in_GSE113212,in_GSE113212_sig,'
            'GSE113212_logFC,GSE113212_q\n')
    for gid in expr_ids:
        s = sym[gid]; k = sym_key(s)
        d2 = de2.get(s, ('', '', '', '')); d3 = de3.get(s, ('', '', '', ''))
        hrow = human.get(k)
        f.write('%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n' % (
            gid, s, *['%.4f' % M[l].get(gid, 0.0) for l in LIBS],
            *['%.4f' % x if isinstance(x, float) else '' for x in d2],
            *['%.4f' % x if isinstance(x, float) else '' for x in d3],
            'TRUE' if hrow else 'FALSE', (hrow[5] if hrow else ''),
            ('%.4f' % hrow[0] if hrow else ''), ('%.4f' % hrow[4] if hrow else '')))

# ---------------- 5. write S7a/b/c + json -----------------------------
hdr = list(qc_rows[0].keys())
with open(os.path.join(SUPP, 'S7a_GSE274589_library_QC.csv'), 'w', encoding='utf-8', newline='') as f:
    f.write(','.join(hdr) + '\n')
    for r in qc_rows:
        rr = dict(r); rr['qc_pass'] = 'pass' if r['qc_pass'] else 'fail'
        f.write(','.join('"%s"' % str(rr[k]).replace('"', "'") for k in hdr) + '\n')

mod = json.load(open(os.path.join(ROOT, 'work', '274589_models.json')))
with open(os.path.join(SUPP, 'S7b_GSE274589_models.csv'), 'w', encoding='utf-8', newline='') as f:
    f.write('model,control_libraries,overexpression_libraries,genes_tested,genes_q_lt_0.05,genes_q_lt_0.05_up_in_overexpression,genes_q_lt_0.05_down_in_overexpression,min_q,median_P,limma_version,test\n')
    for m in mod:
        f.write('%s,"%s","%s",%d,%d,%d,%d,%.6g,%.6g,%s,"limma lmFit+eBayes on log2(FPKM+1), BH"\n' % (
            m['model'], m['control'], m['over'], m['genes'], m['nsig'], m['nup'], m['ndown'], m['minq'], m['medp'], m['limma']))

with open(os.path.join(SUPP, 'S7c_GSE274589_concordance.csv'), 'w', encoding='utf-8', newline='') as f:
    hdr = list(conc_rows[0].keys())
    f.write(','.join(hdr) + '\n')
    for r in conc_rows:
        f.write(','.join(str(r[k]) for k in hdr) + '\n')

json.dump(dict(qc=qc_rows, models=mod, concordance=conc_rows), open(os.path.join(ROOT, 'work', 'qc274589.json'), 'w'), indent=1)
shutil.rmtree(TMP, ignore_errors=True)  # extracted .xls copies are transient
print('done')
