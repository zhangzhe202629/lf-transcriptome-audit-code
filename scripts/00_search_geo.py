# -*- coding: utf-8 -*-
"""Step 00 - repeat the GEO search and refresh meta/gds_esummary.json.

Query (verified on 2026-12-27 against E-utilities; returns 10 GSE records):
    ("ligamentum flavum"[All Fields]) AND gse[ETYP]
Databases: NCBI E-utilities esearch (db=gds) -> esummary (retmode=json).
Writes meta/gds_esummary.json with the same fields used by step 00c.
Requires network access.  Usage:
    python scripts/00_search_geo.py            # query, write meta/gds_esummary.json, print records
    python scripts/00_search_geo.py --check    # query and compare with the archived copy only (no write)
"""
import json, os, sys, time, urllib.parse, urllib.request, ssl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUERY = '("ligamentum flavum"[All Fields]) AND gse[ETYP]'
BASE = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils'
CTX = ssl.create_default_context()


def get(url, params, tries=4):
    full = url + '?' + urllib.parse.urlencode(params)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(full, headers={'User-Agent': 'lf-transcriptome-audit/1.0'})
            with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:  # noqa
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f'E-utilities request failed: {url} ({last})')


def main():
    check_only = '--check' in sys.argv
    sr = get(BASE + '/esearch.fcgi', {'db': 'gds', 'term': QUERY, 'retmax': 200, 'retmode': 'json'})
    ids = sr['esearchresult']['idlist']
    print('esearch gds: count =', sr['esearchresult']['count'], '| ids =', len(ids))
    recs = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        es = get(BASE + '/esummary.fcgi', {'db': 'gds', 'id': ','.join(chunk), 'retmode': 'json'})
        for uid in chunk:
            r = es['result'][uid]
            acc = r.get('accession', '')
            if not acc.startswith('GSE'):
                continue  # sample-level (GSM) hits are not series records
            recs[acc] = {
                'uid': uid,
                'accession': acc,
                'gds': r.get('gds', ''),
                'title': r.get('title', ''),
                'summary': r.get('summary', ''),
                'gpl': r.get('gpl', ''),
                'gse': r.get('gse', ''),
                'taxon': r.get('taxon', ''),
                'entrytype': r.get('entrytype', ''),
                'gdstype': r.get('gdstype', ''),
                'pdat': r.get('pdat', ''),
                'suppfile': r.get('suppfile', ''),
                'n_samples': r.get('n_samples', ''),
                'seriestitle': r.get('seriestitle', ''),
                'ftplink': r.get('ftplink', ''),
                'pubmedids': r.get('pubmedids', []),
            }
            time.sleep(0.34)  # NCBI rate limit (3 requests/s)
    print('GSE series records:', len(recs), sorted(recs))
    arch_p = os.path.join(ROOT, 'meta', 'gds_esummary.json')
    if check_only:
        arch = json.load(open(arch_p, encoding='utf-8'))
        same = sorted(arch) == sorted(recs)
        print('archived copy has', len(arch), 'records; identical accession set:', same)
        if not same:
            print('  only archived:', sorted(set(arch) - set(recs)))
            print('  only current :', sorted(set(recs) - set(arch)))
        return
    json.dump(recs, open(arch_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote', arch_p)


if __name__ == '__main__':
    main()