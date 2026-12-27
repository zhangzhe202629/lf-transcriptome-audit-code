# -*- coding: utf-8 -*-
"""Step 08c - refresh MANIFEST.csv, checksums.md5, checksums.sha256 and Supplementary_Files.zip.

Run after the manual Word finalisation of dist/LF_Supplementary_Files/Supplementary-Methods.docx
(Word save + export to Supplementary-Methods.pdf).  It keeps the row counts already recorded in
MANIFEST.csv, recomputes bytes, MD5 and SHA-256 for every file now present in the package folder
(including the exported PDF), adds manifest rows for new files, and rewrites the zip so that the
zip and the folder agree byte for byte.

Usage:  python scripts/08c_finalize_supplementary.py
"""
import hashlib
import os
import shutil
import sys
import zipfile
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, 'dist', 'LF_Supplementary_Files')
ZIP = os.path.join(ROOT, 'dist', 'Supplementary_Files.zip')
CHECK = {'MANIFEST.csv', 'checksums.md5', 'checksums.sha256'}


def digest(path, algo):
    h = hashlib.new(algo)
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not os.path.isdir(PKG):
        sys.exit(f'missing {PKG}; run scripts/08_build_supplementary_package.py first')
    mpath = os.path.join(PKG, 'MANIFEST.csv')
    rows = {}
    if os.path.exists(mpath):
        for _, r in pd.read_csv(mpath, dtype={'file': str}).iterrows():
            rows[r['file']] = '' if pd.isna(r['rows']) else r['rows']
    files = []
    for base, _, fns in os.walk(PKG):
        for fn in fns:
            rel = os.path.relpath(os.path.join(base, fn), PKG).replace('\\', '/')
            if rel in CHECK:
                continue
            files.append(rel)
    files.sort()
    manifest = []
    for rel in files:
        p = os.path.join(PKG, rel)
        manifest.append((rel, rows.get(rel, ''), os.path.getsize(p), digest(p, 'md5')))
    mf = pd.DataFrame(manifest, columns=['file', 'rows', 'bytes', 'md5'])
    mf.to_csv(mpath, index=False)
    with open(os.path.join(PKG, 'checksums.md5'), 'w', encoding='utf-8') as f:
        for r in manifest:
            f.write(f"{r[3]}  {r[0]}\n")
    with open(os.path.join(PKG, 'checksums.sha256'), 'w', encoding='utf-8') as f:
        for r in manifest:
            f.write(f"{digest(os.path.join(PKG, r[0]), 'sha256')}  {r[0]}\n")
    # verify
    for r in manifest:
        p = os.path.join(PKG, r[0])
        assert digest(p, 'md5') == r[3] and os.path.getsize(p) == r[2]
    if os.path.exists(ZIP):
        os.remove(ZIP)
    n = 0
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in files + sorted(CHECK):
            p = os.path.join(PKG, rel)
            z.write(p, 'Supplementary_Files/' + rel)
            n += 1
    print(f'08c: manifest {len(manifest)} files, zip {n} entries, {os.path.getsize(ZIP)} bytes')
    for rel in sorted(CHECK):
        print('  ', rel, os.path.getsize(os.path.join(PKG, rel)), 'bytes')


if __name__ == '__main__':
    main()