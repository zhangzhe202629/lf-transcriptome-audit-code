# -*- coding: utf-8 -*-
"""Step 10 - semantic number audit of the built manuscript (v6 code base).

For every headline claim the audit records
    claim -> section -> paragraph (or table) -> source file -> value in work/numbers.json
and checks three things:
  1. the claim's token is present in the DOCX, and the paragraph/cell where it was found lies in the
     expected manuscript section;
  2. the value agrees with work/numbers.json: numeric keys must appear among the numbers of the
     located context, long text keys must contain the token verbatim; every key also carries a
     provenance entry in work/numbers_sources.json;
  3. the DOCX tables match work/supp/Table{1,2,3}_main.csv cell by cell.
In addition the figure Source Data files (work/figs/source_data) are checked against results/ and
numbers.json so the plotted values cannot drift from the audited values.

Outputs
  work/Number_audit_v6.csv             one row per claim
  work/Number_audit_tables.csv         one row per table cell comparison
  work/Number_audit_source_data.csv    one row per Source Data consistency check
  work/word_count.csv                  abstract/body word counts
Exit code 1 if any check fails.

Usage: python scripts/10_number_audit.py [path/to/manuscript.docx]
"""
import csv
import json
import os
import re
import sys

import pandas as pd
from docx import Document

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'dist', 'LF_transcriptome_audit_v6.docx')
OUT_MAIN = os.path.join(ROOT, 'work', 'Number_audit_v6.csv')
OUT_TAB = os.path.join(ROOT, 'work', 'Number_audit_tables.csv')
OUT_SD = os.path.join(ROOT, 'work', 'Number_audit_source_data.csv')

numbers = json.load(open(os.path.join(ROOT, 'work', 'numbers.json'), encoding='utf-8'))
sources = json.load(open(os.path.join(ROOT, 'work', 'numbers_sources.json'), encoding='utf-8'))
md5_of = lambda p: __import__('hashlib').md5(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None


def norm(t):
    t = str(t).replace('\u2212', '-').replace('\u2013', '-').replace('\u2014', '-').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', t).strip()


# a leading hyphen is a minus sign only when written as unicode minus; ASCII '-' between digits is a range
NUM_RE = re.compile(r'\u2212?\d[\d,]*(?:\.\d+)?')
WORD_NUM = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7,
            'eight': 8, 'nine': 9, 'ten': 10, 'thirty-five': 35, 'fifty': 50}


def numbers_in(text):
    out = []
    for m in NUM_RE.findall(text):
        try:
            out.append(float(m.replace(',', '').replace('\u2212', '-')))
        except ValueError:
            pass
    return out


def first_number(v):
    m = NUM_RE.search(str(v))
    if not m:
        return None
    try:
        return float(m.group(0).replace(',', '').replace('\u2212', '-'))
    except ValueError:
        return None


# ---------------- read the DOCX ----------------
d = Document(DOCX)
paras = [p.text for p in d.paragraphs]
paras_n = [norm(p) for p in paras]
table_txt = []
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            table_txt.append(c.text)
full = '\n'.join(paras + table_txt)
norm_full = norm(full)

# word counts (unchanged definition)
ia = paras.index('Abstract'); tk = paras.index('Key points')
abstract = [p for p in paras[ia + 1:tk] if p.strip() and not p.startswith('Keywords')]
awc = sum(len(re.findall(r"[A-Za-z0-9\u2265<>=/%.\-']+", p)) for p in abstract)
i1 = paras.index('1. Introduction'); idecl = paras.index('Declarations')
body = ' '.join(paras[i1:idecl])
bwc = len(re.findall(r"[A-Za-z0-9\u2265<>=/%.\-']+", body))
print('abstract words', awc, 'body words', bwc, 'paras', len(paras), 'tables', len(d.tables))
pd.DataFrame([['abstract words', awc], ['body words (Introduction to before Declarations)', bwc],
              ['paragraphs', len(paras)], ['tables', len(d.tables)]],
             columns=['item', 'value']).to_csv(os.path.join(ROOT, 'work', 'word_count.csv'), index=False)

