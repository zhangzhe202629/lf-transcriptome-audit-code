# -*- coding: utf-8 -*-
"""Step 00c - build the inventory tables S1, S2a, S2b, S8a, S8b from archived GEO/SRA records.

Inputs (all in the repository):
  meta/gds_esummary.json            GSE records (E-utilities esummary; refreshed by 00_search_geo.py)
  meta/series_matrix_samples.json   sample accessions (archive index)
  meta/<GSE>_series_matrix.txt.gz   series matrix headers for 7 of the 8 series (sample metadata lines)
  data/GSE113212_series_matrix.txt.gz   GSE113212 series matrix (shipped)
  meta/sra_GSE*_parsed.json         parsed SRA records (experiment accession, title, attributes, spots)
  meta/sra289694.xml                SRA experiment packages for GSE289694 (57 libraries)
Outputs:
  work/supp/S1_search_log.csv             GEO search log (query, inclusion decision)
  work/supp/S2a_GSE113212_samples.csv     GSE113212 sample metadata
  work/supp/S2b_other_series_samples.csv  sample metadata + SRA experiment / spots, other 7 series
  work/supp/S8a_GSE289694_inventory.csv   GSE289694 inventory (57 libraries)
  work/supp/S8b_GSE289693_inventory.csv   GSE289693 inventory (26 run entries)
Step 08 converts these into the published Supplementary Table names.
"""
import json, os, csv, gzip, re
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
os.makedirs('work/supp', exist_ok=True)
summ = json.load(open('meta/gds_esummary.json', encoding='utf-8'))


def w(name, header, rows):
    with open(f'work/supp/{name}', 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f); wr.writerow(header); wr.writerows(rows)
    print('wrote', name, len(rows), 'rows')


# ---------------- S1: search log -----------------
order = ['GSE113212', 'GSE271018', 'GSE267819', 'GSE294458', 'GSE274589', 'GSE205215',
         'GSE204798', 'GSE206560', 'GSE289693', 'GSE289694']
included_reason = {
    'GSE113212': 'Included; primary bulk LF comparison (4 young LDH vs 4 elderly LSS; Agilent array); used for re-analysis.',
    'GSE271018': 'Included; human spinal ligament scRNA-seq (3 trauma vs 6 degenerative donors); limited pseudobulk contrast, otherwise descriptive.',
    'GSE267819': 'Included; human LFH scRNA-seq, 3 donors, no control; descriptive inventory only.',
    'GSE294458': 'Included; human LF scRNA-seq, 1 LSS and 1 LDH donor; descriptive only (n = 1 per group).',
    'GSE274589': 'Included; cultured human LF cells, 6 libraries; series title (RMRP/GSDMD/Gli1) and overall design (Gli1 overexpression) disagree; QC-limited in vitro perturbation.',
    'GSE205215': 'Included; rabbit LF mechanical-load RNA-seq, 9 libraries (3 sham, 3 fused, 3 ISC); descriptive direction comparison only.',
    'GSE204798': 'Included; rabbit LF short-term mechanical-load array, 4 arrays; animal identities and repeated-level structure not documented; descriptive only.',
    'GSE206560': 'Included; human LF m6A-circRNA IP/input, 12 libraries (6 pairs, ossified vs non-ossified); paired fractions, ossification phenotype.',
    'GSE289693': 'Excluded; lineage-tracing amplicon sequencing (26 entries, mouse Achilles tendon); not transcriptomic abundance.',
    'GSE289694': 'Included; human/mouse sorted tendon-ligament RNA-seq, 57 libraries (TLSC/TLPC/tenocyte); experimental cell-population resource, not a matched LFH case-control cohort.',
}
rows = []
for a in order:
    v = summ[a]
    rows.append([a, v.get('title', '').strip(), v.get('gdstype', ''), v.get('taxon', ''),
                 'GPL' + str(v.get('gpl', '')), v.get('n_samples', ''), v.get('seriestitle', '').strip(),
                 'Excluded' if a == 'GSE289693' else 'Included', included_reason[a]])
w('S1_search_log.csv', ['GEO_series', 'GEO_title', 'GEO_type', 'Organism', 'Platform', 'GEO_entries',
                        'Series_title', 'Included', 'Reason_or_role'], rows)

# ---------------- S2: sample inventory -----------------
sm = json.load(open('meta/series_matrix_samples.json', encoding='utf-8'))


def parse_matrix(g):
    d = {'series': g}
    for l in gzip.open(f'meta/{g}_series_matrix.txt.gz', 'rt', encoding='utf-8', errors='replace'):
        k = l.split('\t')[0]
        if k in ('!Sample_geo_accession', '!Sample_title', '!Sample_source_name_ch1', '!Sample_organism_ch1',
                 '!Sample_characteristics_ch1', '!Sample_description', '!Sample_molecule_ch1'):
            vals = [v.strip('"') for v in l.rstrip('\n').split('\t')[1:]]
            d.setdefault(k, []).append(vals)
    return d


