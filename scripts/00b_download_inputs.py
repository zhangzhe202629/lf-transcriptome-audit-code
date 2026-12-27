# -*- coding: utf-8 -*-
"""Step 00b - verify and (if needed) download the raw public inputs.

The repository ships the small derived inputs (probe ids, GPL17077 annotation, BioMart exports,
GSE205215 counts table) and the metadata extracts in meta/.  This script handles the 11 large
primary files from NCBI GEO HTTPS:

  data/GSM3100386.txt.gz ... GSM3100393.txt.gz   8 Agilent raw files, GSE113212
  data/GSE113212_series_matrix.txt.gz             series matrix (also shipped)
  data/GSE274589_RAW.tar                          6 deposited .xls exon tables
  data/GSE205215_tmm_Control_vs_ISC.xlsx          deposited rabbit result table

Every file (downloaded or already present) is verified by byte size **and SHA-256** before the
pipeline uses it; the six shipped derived inputs are verified by size and SHA-256 as well.
GEO stores the GSE113212 raw files under descriptive names (for example
GSM3100386_150514_1_1_young_Flavum_8.txt.gz); after download each is stored locally as
data/GSM31003xx.txt.gz, the short name the analysis scripts read.  Downloads use
scripts/dl_any.py (pure Python, Range blocks, SHA-256 checked, resumable, cleans up on failure).

Usage:
    python scripts/00b_download_inputs.py                 # verify everything; download what is missing/mismatched
    python scripts/00b_download_inputs.py --check         # verify only (size + SHA-256), never downloads
    python scripts/00b_download_inputs.py --verify        # same as --check
    python scripts/00b_download_inputs.py --shipped       # verify only the 7 files shipped in data/ (CI / offline checkout)
    python scripts/00b_download_inputs.py --only GSM3100386,GSE274589_RAW.tar
           # subset by GSM/GSE id, local name (GSM3100386.txt.gz), deposited file name, or path in data/;
           # an identifier that matches nothing is an error (exit 2)
Exit codes: 0 ok, 1 missing/mismatch/download failure, 2 bad --only identifier.
"""
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
FTP = 'https://ftp.ncbi.nlm.nih.gov/geo'

# (URL relative to FTP, local path, size in bytes, SHA-256 of the GEO file as downloaded)
FILES = [
    ('samples/GSM3100nnn/GSM3100386/suppl/GSM3100386_150514_1_1_young_Flavum_8.txt.gz',
     'data/GSM3100386.txt.gz', 3222126,
     'e14c944dcdba3befea5f408aaa35d4f0ff074f2c368fb83bcf98202066f43412'),
    ('samples/GSM3100nnn/GSM3100387/suppl/GSM3100387_150514_2_1_young_Flavum_19.txt.gz',
     'data/GSM3100387.txt.gz', 3219281,
     '93ec8c7e30c7a0b63d7626692c9145b653f4f895169ef6cfd82827376d44a01c'),
    ('samples/GSM3100nnn/GSM3100388/suppl/GSM3100388_150514_2_2_young_Flavum_12.txt.gz',
     'data/GSM3100388.txt.gz', 3222220,
     'fc124f5fc169d1c986baf745248cd15cebddc68ddd976418eb506edf35630138'),
    ('samples/GSM3100nnn/GSM3100389/suppl/GSM3100389_150514_2_4_young_Flavum_23.txt.gz',
     'data/GSM3100389.txt.gz', 3190214,
     '2a7309aee5757665a6553ed650d7acc1216afa9ede6932ff7b07d63f7c53770c'),
    ('samples/GSM3100nnn/GSM3100390/suppl/GSM3100390_150514_1_2_old_Flavum_10.txt.gz',
     'data/GSM3100390.txt.gz', 3220987,
     '576c03bbdf1beb3d89aded48453e37e7eb849f911356fe639df4db77af46528d'),
    ('samples/GSM3100nnn/GSM3100391/suppl/GSM3100391_150514_1_3_old_Flavum_16.txt.gz',
     'data/GSM3100391.txt.gz', 3187068,
     '6dbe5ebeeee9e9ea642a49a8d7b503114d4203f581b11b4ac3280e62f421ff8d'),
    ('samples/GSM3100nnn/GSM3100392/suppl/GSM3100392_150514_1_4_old_Flavum_18.txt.gz',
     'data/GSM3100392.txt.gz', 3198535,
     '3ea17957981b96f96e7181079a4f0d64f9482632d73725481d41f60b8d643427'),
    ('samples/GSM3100nnn/GSM3100393/suppl/GSM3100393_150514_2_3_old_Flavum_20.txt.gz',
     'data/GSM3100393.txt.gz', 3190436,
     '5677038ebd222ccf00e3f8b37ac7323876d18a29ec9d29603915d94635096be1'),
    ('series/GSE113nnn/GSE113212/matrix/GSE113212_series_matrix.txt.gz',
     'data/GSE113212_series_matrix.txt.gz', 589130,
     'f2705b96f6f2ffc2deab6d7def1ad026c2774c1956e8be7c5018db5c37ed5be7'),
    ('series/GSE274nnn/GSE274589/suppl/GSE274589_RAW.tar',
     'data/GSE274589_RAW.tar', 37427200,
     '3a50273c5c6cfe9ab33e8719bf07b83551426f5b5cd56b699e254402f82bb471'),
    ('series/GSE205nnn/GSE205215/suppl/GSE205215_tmm_Control_vs_ISC.xlsx',
     'data/GSE205215_tmm_Control_vs_ISC.xlsx', 7232990,
     '147cf62826b958612efdc607b75b83a7fc2a4ebe8b0315c560206664ebcb5bc4'),
]

