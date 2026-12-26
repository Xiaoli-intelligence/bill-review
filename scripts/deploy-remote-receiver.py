#!/usr/bin/env python3
import argparse, hashlib, json, os, pathlib, shutil, socket, subprocess, tarfile, tempfile, time, urllib.request, re

HOSTNAME = 'VM-0-14-ubuntu'
APP_ROOT = pathlib.Path('/opt/billkit/releases')
CADDY = pathlib.Path('/etc/caddy/conf.d/billkit.finlaw.cloud.caddy')
DB = '/opt/billkit/data/billkit.db'
OLD_PORT = '8790'; NEW_PORT = '8791'
PROFILE = 'bill-review-billkit'
HEX40 = re.compile(r'^[0-9a-f]{40}$')
HEX64 = re.compile(r'^[0-9a-f]{64}$')

def die(message): raise SystemExit(message)
def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()
def safe(name):
    if not isinstance(name, str): die('unsafe path type')
    p = pathlib.PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts: die(f'unsafe tar path: {name}')
    return str(pathlib.PurePosixPath(*[x for x in p.parts if x not in ('', '.')]))
def run(*cmd, check=True): return subprocess.run(cmd, check=check, text=True, capture_output=True)

def free_port(start=8791):
    for port in range(start, 8900):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(('127.0.0.1', port))
        except OSError:
            sock.close()
            continue
        sock.close()
        return port
    die('没有可用候选端口')

def unique_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: die(f'JSON 重复字段: {key}')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs)

def regular(path, label):
    if path.is_symlink() or not path.is_file(): die(f'{label} 不是普通文件')
    return path.stat()

def verify_tree(candidate, expected):
    if candidate.is_symlink() or not candidate.is_dir(): die('已有 candidate 不是受管目录')
    actual = {}
    for path in candidate.rglob('*'):
        if path.is_symlink(): die(f'candidate 含链接: {path.relative_to(candidate)}')
        if path.is_file(): actual[str(path.relative_to(candidate))] = path
        elif not path.is_dir(): die(f'candidate 含特殊文件: {path.relative_to(candidate)}')
    if set(actual) != set(expected): die('已有 candidate 文件集合与 release 不相等')
    for name, row in expected.items():
        path = actual[name]
        if path.stat().st_size != row['size'] or digest(path) != row['sha256']:
            die(f'已有 candidate SHA 不匹配: {name}')