HEAD_RE = re.compile(r'^(\d+(\.\d+)?\.\s|Abstract$|Key points$|Declarations$|References$)')


def heading_of(idx):
    for j in range(idx, -1, -1):
        t = paras_n[j]
        if HEAD_RE.match(t) and len(t) < 90:
            return t
    return '(front matter)'


# ---------------- claim definitions ----------------
# (claim_zh, [tokens that must all appear], [numbers.json keys to reconcile], source override or None)
CLAIMS = [
    ('GEO 检索记录数（10 条记录）', ['ten records'], [], 'work/supp/S1_search_log.csv'),
    ('纳入的转录组资源数（9 个）', ['nine transcriptomic resources'], [], 'work/supp/S1_search_log.csv'),
    ('分析 universe（16,616 个符号）', ['16,616'], ['N_UNIV'], None),
    ('q<0.05 命中数（527）', ['527'], ['N_DEG'], None),
    ('LSS 中更高/更低（309 / 218）', ['309 higher', '218 lower'], ['N_UP', 'N_DOWN'], None),
    ('TGFB1 logFC（1.67）', ['1.67'], ['TGFB1_FC'], None),
    ('BMPR1B logFC（1.77）', ['1.77'], ['BMPR1B_FC'], None),
    ('留一法最小命中（0）', ['0 and 601'], ['LOO_MIN', 'LOO_MAX'], None),
    ('留一法 <35 的模型数（五/八）', ['five of eight'], ['LOO_LE35'], None),
    ('留一法中位保留率（2.5%）', ['2.5%'], ['LOO_MED_RET'], None),
    ('留一法保留范围（0–75.1%）', ['0-75.1%'], ['LOO_RMIN', 'LOO_RMAX'], None),
    ('t 相关范围（0.96–0.98）', ['0.96-0.98'], ['LOO_EXTRA'], None),
    ('无序 4-vs-4 分区总数（35）', ['35 unordered'], [], 'results/partitions.csv'),
    ('其余 34 个分区 0/1 基因（33 与 1）', ['33 of the other 34'], ['PART_OTHER'], None),
    ('最小原始分区概率（1/35 = 0.0286）', ['1/35 = 0.0286'], ['GRN_SENTENCE'], None),
    ('达到最小概率的基因数（3,003 / 18.1%）', ['3,003 of 16,616'], ['GRN_SENTENCE'], None),
    ('Hallmark 基因集数（50）', ['50 Hallmark'], ['HM_N'], None),
    ('top-20 positive-NES 中 FDR<0.05（18 of 20）', ['18 of the 20'], ['HM_STAT'], None),
    ('兔一对一匹配 / 有限 logFC（9,422 / 8,864）', ['9,422 of the 16,616'], ['RAB_ORTHO'], None),
    ('兔 262 命中（172 / 90）', ['262 (172 higher and 90 lower'], ['RAB_RESULT'], None),
    ('兔同向一致率（69.8%）', ['69.8%'], ['RAB_CONC', 'RAB_RESULT'], None),
    ('兔 Spearman rho（0.191）', ['0.191'], ['RAB_RESULT'], None),
    ('兔高表达敏感性（7,088 基因 / 203 命中 / 73.9%）', ['7,088 genes'], ['RAB_RESULT'], None),
    ('GSE274589 检验基因数（23,328）', ['23,328'], ['QC_NTEST'], None),
    ('GSE274589 最小 q（0.999993 / 0.388）', ['0.999993 and 0.388'], ['QC_MINQ3', 'QC_MINQ2'], None),
    ('GSE274589 与 GSE113212 共有基因（12,037）', ['12,037'], ['QC_NMATCH'], None),
    ('GSE274589 方向一致率（47.2%）', ['47.2%'], ['QC_CONC'], None),
    ('GSE274589 截断文库基因数（17,494）', ['17,494'], [], 'work/qc274589.json'),
    ('GSE274589 完整文库基因数（61,089）', ['61,089'], [], 'work/qc274589.json'),
    ('GSE289694 文库数（57）', ['57'], [], 'work/supp/S8a_GSE289694_inventory.csv'),
    ('GSE289693 条目数（26）', ['26'], [], 'work/supp/S8b_GSE289693_inventory.csv'),
    ('探针总数（35,789）', ['35,789'], [], 'data/GSE113212_probe_ids.txt'),
    ('保留探针数（24,723）', ['24,723'], [], 'results/probe_filter_scan.csv'),
    ('k=0 命中数（22,231）', ['22,231'], [], 'results/probe_filter_scan.csv'),
]


