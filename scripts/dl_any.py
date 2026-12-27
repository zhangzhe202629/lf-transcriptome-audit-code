# -*- coding: utf-8 -*-
"""Pure-Python chunked downloader with retries, size and SHA-256 verification.

Usage:
    python scripts/dl_any.py URL SIZE OUT [--workers N] [--chunk BYTES] [--sha256 HEX] [--check-tls]

Design notes
  * Uses only the Python standard library (urllib) - no curl, no openssl binary.
  * Downloads HTTP Range blocks into OUT.chunks/ so an interrupted run resumes where it stopped.
  * Each block is requested with "Range: bytes=a-b" and checked for HTTP 206 plus a matching
    Content-Range total, so a server that ignores Range (HTTP 200) is detected rather than
    silently producing a corrupt file.
  * After assembly the file length must equal SIZE; if --sha256 is given (or SIZE is followed by a
    64-hex digest), the SHA-256 of the assembled file must match, otherwise the output is deleted.
  * On any failure the OUT.chunks/ directory and any partial output are removed, so a later run
    starts clean instead of reusing stale blocks.
  * --check-tls performs a single HTTPS HEAD request and exits 0 if a TLS handshake succeeds.

Exit codes: 0 success, 1 download/size failure, 2 TLS handshake failure, 3 SHA-256 mismatch.
"""
import hashlib
import os
import queue
import shutil
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

UA = {'User-Agent': 'lf-audit-downloader/1.0 (Python urllib)'}
lock_full = threading.Lock()
TLS_HINT = ("TLS handshake failed. Python is using its own trust store; install the current CA bundle "
            "(python -m pip install --upgrade certifi) or point SSL_CERT_FILE at your organisation's "
            "PEM bundle, then rerun. Corporate TLS inspection can also cause this error.")


def parse_args(argv):
    opt = {'workers': 4, 'chunk': 131072, 'sha256': None, 'check_tls': False}
    pos = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--check-tls':
            opt['check_tls'] = True
        elif a in ('--workers', '--chunk', '--sha256'):
            i += 1
            if i >= len(argv):
                raise SystemExit(f'{a} needs a value')
            key = a[2:].replace('-', '_')
            opt[key] = argv[i] if key == 'sha256' else int(argv[i])
        elif a.startswith('--'):
            raise SystemExit(f'unknown option {a}')
        else:
            pos.append(a)
        i += 1
    return pos, opt


def ssl_context():
    try:
        import certifi  # optional; used only if present
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def check_tls(url):
    req = urllib.request.Request(url, method='HEAD', headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30, context=ssl_context()) as r:
            print(f'TLS OK  {url}  HTTP {r.status}')
            return 0
    except urllib.error.HTTPError as e:
        print(f'TLS OK (HTTP {e.code} answer received)  {url}')
        return 0
    except (ssl.SSLError, urllib.error.URLError) as e:
        if isinstance(e, urllib.error.URLError) and isinstance(e.reason, ssl.SSLError):
            print(TLS_HINT)
            print(f'  detail: {e.reason}')
            return 2
        print(f'network error before TLS could be confirmed: {e}')
        return 1


def head_size(url):
    req = urllib.request.Request(url, method='HEAD', headers=UA)
    with urllib.request.urlopen(req, timeout=60, context=ssl_context()) as r:
        return int(r.headers.get('Content-Length', 0))


def fetch_range(url, a, b, fn, whole=None, size=None, timeout=90, tries=8):
    """Fetch bytes a-b into fn atomically (write .tmp then rename).

    Returns True on success, 'full' if the server ignored Range and the whole file was saved to
    `whole`, or False after all retries failed.
    """
    want = b - a + 1
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={**UA, 'Range': f'bytes={a}-{b}'})
            with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
                status = r.status
                if status == 206:
                    cr = r.headers.get('Content-Range', '')
                    if cr and '/' in cr and cr.rsplit('/', 1)[-1].strip() not in ('*', str(size)):
                        raise IOError(f'Content-Range total {cr} != {size}')
                    data = r.read()
                    if len(data) != want:
                        raise IOError(f'short block {len(data)} != {want}')
                    tmp = fn + '.tmp'
                    with open(tmp, 'wb') as f:
                        f.write(data)
                    os.replace(tmp, fn)
                    return True
                if status == 200:
                    # server ignored Range: usable only if it returned the entire file in one body
                    if a != 0 or whole is None:
                        raise IOError('server ignored Range (HTTP 200) for a non-first block')
                    h = hashlib.sha256()
                    n = 0
                    tmp = whole + '.tmp'
                    with open(tmp, 'wb') as f, lock_full:
                        while True:
                            blk = r.read(1 << 20)
                            if not blk:
                                break
                            f.write(blk); h.update(blk); n += len(blk)
                    if n != size:
                        os.remove(tmp)
                        raise IOError(f'full body {n} != {size}')
                    os.replace(tmp, whole)
                    return 'full'
                raise IOError(f'unexpected HTTP {status}')
        except ssl.SSLError as e:
            print('TLS error:', e, flush=True)
            time.sleep(min(30, 2 * (t + 1)))
        except Exception as e:
            time.sleep(min(15, 1 + t))
    return False