# SRA records by GSM
sra_by_gsm = {}
sra_by_title = {}
for f in ['meta/sra_GSE206560_parsed.json', 'meta/sra_GSE267819_parsed.json', 'meta/sra_GSE271018_parsed.json',
          'meta/sra_GSE274589_parsed.json', 'meta/sra_GSE289693_parsed.json', 'meta/sra_GSE294458_parsed.json',
          'meta/sra_GSE205215_parsed.json']:
    for r in json.load(open(f, encoding='utf-8')):
        m = re.search(r'GSM\d+', r.get('title', ''))
        if m:
            sra_by_gsm[m.group(0)] = r
        if r.get('sample_title'):
            sra_by_title[r['sample_title'].strip()] = r
root = ET.parse('meta/sra289694.xml').getroot()
for pkg in root.findall('EXPERIMENT_PACKAGE'):
    exp = pkg.find('EXPERIMENT'); title = exp.findtext('TITLE') or ''
    m = re.search(r'GSM\d+', title)
    sample = pkg.find('SAMPLE')
    attrs = {x.findtext('TAG'): x.findtext('VALUE') for x in sample.findall('SAMPLE_ATTRIBUTES/SAMPLE_ATTRIBUTE')}
    r0 = pkg.find('RUN_SET/RUN')
    rec = dict(acc=exp.get('accession'), title=title, attrs=attrs,
               spots=(r0.get('total_spots') if r0 is not None else ''))
    if m:
        sra_by_gsm[m.group(0)] = rec

# GSE113212
rows = []
gs113 = []
for l in gzip.open('data/GSE113212_series_matrix.txt.gz', 'rt', encoding='utf-8', errors='replace'):
    k = l.split('\t')[0]
    if k in ('!Sample_geo_accession', '!Sample_title', '!Sample_source_name_ch1', '!Sample_characteristics_ch1'):
        gs113.append((k, [v.strip('"') for v in l.rstrip('\n').split('\t')[1:]]))
acc = [v for k, v in gs113 if k == '!Sample_geo_accession'][0]
ttl = [v for k, v in gs113 if k == '!Sample_title'][0]
src = [v for k, v in gs113 if k == '!Sample_source_name_ch1'][0]
chs = [v for k, v in gs113 if k == '!Sample_characteristics_ch1']
for i, gsm in enumerate(acc):
    ch = '; '.join(c[i] for c in chs)
    rows.append([gsm, ttl[i], src[i], ch, ''])
w('S2a_GSE113212_samples.csv', ['GSM', 'sample_title', 'source_name', 'characteristics', 'note'], rows)

# other series
rows = []
for g in ['GSE205215', 'GSE206560', 'GSE267819', 'GSE271018', 'GSE274589', 'GSE289693', 'GSE294458']:
    d = parse_matrix(g)
    gsms = d['!Sample_geo_accession'][0]; ttl = d['!Sample_title'][0]
    srcs = d['!Sample_source_name_ch1'][0]; orgs = d['!Sample_organism_ch1'][0]
    chs = d.get('!Sample_characteristics_ch1', [])
    for i, gsm in enumerate(gsms):
        ch = [c[i] for c in chs if i < len(c)]
        r = sra_by_gsm.get(gsm) or sra_by_title.get(ttl[i])
        rows.append([g, gsm, ttl[i], orgs[i], srcs[i], ' | '.join(ch),
                     r.get('acc', '') if r else '', r.get('spots', '') if r else ''])
w('S2b_other_series_samples.csv', ['GEO_series', 'GSM', 'sample_title', 'organism', 'source_name',
                                   'characteristics', 'SRA_experiment', 'SRA_spots'], rows)

# GSE289694 sample inventory (57)
rows = []
for pkg in root.findall('EXPERIMENT_PACKAGE'):
    exp = pkg.find('EXPERIMENT'); title = exp.findtext('TITLE') or ''
    m = re.search(r'GSM\d+', title)
    gsm = m.group(0) if m else ''
    name = title.split(':')[1].split(';')[0].strip() if ':' in title else ''
    sample = pkg.find('SAMPLE')
    attrs = {x.findtext('TAG'): x.findtext('VALUE') for x in sample.findall('SAMPLE_ATTRIBUTES/SAMPLE_ATTRIBUTE')}
    r0 = pkg.find('RUN_SET/RUN')
    spots = r0.get('total_spots') if r0 is not None else ''
    sp = 'mouse' if 'Mus musculus' in title else ('human' if 'Homo sapiens' in title else '')
    rows.append([gsm, name, sp, attrs.get('source_name', ''), attrs.get('tissue', ''), attrs.get('cell type', ''),
                 attrs.get('treatment', ''), attrs.get('age', ''), attrs.get('sex', ''), spots])
w('S8a_GSE289694_inventory.csv', ['GSM', 'sample_label', 'species', 'source_name', 'tissue', 'cell_type',
                                  'treatment', 'age', 'sex', 'SRA_spots'], rows)

# GSE289693 inventory (26)
rows = []
for r in json.load(open('meta/sra_GSE289693_parsed.json', encoding='utf-8')):
    row = [r['acc'], r['title'], r['attrs'].get('source_name', ''), r['attrs'].get('tissue', ''), r['attrs'].get('cell type', '')]
    rows.append(row)
w('S8b_GSE289693_inventory.csv', ['SRA_experiment', 'SRA_title', 'source_name', 'tissue', 'cell_type'], rows)
print('done')