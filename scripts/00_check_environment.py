# -*- coding: utf-8 -*-
"""Step 00a - check the R and Python environment before the pipeline starts.

Usage:
    python scripts/00_check_environment.py                 # check Python packages (+ R if Rscript found)
    python scripts/00_check_environment.py --python-only   # skip R
    python scripts/00_check_environment.py --quiet         # print only failures

Exit code 0 = every required package is importable; 1 = something is missing (prints what and the
pip/install line to run).  Rscript is located through the RSCRIPT environment variable, else
`Rscript` on PATH.  The R version is reported but not enforced beyond R >= 4.0.
"""
import importlib
import os
import shutil
import subprocess
import sys

# import name -> (pip distribution, minimum version)
PY_PACKAGES = {
    'docx': ('python-docx', '1.0'),
    'pandas': ('pandas', '1.5'),
    'openpyxl': ('openpyxl', '3.0'),
    'xlrd': ('xlrd', '2.0'),
    'lxml': ('lxml', '4.9'),
}
PY_OPTIONAL = {'certifi': 'current CA bundle (recommended on corporate networks for downloads)'}

R_PACKAGES = ['limma', 'fgsea', 'msigdbr', 'data.table', 'jsonlite', 'ggplot2',
              'patchwork', 'ggrepel', 'scales', 'BiocParallel', 'statmod']

R_MIN = {'limma': '3.50', 'fgsea': '1.20', 'msigdbr': '7.5', 'data.table': '1.14',
         'jsonlite': '1.8', 'ggplot2': '3.4', 'patchwork': '1.1', 'ggrepel': '0.9',
         'scales': '1.2', 'BiocParallel': '1.30', 'statmod': '1.4.5'}


def ver_tuple(v):
    out = []
    for part in str(v).split('.'):
        digits = ''.join(ch for ch in part if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out)


def ge(a, b):
    a, b = ver_tuple(a), ver_tuple(b)
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) >= b + (0,) * (n - len(b))


def pip_name(mod):
    try:
        from importlib import metadata
        return metadata.metadata(mod)['Name']
    except Exception:
        return None


def check_python(quiet=False):
    bad = []
    if sys.version_info < (3, 8):
        bad.append(f'Python {sys.version.split()[0]} is older than 3.8')
    if not quiet:
        print(f'Python {sys.version.split()[0]}  ({sys.executable})')
    for mod, (dist, minv) in PY_PACKAGES.items():
        try:
            m = importlib.import_module(mod)
            v = getattr(m, '__version__', None)
            if v is None:
                try:
                    from importlib import metadata
                    v = metadata.version(dist)
                except Exception:
                    v = 'unknown'
            ok = True if v == 'unknown' else ge(v, minv)
            if not ok:
                bad.append(f'{dist} {v} < {minv}')
            if not quiet:
                print(f'  {"OK  " if ok else "OLD "} python module {mod:<10} {v:<10} (distribution {dist}, needs >= {minv})')
        except Exception as e:
            bad.append(f'missing python module {mod} ({dist}: {e})')
            if not quiet:
                print(f'  MISS python module {mod:<10} -> pip install "{dist}>={minv}"')
    for mod, why in PY_OPTIONAL.items():
        try:
            importlib.import_module(mod)
            if not quiet:
                print(f'  OK   optional {mod} present')
        except Exception:
            if not quiet:
                print(f'  note optional {mod} absent: {why}')
    return bad


def check_r(quiet=False):
    bad = []
    rs = os.environ.get('RSCRIPT') or shutil.which('Rscript') or shutil.which('Rscript.exe')
    if not rs:
        return ['Rscript not found (set RSCRIPT or use --python-only)'], False
    code = (
        "pk <- c('" + "','".join(R_PACKAGES) + "'); "
        "ip <- installed.packages(); "
        "for (p in pk) { if (p %in% rownames(ip)) cat(p, as.character(ip[p,'Version']), '\\n') else cat(p, 'MISSING', '\\n') }; "
        "cat('R_VERSION', as.character(getRversion()), '\\n')"
    )
    try:
        out = subprocess.run([rs, '-e', code], capture_output=True, text=True, timeout=180)
        lines = [l.strip() for l in out.stdout.splitlines() if l.strip()]
    except Exception as e:
        return [f'could not query R packages via {rs}: {e}'], False
    found = {}
    rver = None
    for l in lines:
        t = l.split()
        if len(t) == 2 and t[0] == 'R_VERSION':
            rver = t[1]
        elif len(t) == 2:
            found[t[0]] = t[1]
    if not quiet:
        print(f'R {rver or "unknown"}  ({rs})')
    if rver and not ge(rver, '4.0'):
        bad.append(f'R {rver} < 4.0')
    for p in R_PACKAGES:
        v = found.get(p, 'MISSING')
        if v == 'MISSING':
            bad.append(f'missing R package {p} (>= {R_MIN[p]})')
            if not quiet:
                print(f'  MISS R package {p:<14} -> BiocManager::install("{p}", update = FALSE)')
        else:
            ok = ge(v, R_MIN[p])
            if not ok:
                bad.append(f'R package {p} {v} < {R_MIN[p]}')
            if not quiet:
                print(f'  {"OK  " if ok else "OLD "} R package {p:<14} {v:<10} (needs >= {R_MIN[p]})')
    return bad, True


def main():
    args = sys.argv[1:]
    quiet = '--quiet' in args
    bad = check_python(quiet)
    r_checked = False
    r_available = False
    if '--python-only' not in args:
        bad_r, r_available = check_r(quiet)
        r_checked = True
        bad += bad_r
    if bad:
        print('\nENVIRONMENT CHECK FAILED:')
        for b in bad:
            print('  -', b)
        if r_checked and not r_available:
            print('  hint: run with --python-only to skip the R check, or set RSCRIPT to the Rscript executable')
        print('  Python: python -m pip install -r environment/requirements.txt')
        sys.exit(1)
    print('ENVIRONMENT OK: all required Python' + (' and R' if r_checked else '') + ' packages present')


if __name__ == '__main__':
    main()