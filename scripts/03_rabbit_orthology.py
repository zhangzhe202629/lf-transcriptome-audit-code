# -*- coding: utf-8 -*-
"""Rabbit direction concordance using Ensembl one-to-one orthologues and symbol matching."""
import csv, json, math, statistics

# human universe
full = list(csv.DictReader(open('results/limma_full.csv')))
univ = {r['gene']: dict(logFC=float(r['logFC']), q=float(r['q']), sig=float(r['q']) < 0.05) for r in full}
print('universe', len(univ), 'sig', sum(1 for v in univ.values() if v['sig']))

# q1 human symbol <-> ENSG
sym2ensg = {}
for r in csv.DictReader(open('data/bm_q1_symbols.tsv'), delimiter='\t'):
    s = r['HGNC symbol'].strip()
    e = r['Gene stable ID'].strip()
    if s:
        sym2ensg.setdefault(s.upper(), set()).add(e)

# q2 human ENSG -> rabbit ENSG (orthology type)
ensg2rab = {}
types = {}
for r in csv.DictReader(open('data/bm_q2_rabbit.tsv'), delimiter='\t'):
    e = r['Gene stable ID'].strip()
    rb = r['Rabbit gene stable ID'].strip()
    t = r['Rabbit homology type'].strip()
    if not rb:
        continue
    ensg2rab.setdefault(e, []).append((rb, t, r['Rabbit orthology confidence [0 low, 1 high]'].strip()))

# q3 rabbit ENSG -> symbol, biotype
rab = {}
for r in csv.DictReader(open('data/bm_q3_rabbit_symbols.tsv'), delimiter='\t'):
    rab[r['Gene stable ID'].strip()] = (r['Gene name'].strip(), r['Gene type'].strip())

# rabbit table
tab = {}
for r in csv.DictReader(open('data/GSE205215_Control_vs_ISC.csv')):
    g = r['Geneid'].strip()
    try:
        lfc = float(r['log2FC'])
    except ValueError:
        lfc = float('nan')
    if math.isinf(lfc) or math.isnan(lfc):
        lfc = None
    try:
        q = float(r['q']) if r['q'] not in ('', 'NA') else None
    except ValueError:
        q = None
    def num(x):
        try:
            return float(x)
        except Exception:
            return None
    c = [num(r[k]) for k in ('C1', 'C2', 'C3', 'I1', 'I2', 'I3')]
    c = [x for x in c if x is not None]
    tab[g.upper()] = dict(geneid=g, log2FC=lfc, q=q, p=float(r['p']) if r['p'] else None,
                          deg=int(r['estimatedDEG']) if r['estimatedDEG'] not in ('', None) else 0,
                          mean_expr=(sum(c) / len(c)) if c else None,
                          finite=lfc is not None)
rab_table = dict(total=len(tab), finite=sum(1 for v in tab.values() if v['finite']))
print('rabbit table rows', rab_table['total'], 'finite FC', rab_table['finite'])
print('estimatedDEG==1', sum(1 for v in tab.values() if v['deg'] == 1))
qe = sorted([v['q'] for v in tab.values() if v['q'] is not None])
print('rows with q', len(qe), 'q<0.05', sum(1 for x in qe if x < 0.05))

# ---- mapping A: strict one-to-one (primary)
map_one2one = {}
ambig = 0
for s, ens in sym2ensg.items():
    if s not in univ:
        continue
    hits = []
    for e in ens:
        for rb, t, conf in ensg2rab.get(e, []):
            if t == 'ortholog_one2one':
                rs, bt = rab.get(rb, ('', ''))
                if rs:
                    hits.append((rb, rs.upper(), conf))
    hits = sorted(set(hits))
    if len(hits) == 1:
        map_one2one[s] = hits[0]
    elif len(hits) > 1:
        ambig += 1
print('one2one human genes:', len(map_one2one), 'ambiguous:', ambig)

# ---- mapping B: upper-case symbol match
map_symbol = {}
for s in univ:
    if s.upper() in tab:
        map_symbol[s] = s.upper()
print('symbol-matched human genes:', len(map_symbol))


