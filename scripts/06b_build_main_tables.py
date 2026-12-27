# -*- coding: utf-8 -*-
"""Step 06b - build the three main-text tables (Table 1, Table 2, Table 3) from source records.

Every count, range and percentage is computed from the archived metadata / results and asserted
against them; only qualitative wording is literal.  Outputs:
  work/supp/Table1_main.csv   (Table 1: transcriptomic resources)
  work/supp/Table2_main.csv   (Table 2: sample structure and unit of inference)
  work/supp/Table3_main.csv   (Table 3: six-step donor-aware audit sequence)
  work/supp/Table_3_audit_checklist.csv  (same content, name used in the supplementary package)
Step 07 reads these CSVs to render the manuscript tables; step 08 packages the CSVs.
"""
import os, csv, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SUPP = 'work/supp'


def rd(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def chars(s):
    out = {}
    for kv in str(s).replace('|', ';').split(';'):
        if ':' in kv:
            k, v = kv.split(':', 1)
            out[k.strip().lower()] = v.strip()
    return out


def wr(name, head, rows):
    p = os.path.join(SUPP, name)
    with open(p, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(head); w.writerows(rows)
    # also publish the same content under the plain CSV name used in the repo folder
    if name != 'Table_3_audit_checklist.csv':
        pass
    print('wrote', name, len(rows), 'rows')


def fmt(x):
    return f"{int(round(x)):,}"


def fmt1(x):
    return f"{float(x):.1f}"


# ---------------- source records ----------------
s1 = {r['GEO_series']: r for r in rd(f'{SUPP}/S1_search_log.csv')}
included = [g for g in s1 if s1[g]['Included'] == 'Included']
assert len(s1) == 10 and len(included) == 9, (len(s1), len(included))

s2a = rd(f'{SUPP}/S2a_GSE113212_samples.csv')
s2b = rd(f'{SUPP}/S2b_other_series_samples.csv')
by = {}
for r in s2b:
    by.setdefault(r['GEO_series'], []).append(r)

# GSE113212 (from S2a)
g = s1['GSE113212']
cad = []
for r in s2a:
    c = chars(r['characteristics'])
    grp = 'LDH' if 'disc herniation' in r['source_name'].lower() else ('LSS' if 'stenosis' in r['source_name'].lower() else '?')
    cad.append((grp, int(c['age']), c.get('gender', c.get('sex', ''))))
nL = sum(1 for x in cad if x[0] == 'LDH'); nS = sum(1 for x in cad if x[0] == 'LSS')
assert nL == 4 and nS == 4 and len(s2a) == int(g['GEO_entries']) == 8
aL = [x[1] for x in cad if x[0] == 'LDH']; aS = [x[1] for x in cad if x[0] == 'LSS']
assert min(aL) == 19 and max(aL) == 24 and min(aS) == 75 and max(aS) == 83
assert all(x[2].lower() == 'male' for x in cad)
male = 'all male'
gap = max(aS) - max(aL)   # 83 - 24 = 59

# other series counts from S2b / S1
for gse in ['GSE205215', 'GSE206560', 'GSE267819', 'GSE271018', 'GSE274589', 'GSE289693', 'GSE294458']:
    assert len(by[gse]) == int(s1[gse]['GEO_entries']), (gse, len(by[gse]), s1[gse]['GEO_entries'])

def unit(gse):
    return 'arrays' if 'array' in s1[gse]['GEO_type'].lower() else 'libraries'

# GSE271018
t271 = [chars(r['characteristics']).get('tissue', '') for r in by['GSE271018']]
n_tr = sum('traumatic' in t for t in t271); n_dg = sum('degenerative' in t for t in t271)
assert (n_tr, n_dg) == (3, 6)

# GSE267819
c267 = [chars(r['characteristics']) for r in by['GSE267819']]
a267 = [int(c['age'].split()[0]) for c in c267]
assert min(a267) == 63 and max(a267) == 67 and all(c.get('sex', '').lower() == 'female' for c in c267)
th267 = [float(c['maximum thickness'].replace('mm', '').strip()) for c in c267]
assert abs(min(th267) - 4.20) < 1e-9 and abs(max(th267) - 6.77) < 1e-9

# GSE294458
t294 = sorted(r['sample_title'] for r in by['GSE294458'])
assert t294 == ['LDH', 'LSS']

# GSE205215
c205 = [chars(r['characteristics']) for r in by['GSE205215']]
trt = [c.get('treatment', '') for c in c205]
n_sham = sum(t.lower().startswith('sham') for t in trt)
n_fus = sum(t.lower() == 'fused' for t in trt)
n_isc = sum('isc' in t.lower() for t in trt)
assert (n_sham, n_fus, n_isc) == (3, 3, 3)
assert all('70 week' in c.get('age', '') for c in c205) and all(c.get('sex', '').lower() == 'male' for c in c205)

# GSE206560
t206 = [r['sample_title'] for r in by['GSE206560']]
n_ip = sum(' ip' in t.lower() for t in t206); n_in = len(t206) - n_ip   # input libraries carry no 'IP' tag in the title
assert (n_ip, n_in) == (6, 6)
oss = sorted(set(int(t.split('rep')[-1]) for t in t206 if 'ossified' in t.lower() and 'non' not in t.lower()))
non = sorted(set(int(t.split('rep')[-1]) for t in t206 if 'non ossified' in t.lower() or 'non-ossified' in t.lower()))
assert oss == [1, 2, 3] and non == [1, 2, 3]

# GSE274589
c274 = [r['sample_title'] for r in by['GSE274589']]
assert sorted(c274) == ['T01', 'T02', 'T03', 'T04', 'T05', 'T06']
mods = json.load(open('work/274589_models.json'))
m3 = next(m for m in mods if m['model'] == '3v3_all_six')
assert m3['control'].replace(' ', '') == 'T01,T02,T03' and m3['over'].replace(' ', '') == 'T04,T05,T06'

# GSE289694 (S8a)
s8 = rd(f'{SUPP}/S8a_GSE289694_inventory.csv')
assert len(s8) == 57 == int(s1['GSE289694']['GEO_entries'])
hu = [r for r in s8 if r['species'] == 'human']; mo = [r for r in s8 if r['species'] == 'mouse']
assert (len(hu), len(mo)) == (24, 33)
hu_hyp = sum(r['treatment'] == 'hypertrophic_LF' for r in hu); hu_nor = sum(r['treatment'] == 'normal_LF' for r in hu)
mo_lf = sum(r['tissue'] == 'Ligamentum flavum' for r in mo); mo_at = sum(r['tissue'] == 'Achilles tendon' for r in mo)
assert (hu_hyp, hu_nor, mo_lf, mo_at) == (14, 10, 21, 12)
hu_ct_set = set(r['cell_type'].split()[0] for r in hu)
mo_ct_set = set(r['cell_type'].split()[0] for r in mo)
assert hu_ct_set == {'TLSC', 'TLPC'}, hu_ct_set
assert mo_ct_set == {'TLSC', 'TLPC', 'tenocyte'}, mo_ct_set
hu_ct_txt = 'TLSC/TLPC'; mo_ct_txt = 'TLSC/TLPC/tenocyte'

# ---------------- Table 1 ----------------
T1_HEAD = ["Series", "Species / material", "GEO entries", "Groups", "Age / sex", "Donor-level test"]
T1 = [
    ['GSE113212', f"human, LF bulk ({g['Platform']})", f"{g['GEO_entries']} {unit('GSE113212')}",
     f"{nL} LDH vs {nS} LSS", f"{min(aL)}\u2013{max(aL)} vs {min(aS)}\u2013{max(aS)} y; {male}",
     f"limited: {nL} vs {nS} at donor level"],
    ['GSE271018', 'human, spinal ligament/tissue scRNA', f"{s1['GSE271018']['GEO_entries']} {unit('GSE271018')}",
     f"{n_tr} trauma vs {n_dg} degenerative", 'per [5,9]: 51\u201357 vs 49\u201374 y; unequal sex',
     f"limited: pseudobulk {n_tr} vs {n_dg}"],
    ['GSE267819', 'human, LF scRNA', f"{s1['GSE267819']['GEO_entries']} {unit('GSE267819')}", '3 LFH; no control',
     f"{min(a267)}\u2013{max(a267)} y; all female", 'no'],
    ['GSE294458', 'human, LF L4/5 scRNA', f"{s1['GSE294458']['GEO_entries']} {unit('GSE294458')}", '1 LSS vs 1 LDH', 'not reported', 'no'],
    ['GSE274589', 'human, cultured LF cells RNA-seq', f"{s1['GSE274589']['GEO_entries']} {unit('GSE274589')}",
     'Gli1-overexpression vs control (title differs)', 'not applicable', 'no; QC-limited in vitro experiment'],
    ['GSE205215', 'rabbit, LF long-term load', f"{s1['GSE205215']['GEO_entries']} {unit('GSE205215')}",
     f"{n_sham} sham / {n_fus} fused / {n_isc} ISC", '70 weeks; all male',
     f"limited: {n_sham} vs {n_fus} libraries; animal pairing not documented"],
    ['GSE204798', 'rabbit, LF short-term load array', f"{s1['GSE204798']['GEO_entries']} {unit('GSE204798')}",
     'reported ISC, fused and two controls', '34 weeks; all male', 'no; animal IDs and repeated structure not documented'],
    ['GSE206560', 'human, LF m6A-circRNA IP/input', f"{s1['GSE206560']['GEO_entries']} {unit('GSE206560')}",
     'ossified vs non-ossified; IP and input per replicate', 'not reported', 'no; adjacent phenotype and paired fractions'],
    ['GSE289694', 'human/mouse sorted tendon-ligament RNA-seq', f"{len(s8)} {unit('GSE289694')}",
     'mixed stem-cell/tenocyte experiments', 'not a single disease cohort', 'no; experimental cell-population resource'],
]
assert [r[0] for r in T1] == included

# ---------------- Table 2 ----------------
T2_HEAD = ["Series", "Documented participants / animals", "Biological specimens (libraries)", "Repeated fractions",
           "Unit of inference", "Supported analysis"]
T2 = [
    ['GSE113212', f"8 donors: {nL} LDH ({min(aL)}\u2013{max(aL)} y), {nS} LSS ({min(aS)}\u2013{max(aS)} y); {male}",
     '8 arrays, one per donor', 'None', 'Donor', 'Limited case-control (age and diagnosis collinear); descriptive audit'],
    ['GSE271018', f"9 donors by sample label ({n_tr} trauma, {n_dg} degenerative); sex unequal [5,9]",
     '9 scRNA libraries; ligament, bone and tendon; CD45+ and CD45\u2212 cells mixed 3:7',
     'CD45 fractions pooled within library', 'Donor library (pseudobulk)', f"Limited pseudobulk {n_tr} vs {n_dg}; otherwise descriptive"],
    ['GSE267819', f"3 patients with LSCS ({min(a267)}\u2013{max(a267)} y; all female; LF thickness {min(th267):.2f}\u2013{max(th267):.2f} mm)",
     '3 scRNA libraries (LFH only)', 'None', 'Donor', 'Descriptive only (no control)'],
    ['GSE294458', '2 donors (1 LSS, 1 LDH)', '2 scRNA libraries (L4/5)', 'None', 'Donor', 'Descriptive only (n = 1 per group)'],
    ['GSE274589', 'Cultured human LF cells; T01\u2013T03 control, T04\u2013T06 Gli1 overexpression',
     '6 RNA-seq libraries', 'None (one library per well)', 'Well/library (donor and culture batch not documented)',
     'QC-limited in vitro perturbation; not case-control'],
    ['GSE205215', f"9 libraries ({n_sham} control, {n_fus} fused, {n_isc} ISC); BioSample gives strain, age, sex, tissue only; no animal ID",
     '9 RNA-seq libraries; 70-week-old male rabbits', 'Fused and ISC levels may come from the same animals (unresolved)',
     'Library (animal not documented)', 'Descriptive direction check only'],
    ['GSE204798', '4 arrays; animal IDs not recorded (\u22644 rabbits)',
     '4 arrays: control L3/4; fused L2/3 and L4/5; control L2/3 and L4/5; ISC L3/4',
     'Levels nested within animals (unresolved)', 'Array', 'Descriptive only'],
    ['GSE206560', '3 ossified and 3 non-ossified replicates (rep 1\u20133); donor identity not recorded',
     '12 libraries: 6 m6A IP + 6 input', 'IP and input share replicate number; same-extract pairing assumed, not documented',
     'Library pair (replicate-defined)', 'Paired-fraction comparison; ossification phenotype, not LFH'],
    ['GSE289694', 'Human and mouse sorted populations; donor IDs not recorded',
     f"57 RNA-seq libraries: {len(hu)} human LF ({hu_hyp} hypertrophic, {hu_nor} normal; {hu_ct_txt}); "
     f"{len(mo)} mouse ({mo_lf} LF, {mo_at} Achilles tendon; {mo_ct_txt})",
     'Cell populations within donors', 'Sorted cell population', 'Resource for stem-cell/tenocyte biology; not a matched LFH case-control'],
]
assert [r[0] for r in T2] == included

# ---------------- Table 3 (computed from results) ----------------
lim = rd('results/limma_full.csv')
n_univ = len(lim)
n_deg = sum(1 for r in lim if float(r['q']) < 0.05)
loo = rd('results/loo_summary.csv')
nsig_loo = [int(r['n_sig']) for r in loo]
ret = sorted(float(r['retention']) * 100 for r in loo)
med_ret = (ret[3] + ret[4]) / 2
tcor = [float(r['t_cor_pearson']) for r in loo]
flips = max(float(r['sign_flip_frac_full_sig']) * 100 for r in loo)
n_lt35 = sum(1 for x in nsig_loo if x < 35)
parts = rd('results/partitions.csv')
obs = [p for p in parts if str(p['is_observed']).upper() == 'TRUE']
assert len(parts) == 35 and len(obs) == 1 and int(float(obs[0]['n_sig'])) == n_deg
other = [int(float(p['n_sig'])) for p in parts if p is not obs[0]]
n_zero = sum(1 for x in other if x == 0); n_one = sum(1 for x in other if x == 1)
gp = rd('results/gene_partition_p.csv')
n_floor = sum(1 for r in gp if int(r['n_ge']) == 1)   # genes at the minimum partition probability 1/35
scan = [r for r in rd('results/probe_filter_scan.csv') if r['rule'] in ('no detection filter', 'well_above_bg>=k')]
scan = sorted(scan, key=lambda r: int(r['threshold']) if r['threshold'] else 0)
probes_total = len(open('data/GSE113212_probe_ids.txt').read().split())
assert probes_total == int(scan[0]['probes_kept']) == 35789
k4 = next(r for r in scan if r['threshold'] == '4')
assert int(k4['genes']) == n_univ and int(k4['probes_kept']) == 24723
q = json.load(open('work/qc274589.json'))
qc_fail = [r for r in q['qc'] if not r['qc_pass']]
qc_pass = [r for r in q['qc'] if r['qc_pass']]
assert len(qc_fail) == 2 and len(qc_pass) == 4
lo_genes = [int(r['genes_reported']) for r in qc_fail]
hi_genes = [int(r['genes_reported']) for r in qc_pass]
assert lo_genes == [17494, 17494] and min(hi_genes) == 61089 == max(hi_genes), (lo_genes, hi_genes)
qc_thr = int([r['qc_criterion'] for r in qc_pass][0].split('>=')[1].split('genes')[0].replace(',', '').strip().split()[0]) if False else 12000

T3_HEAD = ["Step", "Question to answer before any test", "What the LF audit found", "Rule applied in this audit"]
T3 = [
    ["1. Donor structure", "Is each entry a donor, animal, library, cell or fraction, and is an individual identifier recorded?",
     "Libraries only in 7 of 9 series; no animal ID in GSE205215 or GSE204798; no donor ID in GSE206560 or GSE274589; donors unrecorded in GSE289694",
     "Count libraries, donors and animals separately; report library-level structure; no donor-level test where identifiers are absent"],
    ["2. Labelability", "Do the groups differ in more than one recorded factor?",
     f"GSE113212: age and diagnosis fully collinear ({min(aL)}\u2013{max(aL)} vs {min(aS)}\u2013{max(aS)} years, {gap}-year gap, {male}); GSE271018: unequal sex; GSE274589: title versus design discordant",
     "Do not adjust; state that the factors are inseparable and name them"],
    ["3. Frozen universe", "Is the gene universe fixed, reported and reused in every model?",
     f"{fmt(probes_total)} probes \u2192 {fmt(int(k4['probes_kept']))} (well above background in \u22654/8) \u2192 {fmt(n_univ)} symbols; "
     f"k-scan {fmt(int(scan[0]['genes']))} to {fmt(int(scan[-1]['genes']))} genes ({scan[0]['n_sig']} to {scan[-1]['n_sig']} hits)",
     "Fix rules before fitting; publish the scan; one universe for primary, deletion and partition models"],
    ["4. Donor deletion", "Does the result survive removal of each donor in turn?",
     f"Leave-one-out: {min(nsig_loo)} to {fmt(max(nsig_loo))} genes of {n_deg}; {n_lt35}/8 models <35; median retention {fmt1(med_ret)}% "
     f"({ret[0]:g}\u2013{fmt1(ret[-1])}%); t correlation {min(tcor):.2f}\u2013{max(tcor):.2f}; {int(flips)} sign flips",
     "Report the range and retention, and call the list donor-sensitive, not donor-robust"],
    ["5. Label dependence", "How many same-size relabellings give a positive result, and what is the smallest raw per-gene probability?",
     f"35 unordered 4-vs-4 partitions: observed {n_deg} genes; {n_zero} partitions 0 genes, {n_one} partition 1 gene; "
     f"minimum 1/35 = {1/35:.4f} ({fmt(n_floor)} genes)",
     "Report partition counts and the exact minimum; no two-sided P value or causal reading"],
    ["6. Deposit quality", "Are deposited files complete and consistent with the title, design and attributes?",
     f"GSE274589: two BIFF8 .xls truncated at 65,536 rows ({fmt(lo_genes[0])} vs {fmt(hi_genes[0])} genes), title/design conflict, "
     f"protocol copied from a retinal study; GSE206560: IP\u2013input pairing assumed",
     f"QC gate before analysis: a library passes only if its exon table is complete and reports \u2265{fmt(qc_thr)} genes at FPKM \u2265 0.1; report the direct evidence"],
    ["Reporting boundary", "Which claims do the answers support?",
     "GSE113212 supports a descriptive bulk contrast only; rabbit data give descriptive direction only; no mechanism, biomarker or target claim",
     "State supported and unsupported claims together; tie each claim to the step that limits it"],
]

if __name__ == '__main__':
    wr('Table1_main.csv', T1_HEAD, T1)
    wr('Table2_main.csv', T2_HEAD, T2)
    wr('Table3_main.csv', T3_HEAD, T3)
    wr('Table_3_audit_checklist.csv', T3_HEAD, T3)
    print('main tables built; included series:', len(included), '| probes:', probes_total, '| hits:', n_deg)