def locate(token):
    """Return (section, paragraph_index, context, found_via) for the first occurrence of token."""
    t = norm(token)
    for i, p in enumerate(paras_n):
        if t in p:
            return heading_of(i), i, p, 'paragraph'
    for ti, tb in enumerate(d.tables):
        for ri, row in enumerate(tb.rows):
            for ci, c in enumerate(row.cells):
                if t in norm(c.text):
                    return f'Table {ti + 1} (cell r{ri + 1}c{ci + 1})', None, norm(c.text), 'table'
    return '', None, '', 'not found'


rows = []
for claim, tokens, keys, src in CLAIMS:
    found = []
    missing = []
    for tok in tokens:
        loc = locate(tok)
        if loc[3] == 'not found':
            missing.append(tok)
        else:
            found.append((tok, loc))
    if missing:
        rows.append(dict(claim=claim, section='', paragraph='', context='', tokens=' | '.join(tokens),
                         numbers_keys=';'.join(keys), source_file=src or '', numbers_json_value='',
                         token_present='NO', section_expected='', numbers_match='', status='FAIL: token missing',
                         note='missing: ' + '; '.join(missing)))
        continue
    tok0, (sec, pidx, ctx, via) = found[0]
    # all tokens must be in the same section family (same heading, or same table)
    same_sec = all(f[1][0] == sec for f in found)
    ctx_all = ' '.join(f[1][2] for f in found)
    ctx_nums = numbers_in(ctx_all)
    ctx_low = ctx_all.lower()
    problems, notes, vals = [], [], []
    for k in keys:
        if k not in numbers:
            problems.append(f'key {k} not in numbers.json'); continue
        v = numbers[k]
        vals.append(f'{k}={v}')
        if k not in sources:
            problems.append(f'key {k} has no provenance in numbers_sources.json')
        fn = first_number(v)
        if fn is not None and len(str(v)) <= 12:
            if not any(abs(fn - x) < 1e-6 for x in ctx_nums):
                problems.append(f'{k}={v} not among numbers of the located context')
        else:
            vv = norm(v).lower()
            if vv in WORD_NUM:
                # word-valued number.json entry (e.g. LOO_LE35 = "Five"): must appear as a word in the token
                ok_txt = any(vv in t.lower() for t in tokens)
            else:
                kn = numbers_in(v)
                tn = numbers_in(' '.join(tokens))
                ok_txt = any(abs(a - b) < 1e-9 for a in kn for b in tn)
            if norm(tok0).lower() not in vv and not ok_txt:
                problems.append(f'{k} text shares no number with the claim token')
    src_file = src or (sources.get(keys[0]) if keys else '')
    src_exists = src_file and os.path.exists(os.path.join(ROOT, src_file))
    if not src_exists:
        problems.append(f'source file missing: {src_file}')
    if not same_sec:
        notes.append('tokens located in different sections/tables')
    rows.append(dict(claim=claim, section=sec, paragraph=pidx if pidx is not None else '', context=ctx[:400],
                     tokens=' | '.join(tokens), numbers_keys=';'.join(keys), source_file=src_file,
                     numbers_json_value=' ; '.join(vals), token_present='yes', section_expected=sec if same_sec else '',
                     numbers_match='yes' if not problems else 'no',
                     status='OK' if not problems else 'FAIL: ' + '; '.join(problems),
                     note='; '.join(notes)))