def evaluate(mapping, label, expr_min=None):
    rows = []
    for s, v in univ.items():
        if s not in mapping:
            continue
        rk = mapping[s]
        if isinstance(rk, tuple):
            rk = rk[1]
        r = tab.get(rk.upper())
        if r is None or r['log2FC'] is None:
            continue
        if expr_min is not None and (r['mean_expr'] is None or r['mean_expr'] < expr_min):
            continue
        rows.append((s, v['logFC'], v['q'], v['sig'], r['log2FC'], r['q'], r['deg'], r['mean_expr']))
    n = len(rows)
    sig = [r for r in rows if r[3]]
    up = [r for r in sig if r[1] > 0]
    dn = [r for r in sig if r[1] < 0]
    conc_up = sum(1 for r in up if r[4] > 0)
    conc_dn = sum(1 for r in dn if r[4] < 0)
    allconc = conc_up + conc_dn
    # Spearman correlation over matched genes
    def rank(xs):
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        r = [0.0] * len(xs)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    def spearman(x, y):
        rx, ry = rank(x), rank(y)
        mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
        num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
        den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
        return num / den
    rho_all = spearman([r[1] for r in rows], [r[4] for r in rows])
    rho_sig = spearman([r[1] for r in sig], [r[4] for r in sig]) if len(sig) > 2 else None
    med = lambda xs: statistics.median(xs) if xs else None
    rest = [r for r in rows if not r[3]]
    res = dict(label=label, n_matched=n, n_sig=len(sig), n_up=len(up), n_down=len(dn),
               conc_up=conc_up, conc_up_pct=round(100 * conc_up / len(up), 1) if up else None,
               conc_down=conc_dn, conc_down_pct=round(100 * conc_dn / len(dn), 1) if dn else None,
               conc_all=allconc, conc_all_pct=round(100 * allconc / len(sig), 1) if sig else None,
               med_up=round(med([r[4] for r in up]), 3) if up else None,
               med_down=round(med([r[4] for r in dn]), 3) if dn else None,
               med_rest=round(med([r[4] for r in rest]), 3) if rest else None,
               rho_all=round(rho_all, 3), rho_sig=round(rho_sig, 3) if rho_sig is not None else None,
               rib_signif_same=sum(1 for r in up if r[5] is not None and r[5] < 0.05 and r[4] > 0) +
                               sum(1 for r in dn if r[5] is not None and r[5] < 0.05 and r[4] < 0),
               rib_signif_deg=sum(1 for r in up if r[6] == 1 and r[4] > 0) +
                              sum(1 for r in dn if r[6] == 1 and r[4] < 0),
               rib_signif_any=sum(1 for r in sig if r[5] is not None and r[5] < 0.05),
               )
    print(json.dumps(res, ensure_ascii=False))
    return res, rows

r_one, rows_one = evaluate(map_one2one, 'strict_one2one')
with open('work/supp/S6b_strict_pairs.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['human_symbol','human_logFC','human_q','human_sig','rabbit_log2FC','rabbit_q','rabbit_estimatedDEG','rabbit_mean_expr'])
    for r in rows_one:
        w.writerow([r[0], round(r[1],4), round(r[2],5), int(r[3]),
                    round(r[4],4), (round(r[5],5) if r[5] is not None else ''),
                    r[6], (round(r[7],2) if r[7] is not None else '')])
print('wrote pairs', len(rows_one))
r_sym, rows_sym = evaluate(map_symbol, 'symbol_match')
# expression threshold: median mean expression of matched genes -> 'higher expression' subgroup
med_expr = statistics.median([r[7] for r in rows_one if r[7] is not None])
print('median rabbit mean expr (matched, strict):', round(med_expr, 2))
sens = {}
for thr in (10, 50):
    r_thr, _ = evaluate(map_one2one, f'strict_one2one_expr>= {thr}', expr_min=thr)
    sens[str(thr)] = r_thr

mapping_meta = dict(one2one_genes=len(map_one2one), symbol_genes=len(map_symbol), ambiguous_one2one=ambig)
json.dump(dict(one2one=r_one, symbol=r_sym, med_expr=med_expr, rabbit_table=rab_table,
               mapping=mapping_meta, sens=sens), open('work/rabbit_results.json', 'w'), indent=1)

# write mapping table for supplementary S6
with open('work/supp/S6_orthology_concordance.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['human_symbol', 'human_ENSG', 'human_logFC', 'human_q', 'human_sig_q05',
                'rabbit_ENSG', 'rabbit_symbol', 'orthology_type', 'orthology_confidence',
                'rabbit_log2FC', 'rabbit_q', 'rabbit_estimatedDEG', 'rabbit_mean_expr', 'concordant_direction'])
    for s, v in sorted(univ.items()):
        ens = sym2ensg.get(s.upper(), set())
        ens_txt = ';'.join(sorted(ens))
        hits = []
        for e in ens:
            for rb, t, conf in ensg2rab.get(e, []):
                hits.append((e, rb, t, conf))
        if not hits:
            w.writerow([s, ens_txt, round(v['logFC'], 4), round(v['q'], 5), int(v['sig']), '', '', '', '', '', '', '', '', ''])
            continue
        for e, rb, t, conf in sorted(set(hits)):
            rs, bt = rab.get(rb, ('', ''))
            r = tab.get(rs.upper()) or {}
            lfc = r.get('log2FC')
            q = r.get('q')
            conc = ''
            if lfc is not None:
                conc = int((v['logFC'] > 0 and lfc > 0) or (v['logFC'] < 0 and lfc < 0))
            w.writerow([s, e, round(v['logFC'], 4), round(v['q'], 5), int(v['sig']), rb, rs, t, conf,
                        (round(lfc, 4) if lfc is not None else ''), (round(q, 5) if q is not None else ''),
                        r.get('deg', ''), (round(r['mean_expr'], 2) if r.get('mean_expr') is not None else ''), conc])
print('wrote S6')
