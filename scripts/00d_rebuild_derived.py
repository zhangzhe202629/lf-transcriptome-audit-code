# -*- coding: utf-8 -*-
"""Step 00d - provenance check / rebuild of the shipped derived inputs in data/.

Two of the six shipped derived inputs can be rebuilt from downloaded primary GEO files and are
checked here (run when the corresponding primary file is present; skipped otherwise):

  data/GSE113212_probe_ids.txt
      Probe column of the GSE113212 series matrix (LF line endings, enforced by .gitattributes).
      Rebuilt byte-for-byte from data/GSE113212_series_matrix.txt.gz and checked against the
      pinned SHA-256 -> exit 1 on mismatch.
  data/GSE205215_Control_vs_ISC.csv
      Subset of the deposited GSE205215 workbook (sheet diff_Control_ISC.txt): Geneid, Length,
      log2FC = "log2 fold change", p = p.value, q = q.value, rank, estimatedDEG, C1-C3 = Control1-3,
      I1-I3 = ISC1-3, Ave_cont = Ave.cont, Ave_ISC = Ave.unstable. Rebuilt from
      data/GSE205215_tmm_Control_vs_ISC.xlsx and compared column-by-column (numeric tolerance
      1e-9 relative; Inf/NA must agree). The archived CSV was written with R's 15-significant-digit
      number formatting, so the rebuilt file is value-identical but not byte-identical; the value
      comparison must pass for this script to exit 0.

The other four shipped derived inputs are external-resource snapshots that cannot be rebuilt
byte-identically because they capture the state of an online resource at a fixed release:
  data/GPL17077_annot.tsv            probe annotation of GEO platform GPL17077
  data/bm_q1_symbols.tsv             Ensembl BioMart release 116 export (human symbols)
  data/bm_q2_rabbit.tsv              Ensembl BioMart release 116 export (human-rabbit orthology)
  data/bm_q3_rabbit_symbols.tsv      Ensembl BioMart release 116 export (rabbit symbols)
They are pinned by byte size and SHA-256 in scripts/00b_download_inputs.py (DERIVED_SHA) and
verified on every run.

Usage:  python scripts/00d_rebuild_derived.py
Exit codes: 0 ok / nothing to check, 1 rebuilt content differs.
"""
import gzip
import hashlib
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def rebuild_probe_ids():
    src = os.path.join(DATA, 'GSE113212_series_matrix.txt.gz')
    tgt = os.path.join(DATA, 'GSE113212_probe_ids.txt')
    if not os.path.exists(src):
        print('00d probe ids: primary file missing, skipped (run 00b --download)')
        return True
    with gzip.open(src, 'rt', encoding='utf-8', errors='replace') as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith('!series_matrix_table_begin')) + 1
    ids = []
    for l in lines[start:]:
        if l.startswith('!series_matrix_table_end'):
            break
        if not l.strip() or l.startswith('"ID_REF"'):
            continue
        ids.append(l.split('\t')[0].strip('"'))
    raw = ('\n'.join(ids) + '\n').encode('utf-8')
    got = sha256_bytes(raw)
    ref = open(tgt, 'rb').read()
    if got != sha256_bytes(ref):
        print(f'00d probe ids: MISMATCH rebuilt {len(raw)} bytes sha {got} vs archived {len(ref)} bytes')
        return False
    print(f'00d probe ids: OK rebuilt byte-identically from series matrix ({len(ids)} probes, sha256 {got})')
    return True


def rebuild_rabbit_csv():
    import pandas as pd
    src = os.path.join(DATA, 'GSE205215_tmm_Control_vs_ISC.xlsx')
    tgt = os.path.join(DATA, 'GSE205215_Control_vs_ISC.csv')
    if not os.path.exists(src):
        print('00d rabbit csv: primary xlsx missing, skipped (run 00b --download)')
        return True
    df = pd.read_excel(src, sheet_name='diff_Control_ISC.txt', engine='openpyxl')
    cols = {'Geneid': 'Geneid', 'Length': 'Length', 'log2 fold change': 'log2FC', 'p.value': 'p',
            'q.value': 'q', 'rank': 'rank', 'estimatedDEG': 'estimatedDEG',
            'Control1': 'C1', 'Control2': 'C2', 'Control3': 'C3',
            'ISC1': 'I1', 'ISC2': 'I2', 'ISC3': 'I3', 'Ave.cont': 'Ave_cont', 'Ave.unstable': 'Ave_ISC'}
    new = df[list(cols)].rename(columns=cols)
    old = pd.read_csv(tgt)
    if list(old.columns) != list(new.columns) or old.shape != new.shape:
        print('00d rabbit csv: SHAPE/COLUMN MISMATCH', old.shape, new.shape)
        return False
    import numpy as np
    bad = []
    for c in old.columns:
        if c == 'Geneid':
            a, b = old[c].fillna('').astype(str), new[c].fillna('').astype(str)
            if not (a == b).all():
                bad.append(c)
            continue
        # every remaining column is numeric; the archived CSV stores Inf as text and some values may be blank
        a = pd.to_numeric(old[c], errors='coerce').astype(float)
        b = pd.to_numeric(new[c], errors='coerce').astype(float)
        if not ((a.isna() == b.isna()).all()):
            bad.append(c)
            continue
        both = ~a.isna()
        inf_a, inf_b = np.isinf(a[both]), np.isinf(b[both])
        if not ((inf_a == inf_b).all() and (np.sign(a[both][inf_a]) == np.sign(b[both][inf_b])).all()):
            bad.append(c)
            continue
        fin = both & ~np.isinf(a) & ~np.isinf(b)
        if not (((a[fin] - b[fin]).abs() <= 1e-9 * b[fin].abs().clip(lower=1)).all()):
            bad.append(c)
    if bad:
        print('00d rabbit csv: VALUE MISMATCH in columns', bad)
        return False
    print(f'00d rabbit csv: OK value-identical to archived CSV ({len(new)} genes x {new.shape[1]} columns; '
          'archived CSV is R 15-digit formatting, not byte-identical)')
    return True


def main():
    ok = rebuild_probe_ids()
    ok &= rebuild_rabbit_csv()
    print('00d: derived-input rebuild checks ' + ('PASSED' if ok else 'FAILED'))
    print('00d: GPL17077_annot.tsv and bm_q1/q2/q3.tsv are external-resource snapshots pinned by SHA-256 in 00b (not rebuilt)')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()