# Shipped derived inputs (not downloaded): local path -> (size, SHA-256) for the v6 release
DERIVED_SHA = {
    'data/GSE113212_probe_ids.txt': (512822, '1e2a12b757790ad211b569e6bce94ce654c0e71d090719428df6b5532ee6564c'),
    'data/GPL17077_annot.tsv': (3204244, '6449c00a713038169dc5fc651c9a34766516059ce8c70be0b345dd1b46e4a5c6'),
    'data/bm_q1_symbols.tsv': (1789365, '86fb3e05dbacf0ad6bfae7a1dac48d572ad623665e09463d21b75bc2aacdf9f2'),
    'data/bm_q2_rabbit.tsv': (2560491, '1df84be2445d9d5b6ca6a4ecbab6ffe36c781722f77544736922d89cb499e572'),
    'data/bm_q3_rabbit_symbols.tsv': (1184334, '198f8d4754d34c7231a047e7e6beeca1f93d45089e435203cb1c9b73def6c27f'),
    'data/GSE205215_Control_vs_ISC.csv': (3648023, 'a38b29600dcf22a15f67900110ffa7ced598f188bc01ca3d75f12d8ae6d7da41'),
}
DERIVED = list(DERIVED_SHA)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()


def file_keys(rel, out):
    """All identifiers accepted by --only for one input."""
    urlname = rel.split('/')[-1]
    base = os.path.basename(out)
    stem = base.split('.')[0]
    return {out, base, stem, rel, urlname}


def select_files(only):
    """Return the subset of FILES selected by an iterable of identifiers.

    Raises SystemExit(2) if any identifier matches nothing, so typos never silently select zero files.
    """
    tokens = set(only)
    chosen, hit = [], set()
    for entry in FILES:
        keys = file_keys(entry[0], entry[1])
        m = keys & tokens
        if m:
            chosen.append(entry)
            hit |= m
    unknown = tokens - hit
    if unknown:
        valid = sorted({k for e in FILES for k in (os.path.basename(e[1]).split('.')[0], os.path.basename(e[1]))})
        print('--only: no input matches ' + ', '.join(sorted(unknown)) +
              '\n  valid ids include: ' + ', '.join(valid), file=sys.stderr)
        raise SystemExit(2)
    return chosen


def file_good(p, size, sha):
    if not os.path.exists(p) or os.path.getsize(p) != size:
        return False
    return sha256_file(p).lower() == sha.lower()


def status(files=None, derived=True):
    ok = True
    for rel, out, size, sha in (FILES if files is None else files):
        p = os.path.join(ROOT, out)
        cur = os.path.getsize(p) if os.path.exists(p) else -1
        good = file_good(p, size, sha)
        ok &= good
        state = 'OK  ' if good else ('SIZE' if cur > 0 and cur != size else 'MISS')
        print(f'{state} {out}  {cur} / {size}  sha256 '
              f'{"verified" if good else ("MISMATCH" if cur == size else "unavailable")}')
    if derived:
        for out, (size, sha) in DERIVED_SHA.items():
            p = os.path.join(ROOT, out)
            good = file_good(p, size, sha)
            ok &= good
            print(f'{"OK  " if good else "FAIL"} {out}  {os.path.getsize(p) if os.path.exists(p) else -1} / {size}  '
                  f'sha256 {"verified" if good else "FAILED"}')
    return ok


def parse_only(args):
    for i, a in enumerate(args):
        if a == '--only':
            if i + 1 >= len(args):
                raise SystemExit('--only needs a comma-separated list')
            vals = [x.strip() for x in args[i + 1].split(',') if x.strip()]
            if not vals:
                raise SystemExit('--only needs at least one identifier')
            return vals
    return None


def main():
    args = sys.argv[1:]
    check = '--check' in args or '--verify' in args
    shipped = '--shipped' in args
    only = parse_only(args)
    if shipped:
        if only is not None:
            raise SystemExit('--shipped cannot be combined with --only')
        files = [e for e in FILES if os.path.basename(e[1]) == 'GSE113212_series_matrix.txt.gz']
        sys.exit(0 if status(files, derived=True) else 1)
    files = select_files(only) if only is not None else FILES
    # --check/--verify: verify selected raw files; verify derived files only when checking everything
    all_ok = status(files, derived=(only is None))
    if check:
        sys.exit(0 if all_ok else 1)
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    dl = os.path.join(HERE, 'dl_any.py')
    for rel, out, size, sha in files:
        p = os.path.join(ROOT, out)
        if file_good(p, size, sha):
            continue
        url = f'{FTP}/{rel}'
        print('download', url, '->', out, f'({size} bytes)')
        r = subprocess.run([sys.executable, dl, url, str(size), p, '--sha256', sha, '--workers', '4'])
        if r.returncode != 0 or not file_good(p, size, sha):
            raise SystemExit(f'download failed or verification mismatch: {out} (dl_any exit {r.returncode})')
    if only is None:
        missing_derived = [k for k, (s, h) in DERIVED_SHA.items() if not file_good(os.path.join(ROOT, k), s, h)]
        if missing_derived:
            raise SystemExit('shipped derived inputs missing or altered: ' + ', '.join(missing_derived))
    print('all requested inputs present and verified (size + SHA-256); run scripts/00c_inventory_tables.py next')


if __name__ == '__main__':
    main()