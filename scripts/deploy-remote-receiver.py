#!/usr/bin/env python3
import argparse, hashlib, json, os, pathlib, shutil, socket, subprocess, tarfile, tempfile, time, urllib.request

HOSTNAME = 'VM-0-14-ubuntu'
APP_ROOT = pathlib.Path('/opt/billkit/releases')
CADDY = pathlib.Path('/etc/caddy/conf.d/billkit.finlaw.cloud.caddy')
DB = '/opt/billkit/data/billkit.db'
OLD_PORT = '8790'; NEW_PORT = '8791'

def die(message): raise SystemExit(message)
def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()
def safe(name):
    p = pathlib.PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts: die(f'unsafe tar path: {name}')
    return str(pathlib.PurePosixPath(*[x for x in p.parts if x not in ('', '.')]))
def run(*cmd, check=True): return subprocess.run(cmd, check=check, text=True, capture_output=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--archive', required=True); ap.add_argument('--release', required=True); ap.add_argument('--yes', action='store_true'); a = ap.parse_args()
    if socket.gethostname() != HOSTNAME: die('固定生产主机校验失败')
    if not a.yes: die('缺少 --yes')
    archive = pathlib.Path(a.archive); doc = json.loads(pathlib.Path(a.release).read_text())
    if doc.get('schema_version') != 1 or doc.get('profile') != 'bill-review-billkit': die('release schema/profile 不匹配')
    if digest(archive) != doc.get('archive_sha256'): die('archive SHA 不匹配')
    expected = {x['path']: x for x in doc.get('files', [])}
    if not expected or 'src/billkit/server/app.py' not in expected: die('制品缺少 Python 服务入口')
    APP_ROOT.mkdir(parents=True, exist_ok=True); stage = pathlib.Path(tempfile.mkdtemp(prefix='.billkit-incoming-', dir=str(APP_ROOT)))
    service = pathlib.Path('/etc/systemd/system') / f"billkit-{doc['fingerprint']}.service"; candidate = APP_ROOT / doc['fingerprint']
    try:
        with tarfile.open(archive, 'r') as tar:
            seen = set()
            for member in tar.getmembers():
                name = safe(member.name)
                if not name: continue
                if member.isdir(): continue
                if member.issym() or member.islnk() or not member.isfile() or name in seen or name not in expected: die(f'tar 文件集合不匹配: {name}')
                seen.add(name); out = stage / name; out.parent.mkdir(parents=True, exist_ok=True); src = tar.extractfile(member)
                if src is None: die(name)
                with out.open('wb') as f: shutil.copyfileobj(src, f)
                if out.stat().st_size != expected[name]['size'] or digest(out) != expected[name]['sha256']: die(f'文件 SHA 不匹配: {name}')
            if seen != set(expected): die('tar 与 release 文件集合不相等')
        if candidate.exists(): shutil.rmtree(stage)
        else: stage.rename(candidate); stage = None
        # Keep production data in its existing path; never copy or archive it into the release.
        # The app uses the explicit /opt/billkit/data DB argument, so no data link is needed.
        data_link = candidate / 'data'
        if data_link.is_symlink() and not data_link.exists(): data_link.unlink()
        unit = f'''[Unit]\nDescription=billkit candidate {doc['fingerprint']}\nAfter=network.target\n[Service]\nType=simple\nWorkingDirectory={candidate}\nEnvironment=PYTHONPATH={candidate}/src\nEnvironment=BILLKIT_AUTH_BASE=http://127.0.0.1:4001\nExecStart=/usr/bin/python3 -m billkit serve --db {DB} --host 127.0.0.1 --port {NEW_PORT}\nRestart=always\nRestartSec=3\nUser=root\n'''
        service.write_text(unit); os.chmod(service, 0o644)
        run('systemctl', 'daemon-reload'); run('systemctl', 'enable', '--now', service.name)
        healthy = False
        for _ in range(30):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{NEW_PORT}/api/health', timeout=2) as r:
                    if r.status == 200: healthy = True; break
            except Exception: time.sleep(1)
        if not healthy: die('candidate health 未通过')
        old = CADDY.read_text(); backup = None
        if f'127.0.0.1:{NEW_PORT}' in old and f'127.0.0.1:{OLD_PORT}' not in old:
            new = old
        else:
            new = old.replace(f'127.0.0.1:{OLD_PORT}', f'127.0.0.1:{NEW_PORT}')
            if new == old: die('未找到 8790 或已知 8791 upstream')
            backup = CADDY.with_name(CADDY.name + '.bak-' + time.strftime('%Y%m%d-%H%M%S')); shutil.copy2(CADDY, backup)
            tmp = CADDY.with_name(CADDY.name + '.new'); tmp.write_text(new); os.chmod(tmp, 0o644); os.replace(tmp, CADDY)
        try:
            run('caddy', 'validate', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile'); run('systemctl', 'reload', 'caddy')
            with urllib.request.urlopen('https://billkit.finlaw.cloud/api/health', timeout=20) as r:
                if r.status != 200: raise RuntimeError(r.status)
        except Exception:
            if backup is not None: shutil.copy2(backup, CADDY)
            run('systemctl', 'reload', 'caddy', check=False); raise
        print(json.dumps({'ok': True, 'target_commit': doc['target_commit'], 'source_commit': doc['source_commit'], 'fingerprint': doc['fingerprint'], 'candidate_service': service.name, 'backup': str(backup), 'old_service_preserved': True}, ensure_ascii=False))
    finally:
        if stage is not None and stage.exists(): shutil.rmtree(stage)

if __name__ == '__main__': main()