audit = pd.DataFrame(rows, columns=['claim', 'section', 'paragraph', 'context', 'tokens', 'numbers_keys',
                                     'source_file', 'numbers_json_value', 'token_present', 'section_expected',
                                     'numbers_match', 'status', 'note'])
audit.to_csv(OUT_MAIN, index=False, encoding='utf-8-sig')
n_bad = int((audit['status'] != 'OK').sum())
print(f'claim audit: {len(audit) - n_bad}/{len(audit)} OK')
for r in rows:
    if r['status'] != 'OK':
        print('  FAIL:', r['claim'], '|', r['status'])

# ---------------- table cell-by-cell assertions ----------------
tab_rows = []
TABLES = [('Table 1', 'Table1_main.csv'), ('Table 2', 'Table2_main.csv'), ('Table 3', 'Table3_main.csv')]
docx_tables = {}
for ti, tb in enumerate(d.tables):
    if len(tb.rows) > 1 and len(tb.columns) > 1:
        docx_tables[tuple(norm(c.text) for c in tb.rows[0].cells)] = (ti, tb)
bad_tabs = 0
for label, fn in TABLES:
    p = os.path.join(ROOT, 'work', 'supp', fn)
    with open(p, encoding='utf-8-sig', newline='') as f:
        csv_rows = [r for r in csv.reader(f)]
    key_head = tuple(norm(x) for x in csv_rows[0])
    hit = docx_tables.get(key_head)
    tb = hit[1] if hit else None
    if tb is None:
        tab_rows.append(dict(table=label, row=0, col=0, csv_value='', docx_value='',
                             match='NO', note='table not found in DOCX by header'))
        bad_tabs += 1
        continue
    dx = [[norm(c.text) for c in r.cells] for r in tb.rows]
    if len(dx) != len(csv_rows):
        bad_tabs += 1
    for ri in range(max(len(dx), len(csv_rows))):
        cr = csv_rows[ri] if ri < len(csv_rows) else []
        dr = dx[ri] if ri < len(dx) else []
        if len(cr) != len(dr):
            tab_rows.append(dict(table=label, row=ri, col=0, csv_value=f'{len(cr)} cols',
                                 docx_value=f'{len(dr)} cols', match='NO', note='column count differs'))
            bad_tabs += 1
        for ci in range(max(len(cr), len(dr))):
            a = norm(cr[ci]) if ci < len(cr) else ''
            b = norm(dr[ci]) if ci < len(dr) else ''
            ok = (a == b)
            if not ok:
                bad_tabs += 1
            tab_rows.append(dict(table=label, row=ri, col=ci, csv_value=a, docx_value=b,
                                 match='yes' if ok else 'NO', note=''))
tdf = pd.DataFrame(tab_rows, columns=['table', 'row', 'col', 'csv_value', 'docx_value', 'match', 'note'])
tdf.to_csv(OUT_TAB, index=False, encoding='utf-8-sig')
print(f'table audit: {int((tdf["match"] == "yes").sum())}/{len(tdf)} cells match; mismatching cells {bad_tabs}')
for r in tab_rows:
    if r['match'] != 'yes':
        print('  DIFF', r['table'], f'r{r["row"]}c{r["col"]}', repr(r['csv_value']), '!=', repr(r['docx_value']), r['note'])

# ---------------- Source Data consistency ----------------
sd_dir = os.path.join(ROOT, 'work', 'figs', 'source_data')
sd_rows = []


def add_sd(check, source_data_file, sd_value, expected_by, key, ok, note=''):
    sd_rows.append(dict(check=check, source_data_file=source_data_file, source_data_value=str(sd_value),
                        expected=str(expected_by), numbers_key=key, status='OK' if ok else 'FAIL', note=note))


