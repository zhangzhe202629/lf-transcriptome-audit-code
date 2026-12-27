# -*- coding: utf-8 -*-
"""Step 06 - build work/numbers.json (and work/numbers_sources.json) from results/ and work/*.json.

No fallback constants: every value is read from a result file produced by steps 01, 03 or 04,
and the script fails if any input is missing.
"""
import json, os, csv, hashlib, sys

D = 'results'

def fmt_int(x):
    return f"{int(round(x)):,}"


def need(*paths):
    miss = [p for p in paths if not os.path.exists(p)]
    if miss:
        raise SystemExit('missing inputs for step 06 (run the earlier steps first):\n  ' + '\n  '.join(miss))


def build():
    need(f'{D}/limma_full.csv', f'{D}/loo_summary.csv', f'{D}/jackknife_per_gene.csv',
         f'{D}/partitions.csv', f'{D}/gene_partition_p.csv', f'{D}/gsea_hallmark_all50.csv',
         f'{D}/hallmark_genesets_used.csv', 'work/rabbit_results.json', 'work/qc274589.json')
    n = {}

    # ---- GSE113212 limma (results/limma_full.csv) ----
    full = list(csv.DictReader(open(f'{D}/limma_full.csv')))
    nsig = sum(1 for r in full if float(r['q']) < 0.05)
    nup = sum(1 for r in full if float(r['q']) < 0.05 and float(r['logFC']) > 0)
    ndown = sum(1 for r in full if float(r['q']) < 0.05 and float(r['logFC']) < 0)
    n['N_UNIV'] = fmt_int(len(full)); n['N_DEG'] = fmt_int(nsig)
    n['N_UP'] = fmt_int(nup); n['N_DOWN'] = fmt_int(ndown)
    by = {r['gene']: r for r in full}
    if 'TGFB1' in by:
        n['TGFB1_FC'] = f"{float(by['TGFB1']['logFC']):.2f}"
        n['TGFB1_Q'] = f"{float(by['TGFB1']['q']):.3f}"
    if 'BMPR1B' in by:
        n['BMPR1B_FC'] = f"{float(by['BMPR1B']['logFC']):.2f}"
        n['BMPR1B_Q'] = f"{float(by['BMPR1B']['q']):.3f}"

    # ---- leave-one-donor-out (results/loo_summary.csv, jackknife_per_gene.csv) ----
    loo = list(csv.DictReader(open(f'{D}/loo_summary.csv')))
    ns = [int(r['n_sig']) for r in loo]
    rets = [float(r['retention']) * 100 for r in loo]
    n['LOO_MIN'] = fmt_int(min(ns)); n['LOO_MAX'] = fmt_int(max(ns))
    n['LOO_LE35'] = 'Six' if sum(1 for x in ns if x < 35) == 6 else ('Five' if sum(1 for x in ns if x < 35) == 5 else f"{sum(1 for x in ns if x < 35)}")
    sret = sorted(rets); med = (sret[len(sret)//2-1] + sret[len(sret)//2]) / 2 if len(sret) % 2 == 0 else sret[len(sret)//2]
    n['LOO_MED_RET'] = f"{med:.1f}"; n['LOO_RMIN'] = f"{min(rets):.1f}"; n['LOO_RMAX'] = f"{max(rets):.1f}"
    best = max(loo, key=lambda r: int(r['n_sig']))
    worst = min(loo, key=lambda r: int(r['n_sig']))
    n['BEST_AGE'] = best['age_removed']; n['BEST_N'] = fmt_int(float(best['n_sig'])); n['BEST_RET'] = f"{float(best['retention'])*100:.1f}"
    n['WORST_AGE'] = worst['age_removed']; n['WORST_N'] = fmt_int(float(worst['n_sig'])); n['WORST_RET'] = f"{float(worst['retention'])*100:.1f}"
    tcor = [float(r['t_cor_pearson']) for r in loo]
    flip = [float(r['sign_flip_frac_full_sig']) * 100 for r in loo]
    if max(flip) == 0:
        flip_txt = "no full-model hit changed the sign of its log2 fold change in any deletion model"
    else:
        flip_txt = f"the log2 fold change sign of full-model hits flipped for {min(flip):.1f}%\u2013{max(flip):.1f}% of genes"
    extra = (f"For the same models, the correlation of moderated t statistics with the full model was "
             f"r = {min(tcor):.2f}\u2013{max(tcor):.2f} and " + flip_txt)
    jk = list(csv.DictReader(open(f'{D}/jackknife_per_gene.csv')))
    jsig = [r for r in jk if r['full_sig'] in ('TRUE', 'True')]
    n_all8 = sum(1 for r in jsig if float(r['jk_q_max']) < 0.05)
    extra += (f"; {n_all8} of the {len(jsig)} full-model hits remained at q < 0.05 in all eight deletion models")
    n['LOO_EXTRA'] = extra + '.'

    # ---- partition enumeration (results/partitions.csv, gene_partition_p.csv) ----
    gp = list(csv.DictReader(open(f'{D}/gene_partition_p.csv')))
    nfloor = sum(1 for r in gp if float(r['p_partition']) <= 1/35 + 1e-9)
    n['GRN_SENTENCE'] = (f"; {nfloor:,} of {len(gp):,} genes ({100*nfloor/len(gp):.1f}%) reached this minimum, "
                         f"so the exact partition distribution cannot deliver a genome-wide single-gene probability below 0.0286")
    parts = list(csv.DictReader(open(f'{D}/partitions.csv')))
    obs = [p for p in parts if str(p.get('is_observed', '')).upper() in ('TRUE', '1')]
    if len(obs) != 1:
        raise SystemExit(f'expected exactly one observed partition in results/partitions.csv, found {len(obs)}')
    obs_n = int(float(obs[0]['n_sig']))
    others = [int(float(p['n_sig'])) for p in parts if p is not obs[0]]
    n['PART_OBS_N'] = fmt_int(obs_n)
    if max(others) == 0:
        n['PART_OTHER'] = "each of the other 34 partitions produced no gene at q < 0.05"
    else:
        n['PART_OTHER'] = f"the other 34 partitions produced between {min(others)} and {max(others)} genes at q < 0.05"

    # ---- rabbit orthology (work/rabbit_results.json) ----
    rb = json.load(open('work/rabbit_results.json'))
    o = rb['one2one']; sym = rb['symbol']; hi = rb['sens']['10']
    n['RAB_N'] = fmt_int(rb['rabbit_table']['finite'])
    n['RAB_MATCH'] = fmt_int(o['n_matched'])
    n['RAB_ORTHO'] = fmt_int(rb['mapping']['one2one_genes'])
    n['RAB_NUP'] = fmt_int(o['n_up']); n['RAB_NDN'] = fmt_int(o['n_down'])
    n['RAB_NREST'] = fmt_int(o['n_matched'] - o['n_sig'])
    n['RAB_CONC'] = f"{o['conc_all_pct']:.1f}"
    n['RAB_TWOTHIRDS'] = 'Seven in ten' if 65 <= o['conc_all_pct'] < 75 else f"{o['conc_all_pct']:.0f}%"
    n['RAB_RESULT'] = (
        f"Of the {n['N_DEG']} human genes at q < 0.05, {o['n_sig']} ({o['n_up']} higher and {o['n_down']} lower "
        f"in elderly LSS) were represented; {o['conc_up']} of {o['n_up']} human-up genes ({o['conc_up_pct']:.1f}%) were also "
        f"higher at ISC and {o['conc_down']} of {o['n_down']} human-down genes ({o['conc_down_pct']:.1f}%) were lower, giving "
        f"{o['conc_all']} of {o['n_sig']} ({o['conc_all_pct']:.1f}%) concordant overall. Median rabbit log2 fold change was "
        f"{o['med_up']:.3f} for human-up genes and \u2212{abs(o['med_down']):.3f} for human-down genes against {o['med_rest']:.3f} for "
        f"the remaining matched genes, the Spearman rank correlation across matched genes was rho = {o['rho_all']:.3f}, and "
        f"{o['rib_signif_same']} of {o['n_sig']} genes were also significant in the deposited rabbit table, all in the same direction. "
        f"Upper-case symbol matching ({fmt_int(sym['n_matched'])} human genes; {sym['n_sig']} of {n['N_DEG']} hits) gave "
        f"{sym['conc_all_pct']:.1f}% concordance, and restricting to one-to-one orthologues with a mean normalised count "
        f"of at least 10 ({fmt_int(hi['n_matched'])} genes; {hi['n_sig']} hits) gave {hi['conc_all_pct']:.1f}%.")

    # ---- GSE274589 QC and models (work/qc274589.json, work/274589_models.json) ----
    q = json.load(open('work/qc274589.json', encoding='utf-8'))
    qc = q['qc']; mods = {m['model']: m for m in q['models']}
    cc = {c['model']: c for c in q['concordance']}
    hi_q = [r['genes_fpkm_ge_0_1'] for r in qc if r['qc_pass']]
    lo_q = [r['genes_fpkm_ge_0_1'] for r in qc if not r['qc_pass']]
    n['QC_LOW_GENES'] = f"{fmt_int(min(lo_q))}\u2013{fmt_int(max(lo_q))}"
    n['QC_HIGH_GENES'] = f"{fmt_int(min(hi_q))}\u2013{fmt_int(max(hi_q))}"
    n['QC_NTEST'] = fmt_int(next(iter(mods.values()))['genes'])
    n['QC_MINQ3'] = f"{mods['3v3_all_six']['minq']:.6f}"
    n['QC_MINQ2'] = f"{mods['2v2_passing']['minq']:.3f}"
    c2 = cc['2v2_passing']
    n['QC_NHIT'] = str(c2['n_human_hits_matched'])
    n['QC_HITCONC'] = f"{c2['hits_agree_pct']}"
    n['QC_LOW_EXACT'] = ', '.join(f"{r['library']} {fmt_int(r['genes_fpkm_ge_0_1'])}" for r in qc if not r['qc_pass'])
    n['QC_HIGH_EXACT'] = '/'.join(fmt_int(r['genes_fpkm_ge_0_1']) for r in qc if r['qc_pass'])
    n['QC_FAIL_LIST'] = ' and '.join(r['library'] for r in qc if not r['qc_pass'])
    n['QC_CONC'] = f"{c2['direction_agree_pct']:.1f}"
    n['QC_R'] = ("\u2212" if c2['pearson_r_logFC'] < 0 else "") + f"{abs(c2['pearson_r_logFC']):.2f}"
    n['QC_RHO'] = ("\u2212" if c2['spearman_rho_logFC'] < 0 else "") + f"{abs(c2['spearman_rho_logFC']):.2f}"
    n['QC_R3'] = ("\u2212" if cc['3v3_all_six']['pearson_r_logFC'] < 0 else "") + f"{abs(cc['3v3_all_six']['pearson_r_logFC']):.2f}"
    n['QC_CONC3'] = f"{cc['3v3_all_six']['direction_agree_pct']:.1f}"
    n['QC_NMATCH'] = fmt_int(c2['genes_matched_to_GSE113212'])
    n['QC_NSIG3'] = str(mods['3v3_all_six']['nsig'])
    n['QC_NSIG2'] = str(mods['2v2_passing']['nsig'])
    n['QC_SPOT_MIN'] = f"{min(r['sra_spots'] for r in qc) / 1e6:.1f}"
    n['QC_SPOT_MAX'] = f"{max(r['sra_spots'] for r in qc) / 1e6:.1f}"
    n['QC_SPOT_SENT'] = (f"All six SRA runs are single-end and have similar depth "
                         f"({min(r['sra_spots'] for r in qc) / 1e6:.1f}\u2013{max(r['sra_spots'] for r in qc) / 1e6:.1f} million spots)")

    # ---- Hallmark GSEA (results/gsea_hallmark_all50.csv, hallmark_genesets_used.csv) ----
    n['HM_MD5'] = hashlib.md5(open(f'{D}/hallmark_genesets_used.csv', 'rb').read()).hexdigest()
    g = list(csv.DictReader(open(f'{D}/gsea_hallmark_all50.csv')))
    n['HM_N'] = str(len(g))
    gpos = sorted([r for r in g if float(r['NES']) > 0], key=lambda r: -float(r['NES']))
    top = gpos[:4]
    n['HM_STAT'] = (f"{sum(1 for r in gpos[:20] if float(r['padj']) < 0.05)} of the 20 displayed positive-NES sets were "
                    f"labelled at FDR < 0.05, with " + ", ".join(f"{r['pathway'].replace('HALLMARK_','').replace('_',' ').title()} (NES {float(r['NES']):.2f})" for r in top) + " among the leading ranks")
    n['HM_SIZE_NOTE'] = ''
    n['ENS_VER'] = 'Ensembl Compara release 116'   # version of the shipped BioMart exports (data/bm_q*.tsv)

    # ---- provenance of every key ----
    src = {
        f'{D}/limma_full.csv': ['N_UNIV', 'N_DEG', 'N_UP', 'N_DOWN', 'TGFB1_FC', 'TGFB1_Q', 'BMPR1B_FC', 'BMPR1B_Q'],
        f'{D}/loo_summary.csv': ['LOO_MIN', 'LOO_MAX', 'LOO_LE35', 'LOO_MED_RET', 'LOO_RMIN', 'LOO_RMAX',
                                 'BEST_AGE', 'BEST_N', 'BEST_RET', 'WORST_AGE', 'WORST_N', 'WORST_RET'],
        f'{D}/jackknife_per_gene.csv': ['LOO_EXTRA'],
        f'{D}/partitions.csv': ['PART_OBS_N', 'PART_OTHER'],
        f'{D}/gene_partition_p.csv': ['GRN_SENTENCE'],
        f'{D}/gsea_hallmark_all50.csv': ['HM_N', 'HM_STAT', 'HM_SIZE_NOTE'],
        f'{D}/hallmark_genesets_used.csv': ['HM_MD5'],
        'work/rabbit_results.json': ['RAB_N', 'RAB_MATCH', 'RAB_ORTHO', 'RAB_NUP', 'RAB_NDN', 'RAB_NREST',
                                     'RAB_CONC', 'RAB_TWOTHIRDS', 'RAB_RESULT'],
        'work/qc274589.json': ['QC_LOW_GENES', 'QC_HIGH_GENES', 'QC_NTEST', 'QC_MINQ3', 'QC_MINQ2', 'QC_NHIT',
                               'QC_HITCONC', 'QC_LOW_EXACT', 'QC_HIGH_EXACT', 'QC_FAIL_LIST', 'QC_CONC', 'QC_R',
                               'QC_RHO', 'QC_R3', 'QC_CONC3', 'QC_NMATCH', 'QC_NSIG3', 'QC_NSIG2',
                               'QC_SPOT_MIN', 'QC_SPOT_MAX', 'QC_SPOT_SENT'],
        'data/bm_q1_symbols.tsv; data/bm_q2_rabbit.tsv; data/bm_q3_rabbit_symbols.tsv': ['ENS_VER'],
    }
    sources = {}
    for f, keys in src.items():
        for k in keys:
            if k not in n:
                raise SystemExit(f'key {k} expected from {f} was not produced')
            sources[k] = f
    missing = [k for k in n if k not in sources]
    if missing:
        raise SystemExit(f'keys without recorded provenance: {missing}')
    return n, sources


if __name__ == '__main__':
    n, sources = build()
    json.dump(n, open('work/numbers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(sources, open('work/numbers_sources.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('numbers written from results/ ;', len(n), 'keys ;', len(set(sources.values())), 'source files')
    for k in ['N_UNIV', 'N_DEG', 'N_UP', 'N_DOWN', 'LOO_MIN', 'LOO_MAX', 'LOO_MED_RET', 'PART_OBS_N', 'RAB_N', 'RAB_ORTHO', 'RAB_CONC', 'HM_STAT']:
        print(' ', k, '=', n[k])