def validate_release(doc, archive, script):
    if set(doc) != {'schema_version', 'profile', 'target_commit', 'source_commit', 'fingerprint', 'files', 'archive_sha256', 'receiver_sha256'}: die('release 顶层字段异常')
    if doc.get('schema_version') != 1 or doc.get('profile') != PROFILE: die('release schema/profile 不匹配')
    for key in ('target_commit', 'source_commit'):
        if not isinstance(doc.get(key), str) or not HEX40.fullmatch(doc[key]): die(f'{key} 必须是 40 位小写 SHA')
    for key in ('fingerprint', 'archive_sha256', 'receiver_sha256'):
        if not isinstance(doc.get(key), str) or not HEX64.fullmatch(doc[key]): die(f'{key} 必须是 64 位小写 SHA')
    if digest(script) != doc['receiver_sha256']: die('receiver SHA 不匹配')
    if not archive.is_file() or archive.is_symlink() or digest(archive) != doc['archive_sha256']: die('archive SHA 不匹配')
    rows = doc.get('files')
    if not isinstance(rows, list) or not rows: die('release files 为空')
    expected = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'path', 'sha256', 'size'}: die('release 文件项字段异常')
        name = safe(row['path'])
        if not name or name != row['path'] or name in expected: die('release 文件路径不安全或重复')
        if not isinstance(row['sha256'], str) or not HEX64.fullmatch(row['sha256']) or not isinstance(row['size'], int) or row['size'] < 0: die('release 文件 SHA/size 无效')
        expected[name] = row
    if 'src/billkit/server/app.py' not in expected: die('制品缺少 Python 服务入口')
    return expected

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--archive', required=True); ap.add_argument('--release', required=True); ap.add_argument('--yes', action='store_true'); a = ap.parse_args()
    if socket.gethostname() != HOSTNAME: die('固定生产主机校验失败')
    if not a.yes: die('缺少 --yes')
    archive = pathlib.Path(a.archive); release_path = pathlib.Path(a.release); script = pathlib.Path(__file__)
    if APP_ROOT.is_symlink(): die('受管 release root 是 symlink')
    regular(archive, 'archive'); regular(release_path, 'release'); regular(script, 'receiver')
    doc = unique_json(release_path); expected = validate_release(doc, archive, script)
    APP_ROOT.mkdir(parents=True, exist_ok=True); stage = pathlib.Path(tempfile.mkdtemp(prefix='.billkit-incoming-', dir=str(APP_ROOT)))
    service = pathlib.Path('/etc/systemd/system') / f"billkit-{doc['fingerprint']}.service"; candidate = APP_ROOT / doc['fingerprint']
    if candidate.is_symlink(): die('已有 candidate 是 symlink')
    if service.is_symlink(): die('已有 systemd unit 是 symlink')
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
        if candidate.exists():
            verify_tree(candidate, expected)
            shutil.rmtree(stage)
        else: stage.rename(candidate); stage = None
        # Keep production data in its existing path; never copy or archive it into the release.
        # The app uses the explicit /opt/billkit/data DB argument, so no data link is needed.
        data_link = candidate / 'data'
        if data_link.is_symlink() and not data_link.exists(): data_link.unlink()
        existing_unit = service.read_text() if service.exists() else None
        if existing_unit is not None and f'Description=billkit candidate {doc["fingerprint"]}' not in existing_unit:
            die('已有 systemd unit 不属于当前 fingerprint')
        candidate_port = None
        if existing_unit is not None:
            match = re.search(r'--port ([0-9]+)', existing_unit)
            if match and run('systemctl', 'is-active', '--quiet', service.name, check=False).returncode == 0:
                candidate_port = int(match.group(1))
            else:
                run('systemctl', 'stop', service.name, check=False)
        if candidate_port is None: candidate_port = free_port()
        unit = f'''[Unit]\nDescription=billkit candidate {doc['fingerprint']}\nAfter=network.target\n[Service]\nType=simple\nWorkingDirectory={candidate}\nEnvironment=PYTHONPATH={candidate}/src\nEnvironment=BILLKIT_AUTH_BASE=http://127.0.0.1:4001\nEnvironment=PYTHONDONTWRITEBYTECODE=1\nExecStart=/usr/bin/python3 -m billkit serve --db {DB} --host 127.0.0.1 --port {candidate_port}\nRestart=always\nRestartSec=3\nUser=root\n'''
        if existing_unit != unit:
            service.write_text(unit); os.chmod(service, 0o644)
        run('systemctl', 'daemon-reload'); run('systemctl', 'enable', '--now', service.name)
        healthy = False
        for _ in range(30):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{candidate_port}/api/health', timeout=2) as r:
                    if r.status == 200: healthy = True; break
            except Exception: time.sleep(1)
        if not healthy: die('candidate health 未通过')
        regular(CADDY, 'Caddy 配置'); old = CADDY.read_text(); backup = None
        upstreams = re.findall(r'^\s*reverse_proxy\s+127\.0\.0\.1:([0-9]+)\s*$', old, re.MULTILINE)
        if not upstreams or len(set(upstreams)) != 1: die('Caddy upstream 数量异常')
        current_port = upstreams[0]
        if current_port == str(candidate_port):
            new = old
        else:
            new = old.replace(f'127.0.0.1:{current_port}', f'127.0.0.1:{candidate_port}')
            if new == old: die('未找到当前 upstream')
            backup_fd, backup_name = tempfile.mkstemp(prefix=CADDY.name + '.bak-', dir=str(CADDY.parent)); os.close(backup_fd)
            backup = pathlib.Path(backup_name); shutil.copy2(CADDY, backup)
            tmp_fd, tmp_name = tempfile.mkstemp(prefix=CADDY.name + '.incoming-', dir=str(CADDY.parent)); os.close(tmp_fd)
            tmp = pathlib.Path(tmp_name); tmp.write_text(new); os.chmod(tmp, 0o644); os.replace(tmp, CADDY)
        try:
            run('caddy', 'validate', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile'); run('systemctl', 'reload', 'caddy')
            with urllib.request.urlopen('https://billkit.finlaw.cloud/api/health', timeout=20) as r:
                if r.status != 200: raise RuntimeError(r.status)
        except Exception:
            if backup is not None: shutil.copy2(backup, CADDY)
            run('systemctl', 'reload', 'caddy', check=False); raise
        print(json.dumps({'ok': True, 'target_commit': doc['target_commit'], 'source_commit': doc['source_commit'], 'fingerprint': doc['fingerprint'], 'candidate_service': service.name, 'candidate_port': candidate_port, 'backup': str(backup), 'old_service_preserved': True}, ensure_ascii=False))
    finally:
        if stage is not None and stage.exists(): shutil.rmtree(stage)

if __name__ == '__main__': main()