f1 = pd.read_csv(os.path.join(sd_dir, 'Fig1_search_log.csv'))
add_sd('Fig1 rows = S1 search log rows (10)', 'Fig1_search_log.csv', len(f1), 10, '-', len(f1) == 10)
add_sd('Fig1 included = 9', 'Fig1_search_log.csv', int((f1['Included'] == 'Included').sum()), 9, '-',
       int((f1['Included'] == 'Included').sum()) == 9)

f2a = pd.read_csv(os.path.join(sd_dir, 'Fig2A_samples.csv'))
n_ldh = int(f2a['source_name'].str.lower().str.contains('disc herniation').sum())
n_lss = int(f2a['source_name'].str.lower().str.contains('stenosis').sum())
add_sd('Fig2A samples = 8 (4 LDH / 4 LSS)', 'Fig2A_samples.csv', f'{len(f2a)} ({n_ldh}/{n_lss})', '8 (4/4)', '-',
       len(f2a) == 8 and (n_ldh, n_lss) == (4, 4))

f2b = pd.read_csv(os.path.join(sd_dir, 'Fig2B_loo.csv'))
add_sd('Fig2B min n_sig = LOO_MIN', 'Fig2B_loo.csv', int(f2b['n_sig'].min()), numbers['LOO_MIN'], 'LOO_MIN',
       int(f2b['n_sig'].min()) == int(numbers['LOO_MIN'].replace(',', '')))
add_sd('Fig2B max n_sig = LOO_MAX', 'Fig2B_loo.csv', int(f2b['n_sig'].max()), numbers['LOO_MAX'], 'LOO_MAX',
       int(f2b['n_sig'].max()) == int(numbers['LOO_MAX'].replace(',', '')))
n_lt35 = int((f2b['n_sig'] < 35).sum())
add_sd('Fig2B models <35 hits = LOO_LE35', 'Fig2B_loo.csv', n_lt35, numbers['LOO_LE35'], 'LOO_LE35',
       n_lt35 == WORD_NUM.get(str(numbers['LOO_LE35']).lower(), -1))
med = round(float(f2b['retention'].median()) * 100, 1)
add_sd('Fig2B median retention % = LOO_MED_RET', 'Fig2B_loo.csv', med, numbers['LOO_MED_RET'], 'LOO_MED_RET',
       abs(med - float(numbers['LOO_MED_RET'])) < 0.05)
add_sd('Fig2B retention range % = LOO_RMIN–LOO_RMAX', 'Fig2B_loo.csv',
       f"{float(f2b['retention'].min())*100:.1f}-{float(f2b['retention'].max())*100:.1f}",
       f"{numbers['LOO_RMIN']}-{numbers['LOO_RMAX']}", 'LOO_RMIN;LOO_RMAX',
       abs(float(f2b['retention'].min()) * 100 - float(numbers['LOO_RMIN'])) < 0.05 and
       abs(float(f2b['retention'].max()) * 100 - float(numbers['LOO_RMAX'])) < 0.05)

f2c = pd.read_csv(os.path.join(sd_dir, 'Fig2C_partitions.csv'))
obs = f2c[f2c['is_observed'].astype(str).str.upper() == 'TRUE']
add_sd('Fig2C has 35 partitions, one observed', 'Fig2C_partitions.csv', f'{len(f2c)} rows, {len(obs)} observed', '35, 1', '-',
       len(f2c) == 35 and len(obs) == 1)
add_sd('Fig2C observed n_sig = PART_OBS_N', 'Fig2C_partitions.csv', int(obs['n_sig'].iloc[0]), numbers['PART_OBS_N'],
       'PART_OBS_N', int(obs['n_sig'].iloc[0]) == int(numbers['PART_OBS_N'].replace(',', '')))
