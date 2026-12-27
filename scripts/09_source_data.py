# -*- coding: utf-8 -*-
"""Write per-figure source data CSVs into figures/source_data/."""
import os, csv, gzip, json, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "figs", "source_data")
os.makedirs(OUT, exist_ok=True)

def rd(p):
    with open(p, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def wr(name, rows, cols=None):
    p = os.path.join(OUT, name)
    cols = cols or list(rows[0].keys())
    with open(p, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, '') for c in cols])
    print(name, len(rows))

# ---- Figure 1: resource flow (search log) ----
s1 = rd(os.path.join(ROOT, 'work', 'supp', 'S1_search_log.csv'))
wr('Fig1_search_log.csv', s1)

# ---- Figure 2: age/group (A), LOO (B), partitions (C) ----
s2a = rd(os.path.join(ROOT, 'work', 'supp', 'S2a_GSE113212_samples.csv'))
wr('Fig2A_samples.csv', s2a)
loo = rd(os.path.join(ROOT, 'results', 'loo_summary.csv'))
wr('Fig2B_loo.csv', loo, ['donor_removed', 'age_removed', 'group_removed', 'n_sig', 'n_up', 'n_down',
                           't_cor_pearson', 'sign_flip_frac_full_sig', 'retention'])
parts = rd(os.path.join(ROOT, 'results', 'partitions.csv'))
wr('Fig2C_partitions.csv', parts)

# ---- Figure 3: volcano ----
full = rd(os.path.join(ROOT, 'results', 'limma_full.csv'))
for r in full:
    r['neg_log10_q'] = '%.4f' % (-__import__('math').log10(max(float(r['q']), 1e-300)))
wr('Fig3_volcano.csv', full, ['gene', 'logFC', 'AveExpr', 't', 'P.Value', 'q', 'sig', 'neg_log10_q'])

# ---- Figure 4: top-20 positive NES ----
g = rd(os.path.join(ROOT, 'results', 'gsea_hallmark_all50.csv'))
pos = sorted([r for r in g if float(r['NES']) > 0], key=lambda r: -float(r['NES']))[:20]
wr('Fig4_top20_positive_NES.csv', pos, ['pathway', 'NES', 'pval', 'padj', 'size', 'ES'])

# ---- Figure 5: strict one-to-one pairs + direction bars ----
pr = rd(os.path.join(ROOT, 'work', 'supp', 'S6b_strict_pairs.csv'))
wr('Fig5A_strict_pairs.csv', pr)
qc = json.load(open(os.path.join(ROOT, 'work', 'qc274589.json'), encoding='utf-8'))
c2 = [c for c in qc['concordance'] if c['model'] == '2v2_passing'][0]
rows = [
    dict(group='human-up', n=c2['n_human_hits_matched'], pct=c2['hits_agree_pct']),
    dict(group='human-down', n=c2['n_human_hits_matched'], pct=c2['hits_agree_pct']),
]
# exact up/down concordance from S6b
rows = []
for lab, sgn in [('human-up', 1), ('human-down', -1)]:
    sel = [r for r in pr if float(r['human_sig']) == 1 and float(r['human_logFC']) * sgn > 0]
    con = [r for r in sel if float(r['rabbit_log2FC']) * sgn > 0]
    rows.append(dict(group=lab, n=len(sel), concordant=len(con), pct='%.1f' % (100.0 * len(con) / len(sel))))
wr('Fig5B_direction_concordance.csv', rows)
print('source data written')
