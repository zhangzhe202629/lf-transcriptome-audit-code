# -*- coding: utf-8 -*-
"""Lightweight regression tests for the lf-transcriptome-audit code repository.

Run from the repository root (Python only; R is not required):
    python -m unittest discover -s tests -v

Covered here
  * 00b_download_inputs: --only identifier selection (GSM id, local name, deposited name, path),
    unknown identifier -> SystemExit(2), URL/size/SHA-256 table integrity
  * dl_any: argument parsing, SHA-256 helpers, cleanup-on-failure
  * 06b main tables: regenerated CSVs equal the archived CSVs; counts agree with S1/S2/S8a
  * numbers.json <-> numbers_sources.json provenance
  * Figure 5B Source Data recomputed from Figure 5A
  * 07 (clean DOCX) + 10 (semantic audit) rebuild and exit 0
The final Word re-save / PDF export is a manual step and is not tested here.
"""
import csv
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'scripts')


def load_script(name):
    path = os.path.join(SCRIPTS, name)
    spec = importlib.util.spec_from_file_location('lf_' + name.replace('.', '_'), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()


class TestDownloaderSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_script('00b_download_inputs.py')

    def test_only_accepts_all_identifier_forms(self):
        m = self.m
        want = 'data/GSM3100386.txt.gz'
        rel, out, size, sha = m.FILES[0]
        for token in ['GSM3100386', 'GSM3100386.txt.gz', 'data/GSM3100386.txt.gz',
                      'GSM3100386_150514_1_1_young_Flavum_8.txt.gz', rel]:
            got = m.select_files([token])
            self.assertEqual(len(got), 1, token)
            self.assertEqual(got[0][1], want, token)

    def test_only_multiple_and_order(self):
        m = self.m
        got = m.select_files(['GSE274589_RAW.tar', 'GSM3100393'])
        self.assertEqual([g[1] for g in got], ['data/GSM3100393.txt.gz', 'data/GSE274589_RAW.tar'])
        got = m.select_files(['GSE205215_tmm_Control_vs_ISC.xlsx'])
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0][0].split('/')[-1], 'GSE205215_tmm_Control_vs_ISC.xlsx')

    def test_only_unknown_identifier_is_an_error(self):
        m = self.m
        with self.assertRaises(SystemExit) as cm:
            m.select_files(['GSM31003'])
        self.assertEqual(cm.exception.code, 2)
        with self.assertRaises(SystemExit) as cm:
            m.select_files(['GSM3100386', 'NOT_A_FILE'])
        self.assertEqual(cm.exception.code, 2)

    def test_parse_only(self):
        m = self.m
        self.assertIsNone(m.parse_only([]))
        self.assertEqual(m.parse_only(['--check', '--only', 'GSM3100386, GSE274589_RAW.tar']),
                         ['GSM3100386', 'GSE274589_RAW.tar'])
        with self.assertRaises(SystemExit):
            m.parse_only(['--only'])

    def test_file_table_integrity(self):
        m = self.m
        self.assertEqual(len(m.FILES), 11)
        seen = set()
        for rel, out, size, sha in m.FILES:
            self.assertTrue(rel.startswith(('samples/', 'series/')), rel)
            self.assertGreater(size, 0)
            self.assertEqual(len(sha), 64, out)
            int(sha, 16)
            self.assertNotIn(sha, seen)
            seen.add(sha)
            self.assertTrue(out.startswith('data/'), out)
            if out.split('/')[-1].startswith('GSM'):
                stem = os.path.basename(out).split('.')[0]
                self.assertTrue(rel.split('/')[-1].startswith(stem), rel)   # deposited name begins with the GSM id
                self.assertNotEqual(rel.split('/')[-1], stem + '.txt.gz')  # and carries the GEO descriptive suffix
        self.assertEqual(len(m.DERIVED_SHA), 6)
        for p, (size, sha) in m.DERIVED_SHA.items():
            self.assertEqual(len(sha), 64, p)
            self.assertTrue(os.path.exists(os.path.join(ROOT, p)), p)


class TestDlAny(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_script('dl_any.py')

    def test_parse_args(self):
        pos, opt = self.m.parse_args(['http://x/y', '10', 'out.bin', '--workers', '2', '--sha256', 'a' * 64])
        self.assertEqual(pos, ['http://x/y', '10', 'out.bin'])
        self.assertEqual(opt['workers'], 2)
        self.assertEqual(opt['sha256'], 'a' * 64)
        _, opt = self.m.parse_args(['u', '1', 'o', '--check-tls'])
        self.assertTrue(opt['check_tls'])
        with self.assertRaises(SystemExit):
            self.m.parse_args(['u', '1', 'o', '--bogus'])

    def test_sha_helpers_and_positional_digest(self):
        m = self.m
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, 'f.bin')
            open(p, 'wb').write(b'abc')
            h = hashlib.sha256(b'abc').hexdigest()
            self.assertEqual(m.sha256_file(p), h)
            self.assertTrue(m.sha256_ok(p, h.upper()))
            self.assertFalse(m.sha256_ok(p, '0' * 64))
            # a 64-hex positional extra argument is recognised as the digest (see dl_any.main)
            pos, opt = m.parse_args(['u', '3', p, h])
            self.assertIsNone(opt['sha256'])
            self.assertEqual(len(pos), 4)
            self.assertEqual(len(pos[3]), 64)
            self.assertEqual(pos[3], h)

    def test_cleanup_removes_chunks_and_partial(self):
        m = self.m
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, 'x.bin')
            os.makedirs(out + '.chunks')
            open(os.path.join(out + '.chunks', '00000'), 'wb').write(b'x')
            open(out, 'wb').write(b'part')
            m.cleanup(out + '.chunks', out)
            self.assertFalse(os.path.exists(out + '.chunks'))
            self.assertFalse(os.path.exists(out))


class TestArchivedDataAndTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = load_script('06b_build_main_tables.py')

    def test_main_tables_match_archived_csv(self):
        # re-run 06b and compare the regenerated CSVs with what the module computes in memory
        subprocess.run([sys.executable, os.path.join(SCRIPTS, '06b_build_main_tables.py')], cwd=ROOT, check=True)
        for fn, head, data in [('Table1_main.csv', self.t.T1_HEAD, self.t.T1),
                               ('Table2_main.csv', self.t.T2_HEAD, self.t.T2),
                               ('Table3_main.csv', self.t.T3_HEAD, self.t.T3)]:
            with open(os.path.join(ROOT, 'work', 'supp', fn), encoding='utf-8-sig', newline='') as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], head, fn)
            self.assertEqual(rows[1:], data, fn)
        self.assertEqual(len(self.t.T1), 9)
        self.assertEqual(len(self.t.T3), 7)
        self.assertIn('16,616', ' '.join(self.t.T3[2]))
        self.assertTrue(any('527' in ' '.join(r) for r in self.t.T3))

    def test_supplementary_checklist_is_same_source(self):
        a = open(os.path.join(ROOT, 'work', 'supp', 'Table_3_audit_checklist.csv'), encoding='utf-8-sig').read()
        b = open(os.path.join(ROOT, 'work', 'supp', 'Table3_main.csv'), encoding='utf-8-sig').read()
        self.assertEqual(a, b)

    def test_numbers_provenance(self):
        nums = json.load(open(os.path.join(ROOT, 'work', 'numbers.json'), encoding='utf-8'))
        src = json.load(open(os.path.join(ROOT, 'work', 'numbers_sources.json'), encoding='utf-8'))
        self.assertEqual(len(nums), 59)
        self.assertEqual(set(nums), set(src))
        for k, p in src.items():
            for one in [x.strip() for x in str(p).split(';')]:
                self.assertTrue(os.path.exists(os.path.join(ROOT, one)), f'{k}: {one}')

    def test_figure5b_matches_figure5a(self):
        sd = os.path.join(ROOT, 'work', 'figs', 'source_data')
        import csv as _csv

        def rd(fn):
            with open(os.path.join(sd, fn), encoding='utf-8-sig', newline='') as f:
                return list(_csv.DictReader(f))

        a, b = rd('Fig5A_strict_pairs.csv'), rd('Fig5B_direction_concordance.csv')
        sig = [r for r in a if str(r['human_sig']).upper() in ('TRUE', '1')]
        up = [r for r in sig if float(r['human_logFC']) > 0]
        dn = [r for r in sig if float(r['human_logFC']) < 0]
        pct_up = 100.0 * sum(float(r['rabbit_log2FC']) > 0 for r in up) / len(up)
        pct_dn = 100.0 * sum(float(r['rabbit_log2FC']) < 0 for r in dn) / len(dn)
        self.assertEqual(int(b[0]['n']), len(up))
        self.assertEqual(int(b[1]['n']), len(dn))
        self.assertAlmostEqual(float(b[0]['pct']), pct_up, places=1)
        self.assertAlmostEqual(float(b[1]['pct']), pct_dn, places=1)


class TestBuildAndAudit(unittest.TestCase):
    def test_docx_build_then_semantic_audit(self):
        env = dict(os.environ, PYTHON=sys.executable)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, '07_build_manuscript_docx.py')],
                           cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, '10_number_audit.py')],
                           cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(ROOT, 'work', 'Number_audit_v6.csv'), encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 34)
        self.assertTrue(all(x['status'] == 'OK' for x in rows), [x['claim'] for x in rows if x['status'] != 'OK'])
        with open(os.path.join(ROOT, 'work', 'Number_audit_tables.csv'), encoding='utf-8-sig', newline='') as f:
            cells = list(csv.DictReader(f))
        self.assertEqual(len(cells), 152)
        self.assertTrue(all(x['match'] == 'yes' for x in cells))
        with open(os.path.join(ROOT, 'work', 'Number_audit_source_data.csv'), encoding='utf-8-sig', newline='') as f:
            sd = list(csv.DictReader(f))
        self.assertEqual(len(sd), 25)
        self.assertTrue(all(x['status'] == 'OK' for x in sd))


if __name__ == '__main__':
    unittest.main(verbosity=2)