def cleanup(tmp_dir, out):
    shutil.rmtree(tmp_dir, ignore_errors=True)
    for p in (out, out + '.part'):
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError:
            pass


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()


def sha256_ok(path, expect):
    if not expect:
        return True
    got = sha256_file(path)
    if got.lower() != expect.lower():
        print(f'SHA-256 mismatch for {path}\n  expected {expect.lower()}\n  got      {got}', flush=True)
        return False
    print('SHA-256 OK', got, flush=True)
    return True


def main(argv):
    pos, opt = parse_args(argv)
    if opt['check_tls']:
        if not pos:
            raise SystemExit('usage: dl_any.py URL SIZE OUT ... | dl_any.py URL --check-tls')
        return check_tls(pos[0])
    if len(pos) < 3:
        raise SystemExit(__doc__)
    url, size, out = pos[0], int(pos[1]), pos[2]
    expect = opt['sha256'] or (pos[3] if len(pos) > 3 and len(pos[3]) == 64 else None)
    workers, CHUNK = max(1, opt['workers']), max(1024, opt['chunk'])

    # already complete?
    if os.path.exists(out) and os.path.getsize(out) == size and sha256_ok(out, expect):
        print('already present and verified:', out, flush=True)
        return 0
    if os.path.exists(out) and os.path.getsize(out) == size and not sha256_ok(out, expect):
        cleanup(out + '.chunks', out)

    tmp = out + '.chunks'
    os.makedirs(tmp, exist_ok=True)
    nblocks = (size + CHUNK - 1) // CHUNK
    jobs, full_mode = [], False
    for i in range(nblocks):
        a = i * CHUNK
        b = min(a + CHUNK - 1, size - 1)
        fn = os.path.join(tmp, f'{i:05d}')
        if not (os.path.exists(fn) and os.path.getsize(fn) == b - a + 1):
            jobs.append((a, b, fn))
    print(f'target {out}  {size} bytes  blocks {nblocks}  pending {len(jobs)}  workers {workers}', flush=True)

    q = queue.Queue()
    for j in jobs:
        q.put(j)
    lock = threading.Lock()
    state = {'done': 0, 'fail': 0, 'full': False, 'tls': False}

    def worker():
        while True:
            try:
                a, b, fn = q.get_nowait()
            except queue.Empty:
                return
            res = fetch_range(url, a, b, fn, whole=out + '.part', size=size)
            with lock:
                if res is False:
                    state['fail'] += 1
                    print(f'  block {a}-{b} failed', flush=True)
                else:
                    state['done'] += 1
                    if res == 'full':
                        state['full'] = True
                    if state['done'] % 25 == 0:
                        print(time.strftime('%H:%M:%S'), 'blocks', state['done'], '/', len(jobs), flush=True)

    ths = [threading.Thread(target=worker, daemon=True) for _ in range(workers)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()

    ok = state['fail'] == 0
    part = out + '.part'
    if ok and state['full'] and os.path.exists(part) and os.path.getsize(part) == size:
        pass  # whole file already assembled by a server that ignored Range
    elif ok:
        with open(part, 'wb') as f:
            for i in range(nblocks):
                fn = os.path.join(tmp, f'{i:05d}')
                want = min(CHUNK, size - i * CHUNK)
                if not (os.path.exists(fn) and os.path.getsize(fn) == want):
                    ok = False
                    break
                with open(fn, 'rb') as g:
                    shutil.copyfileobj(g, f)
    if ok and os.path.getsize(part) != size:
        ok = False
    if ok and not (state['full'] and os.path.exists(out) and os.path.getsize(out) == size):
        os.replace(part, out)
    if not ok:
        print('DOWNLOAD FAILED - cleaning chunks and partial file', flush=True)
        cleanup(tmp, out)
        return 1
    shutil.rmtree(tmp, ignore_errors=True)

    print('assembled', out, size, 'bytes', flush=True)
    if not sha256_ok(out, expect):
        cleanup(tmp, out)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))