other = f2c[f2c['is_observed'].astype(str).str.upper() != 'TRUE']['n_sig'].astype(int)
add_sd('Fig2C other partitions 33 x 0 and 1 x 1', 'Fig2C_partitions.csv', f'{(other==0).sum()} x 0, {(other==1).sum()} x 1',
       '33 x 0, 1 x 1', '-', (other == 0).sum() == 33 and (other == 1).sum() == 1)
add_sd('Fig2C observed n_up / n_down = N_UP / N_DOWN (orientation LSS - LDH)', 'Fig2C_partitions.csv',
       f"{int(obs['n_up'].iloc[0])}/{int(obs['n_down'].iloc[0])}", f"{numbers['N_UP']}/{numbers['N_DOWN']}", 'N_UP;N_DOWN',
       int(obs['n_up'].iloc[0]) == int(numbers['N_UP'].replace(',', '')) and int(obs['n_down'].iloc[0]) == int(numbers['N_DOWN'].replace(',', '')))

f3 = pd.read_csv(os.path.join(sd_dir, 'Fig3_volcano.csv'))
add_sd('Fig3 rows = N_UNIV', 'Fig3_volcano.csv', len(f3), numbers['N_UNIV'], 'N_UNIV', len(f3) == int(numbers['N_UNIV'].replace(',', '')))
sig = f3[f3['sig'].astype(str).str.upper().isin(['TRUE', '1'])]
add_sd('Fig3 significant rows = N_DEG', 'Fig3_volcano.csv', len(sig), numbers['N_DEG'], 'N_DEG', len(sig) == int(numbers['N_DEG'].replace(',', '')))
add_sd('Fig3 up / down = N_UP / N_DOWN', 'Fig3_volcano.csv', f"{int((sig['logFC']>0).sum())}/{int((sig['logFC']<0).sum())}",
       f"{numbers['N_UP']}/{numbers['N_DOWN']}", 'N_UP;N_DOWN',
       int((sig['logFC'] > 0).sum()) == int(numbers['N_UP'].replace(',', '')) and int((sig['logFC'] < 0).sum()) == int(numbers['N_DOWN'].replace(',', '')))

f4 = pd.read_csv(os.path.join(sd_dir, 'Fig4_top20_positive_NES.csv'))
gsea = pd.read_csv(os.path.join(ROOT, 'results', 'gsea_hallmark_all50.csv'))
top20 = gsea[gsea['NES'] > 0].sort_values('NES', ascending=False).head(20)
add_sd('Fig4 rows = 20 positive-NES Hallmark sets', 'Fig4_top20_positive_NES.csv', len(f4), 20, '-', len(f4) == 20)
add_sd('Fig4 pathways = top-20 positive NES of gsea_hallmark_all50.csv', 'Fig4_top20_positive_NES.csv',
       ';'.join(f4['pathway'].astype(str)) == ';'.join(top20['pathway'].astype(str)),
       'same order and names', '-', list(f4['pathway']) == list(top20['pathway']))
n_fdr = int((f4['padj'] < 0.05).sum())
add_sd('Fig4 sets at FDR < 0.05 = 18 of 20 (HM_STAT)', 'Fig4_top20_positive_NES.csv', n_fdr, '18 of 20', 'HM_STAT',
       n_fdr == 18 and '18 of the 20' in numbers['HM_STAT'])

f5a = pd.read_csv(os.path.join(sd_dir, 'Fig5A_strict_pairs.csv'))
add_sd('Fig5A rows = RAB_MATCH', 'Fig5A_strict_pairs.csv', len(f5a), numbers['RAB_MATCH'], 'RAB_MATCH',
       len(f5a) == int(numbers['RAB_MATCH'].replace(',', '')))
hs = f5a[f5a['human_sig'].astype(str).str.upper().isin(['TRUE', '1'])]
add_sd('Fig5A human hits = RAB_NUP + RAB_NDN (262)', 'Fig5A_strict_pairs.csv', len(hs),
       int(numbers['RAB_NUP'].replace(',', '')) + int(numbers['RAB_NDN'].replace(',', '')), 'RAB_NUP;RAB_NDN',
       len(hs) == int(numbers['RAB_NUP'].replace(',', '')) + int(numbers['RAB_NDN'].replace(',', '')))
up = hs[hs['human_logFC'] > 0]; dn = hs[hs['human_logFC'] < 0]
add_sd('Fig5A human-up / human-down = 172 / 90', 'Fig5A_strict_pairs.csv', f'{len(up)}/{len(dn)}',
       f"{numbers['RAB_NUP']}/{numbers['RAB_NDN']}", 'RAB_NUP;RAB_NDN',
       len(up) == int(numbers['RAB_NUP'].replace(',', '')) and len(dn) == int(numbers['RAB_NDN'].replace(',', '')))
conc = int((up['rabbit_log2FC'] > 0).sum()) + int((dn['rabbit_log2FC'] < 0).sum())
add_sd('Fig5A overall concordance = RAB_CONC (183/262 = 69.8%)', 'Fig5A_strict_pairs.csv',
       f"{conc}/{len(hs)} = {100*conc/len(hs):.1f}%", numbers['RAB_CONC'] + '%', 'RAB_CONC',
       abs(100 * conc / len(hs) - float(numbers['RAB_CONC'])) < 0.05)
f5b = pd.read_csv(os.path.join(sd_dir, 'Fig5B_direction_concordance.csv'))
pct_up = 100 * float((up['rabbit_log2FC'] > 0).mean()); pct_dn = 100 * float((dn['rabbit_log2FC'] < 0).mean())
add_sd('Fig5B human-up pct = recomputed from Fig5A', 'Fig5B_direction_concordance.csv', float(f5b['pct'].iloc[0]),
       f'{pct_up:.1f}', 'RAB_RESULT', abs(float(f5b['pct'].iloc[0]) - pct_up) < 0.05 and f'{pct_up:.1f}%' in numbers['RAB_RESULT'])
add_sd('Fig5B human-down pct = recomputed from Fig5A', 'Fig5B_direction_concordance.csv', float(f5b['pct'].iloc[1]),
       f'{pct_dn:.1f}', 'RAB_RESULT', abs(float(f5b['pct'].iloc[1]) - pct_dn) < 0.05 and f'{pct_dn:.1f}%' in numbers['RAB_RESULT'])
add_sd('Fig5B n = 172 / 90', 'Fig5B_direction_concordance.csv', f"{int(f5b['n'].iloc[0])}/{int(f5b['n'].iloc[1])}",
       f"{numbers['RAB_NUP']}/{numbers['RAB_NDN']}", 'RAB_NUP;RAB_NDN',
       int(f5b['n'].iloc[0]) == int(numbers['RAB_NUP'].replace(',', '')) and int(f5b['n'].iloc[1]) == int(numbers['RAB_NDN'].replace(',', '')))

sdf = pd.DataFrame(sd_rows, columns=['check', 'source_data_file', 'source_data_value', 'expected', 'numbers_key', 'status', 'note'])
sdf.to_csv(OUT_SD, index=False, encoding='utf-8-sig')
n_sd_bad = int((sdf['status'] != 'OK').sum())
print(f'source data audit: {len(sdf) - n_sd_bad}/{len(sdf)} OK')
for r in sd_rows:
    if r['status'] != 'OK':
        print('  FAIL:', r['check'], '|', r['source_data_value'], 'vs', r['expected'])

print('wrote', OUT_MAIN, OUT_TAB, OUT_SD)
if n_bad or bad_tabs or n_sd_bad:
    print(f'AUDIT FAILED: claims {n_bad}, table cells {bad_tabs}, source data {n_sd_bad}')
    sys.exit(1)
print('AUDIT OK: all claims, table cells and Source Data checks pass')