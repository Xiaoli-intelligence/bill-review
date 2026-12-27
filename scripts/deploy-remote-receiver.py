#!/usr/bin/env python3
import argparse, fcntl, hashlib, importlib.util, io, json, os, pathlib, shutil, socket, stat, subprocess, tarfile, tempfile, time, urllib.request, re

HOSTNAME = 'VM-0-14-ubuntu'
APP_ROOT = pathlib.Path('/opt/billkit/releases')
CADDY = pathlib.Path('/etc/caddy/conf.d/billkit.finlaw.cloud.caddy')
DB = '/opt/billkit/data/billkit.db'
OLD_PORT = '8790'; NEW_PORT = '8791'
PROFILE = 'bill-review-billkit'
LOCK = pathlib.Path('/run/lock/billkit-release.lock')
ATOMIC_CLIENT = pathlib.Path('/opt/xiaoli/shared-clients/b5c3ae23ef81ec21788a3f43c63e81ccc15299bc/scripts/atomic_release.py')
ATOMIC_CLIENT_SHA256 = 'c0d50879bf0eb6418daee8bb1f32747d1e3cd6a05c5c064452773a9aeac69fda'
MAX_JSON_BYTES = 1024 * 1024
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
HEX40 = re.compile(r'^[0-9a-f]{40}$')
HEX64 = re.compile(r'^[0-9a-f]{64}$')

_atomic = None
_atomic_error = '缺少受管 atomic_release client'
if ATOMIC_CLIENT.is_file() and not ATOMIC_CLIENT.is_symlink():
    _client_hash = hashlib.sha256(ATOMIC_CLIENT.read_bytes()).hexdigest()
    if _client_hash == ATOMIC_CLIENT_SHA256:
        _spec = importlib.util.spec_from_file_location('xiaoli_atomic_release', ATOMIC_CLIENT)
        _atomic = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_atomic)
    else:
        _atomic_error = f'atomic_release client SHA 不匹配: {_client_hash}'

def die(message): raise SystemExit(message)
def _allowed_uids():
    owners = {os.geteuid()}
    sudo_uid = os.environ.get('SUDO_UID')
    if sudo_uid and sudo_uid.isdigit(): owners.add(int(sudo_uid))
    return owners

def digest(path):
    if _atomic is None: die(_atomic_error)
    return _atomic._sha256(path, allowed_uids=_allowed_uids())

def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()

def stable_bytes(path, max_bytes):
    if _atomic is None: die(_atomic_error)
    try:
        return _atomic.read_bounded_stable(path, max_bytes=max_bytes, allowed_uids=_allowed_uids())
    except (OSError, _atomic.ReleaseError) as exc:
        die(f'稳定读取失败: {path}: {exc}')

def stable_text(path, max_bytes=MAX_JSON_BYTES):
    try:
        return stable_bytes(path, max_bytes).decode('utf-8')
    except UnicodeError as exc:
        die(f'稳定文本不是 UTF-8: {path}: {exc}')
def safe(name):
    if not isinstance(name, str): die('unsafe path type')
    p = pathlib.PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts: die(f'unsafe tar path: {name}')
    return str(pathlib.PurePosixPath(*[x for x in p.parts if x not in ('', '.')]))
def run(*cmd, check=True): return subprocess.run(cmd, check=check, text=True, capture_output=True)

def caddy_upstream(text):
    upstreams = re.findall(r'^\s*reverse_proxy\s+127\.0\.0\.1:([0-9]+)\s*$', text, re.MULTILINE)
    if not upstreams or len(set(upstreams)) != 1:
        die('Caddy upstream 数量异常')
    return upstreams[0]

def active_service_for_port(port):
    listed = run('systemctl', 'list-units', '--type=service', '--state=active', '--no-legend', 'billkit-*.service').stdout
    matches = []
    for line in listed.splitlines():
        unit = line.split(None, 1)[0] if line.split(None, 1) else ''
        if not re.fullmatch(r'billkit-[0-9a-f]{64}\.service', unit):
            continue
        command = run('systemctl', 'show', unit, '--property=ExecStart', '--value').stdout
        if re.search(rf'(?:^|[ =])--port[ =]{re.escape(str(port))}(?:\s|$)', command):
            matches.append(unit)
    if len(matches) != 1:
        die('当前 upstream 没有唯一 active billkit service')
    return matches[0]

def current_state():
    text = stable_text(CADDY)
    upstream = caddy_upstream(text)
    return {'service': active_service_for_port(upstream), 'upstream': upstream, 'caddy_sha256': digest_bytes(text.encode())}

def expected_state(doc):
    value = doc.get('expected_current')
    if not isinstance(value, dict) or set(value) != {'service', 'upstream', 'caddy_sha256'}:
        die('release 缺少 expected_current CAS 状态')
    if not isinstance(value['service'], str) or not re.fullmatch(r'billkit-[0-9a-f]{64}\.service', value['service']):
        die('expected_current service 无效')
    if not isinstance(value['upstream'], str) or not re.fullmatch(r'[0-9]{1,5}', value['upstream']):
        die('expected_current upstream 无效')
    if not isinstance(value['caddy_sha256'], str) or not HEX64.fullmatch(value['caddy_sha256']):
        die('expected_current Caddy SHA 无效')
    return value

def require_state(doc, actual):
    expected = expected_state(doc)
    if actual != expected:
        die(f'生产状态已漂移，拒绝发布: expected={expected} actual={actual}')

def release_lock():
    parent = LOCK.parent
    if parent.is_symlink() or not parent.is_dir():
        die('release lock parent 不安全')
    try:
        fd = os.open(str(LOCK), os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    except OSError as exc:
        die(f'无法安全打开 release lock: {exc}')
    stream = os.fdopen(fd, 'r+', encoding='utf-8', closefd=True)
    info = os.fstat(stream.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600:
        stream.close(); die('release lock owner/mode 不安全')
    fcntl.flock(stream, fcntl.LOCK_EX)
    return stream

def wait_health(url, attempts=30):
    for _ in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200: return
        except Exception:
            time.sleep(1)
    raise RuntimeError(f'health 未通过: {url}')

def write_atomic(path, text):
    fd, name = tempfile.mkstemp(prefix=path.name + '.incoming-', dir=str(path.parent))
    temp = pathlib.Path(name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', closefd=True) as stream:
            stream.write(text)
        fd = None
        os.chmod(temp, 0o644); os.replace(temp, path)
    finally:
        if fd is not None: os.close(fd)
        if temp.exists(): temp.unlink()

def restore_caddy(old_text, old_sha, old_upstream, new_sha):
    current = stable_text(CADDY)
    if digest_bytes(current.encode()) != new_sha:
        raise RuntimeError('rollback refused: Caddy 在切换后再次漂移')
    write_atomic(CADDY, old_text)
    restored = stable_text(CADDY)
    if digest_bytes(restored.encode()) != old_sha or caddy_upstream(restored) != old_upstream:
        raise RuntimeError('rollback 校验失败: Caddy SHA/upstream 不匹配')
    run('caddy', 'validate', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile')
    run('systemctl', 'reload', 'caddy')
    wait_health(f'http://127.0.0.1:{old_upstream}/api/health')
    wait_health('https://billkit.finlaw.cloud/api/health')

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

def unique_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: die(f'JSON 重复字段: {key}')
            result[key] = value
        return result
    try:
        return json.loads(data.decode('utf-8'), object_pairs_hook=pairs)
    except UnicodeError as exc:
        die(f'release 不是 UTF-8: {exc}')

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

def validate_release(doc, archive_bytes, script_bytes):
    if set(doc) != {'schema_version', 'profile', 'target_commit', 'source_commit', 'fingerprint', 'files', 'archive_sha256', 'receiver_sha256', 'expected_current'}: die('release 顶层字段异常')
    if doc.get('schema_version') != 1 or doc.get('profile') != PROFILE: die('release schema/profile 不匹配')
    for key in ('target_commit', 'source_commit'):
        if not isinstance(doc.get(key), str) or not HEX40.fullmatch(doc[key]): die(f'{key} 必须是 40 位小写 SHA')
    for key in ('fingerprint', 'archive_sha256', 'receiver_sha256'):
        if not isinstance(doc.get(key), str) or not HEX64.fullmatch(doc[key]): die(f'{key} 必须是 64 位小写 SHA')
    if digest_bytes(script_bytes) != doc['receiver_sha256']: die('receiver SHA 不匹配')
    if digest_bytes(archive_bytes) != doc['archive_sha256']: die('archive SHA 不匹配')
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
    expected_state(doc)
    return expected

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--archive', required=True); ap.add_argument('--release', required=True); ap.add_argument('--yes', action='store_true'); a = ap.parse_args()
    if socket.gethostname() != HOSTNAME: die('固定生产主机校验失败')
    if not a.yes: die('缺少 --yes')
    archive = pathlib.Path(a.archive); release_path = pathlib.Path(a.release); script = pathlib.Path(__file__)
    if APP_ROOT.is_symlink(): die('受管 release root 是 symlink')
    archive_bytes = stable_bytes(archive, MAX_ARCHIVE_BYTES)
    release_bytes = stable_bytes(release_path, MAX_JSON_BYTES)
    script_bytes = stable_bytes(script, MAX_JSON_BYTES)
    doc = unique_json(release_bytes); expected = validate_release(doc, archive_bytes, script_bytes)
    lock = release_lock()
    stage = None
    try:
        APP_ROOT.mkdir(parents=True, exist_ok=True); stage = pathlib.Path(tempfile.mkdtemp(prefix='.billkit-incoming-', dir=str(APP_ROOT)))
        service = pathlib.Path('/etc/systemd/system') / f"billkit-{doc['fingerprint']}.service"; candidate = APP_ROOT / doc['fingerprint']
        if candidate.is_symlink(): die('已有 candidate 是 symlink')
        if service.is_symlink(): die('已有 systemd unit 是 symlink')
        require_state(doc, current_state())
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode='r:') as tar:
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
        existing_unit = stable_text(service) if service.is_file() and not service.is_symlink() else None
        if existing_unit is not None and f'Description=billkit candidate {doc["fingerprint"]}' not in existing_unit:
            die('已有 systemd unit 不属于当前 fingerprint')
        candidate_port = None
        if existing_unit is not None:
            match = re.search(r'--port ([0-9]+)', existing_unit)
            if match and run('systemctl', 'is-active', '--quiet', service.name, check=False).returncode == 0:
                candidate_port = int(match.group(1))
            else:
                run('systemctl', 'stop', service.name)
        if candidate_port is None: candidate_port = free_port()
        unit = f'''[Unit]\nDescription=billkit candidate {doc['fingerprint']}\nAfter=network.target\n[Service]\nType=simple\nWorkingDirectory={candidate}\nEnvironment=PYTHONPATH={candidate}/src\nEnvironment=BILLKIT_AUTH_BASE=http://127.0.0.1:4001\nEnvironment=PYTHONDONTWRITEBYTECODE=1\nExecStart=/usr/bin/python3 -m billkit serve --db {DB} --host 127.0.0.1 --port {candidate_port}\nRestart=always\nRestartSec=3\nUser=root\n'''
        if existing_unit != unit:
            write_atomic(service, unit)
        run('systemctl', 'daemon-reload'); run('systemctl', 'enable', '--now', service.name)
        wait_health(f'http://127.0.0.1:{candidate_port}/api/health')
        require_state(doc, current_state())
        old = stable_text(CADDY); old_sha = digest_bytes(old.encode()); old_port = caddy_upstream(old); backup = None
        new = old.replace(f'127.0.0.1:{old_port}', f'127.0.0.1:{candidate_port}')
        if new == old: die('未找到当前 upstream')
        backup_fd, backup_name = tempfile.mkstemp(prefix=CADDY.name + '.bak-', dir=str(CADDY.parent)); os.close(backup_fd)
        backup = pathlib.Path(backup_name); shutil.copy2(CADDY, backup)
        write_atomic(CADDY, new); new_sha = digest_bytes(new.encode())
        try:
            run('caddy', 'validate', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile'); run('systemctl', 'reload', 'caddy')
            wait_health('https://billkit.finlaw.cloud/api/health')
            switched = current_state()
            if switched['upstream'] != str(candidate_port) or switched['service'] != service.name:
                raise RuntimeError('切换后 Caddy/service 身份不匹配')
        except Exception as exc:
            try:
                restore_caddy(old, old_sha, old_port, new_sha)
            except Exception as rollback_exc:
                die(f'切换失败且 rollback_failed: {rollback_exc}')
            raise RuntimeError(f'切换失败，已恢复旧 upstream/service: {exc}') from exc
        print(json.dumps({'ok': True, 'target_commit': doc['target_commit'], 'source_commit': doc['source_commit'], 'fingerprint': doc['fingerprint'], 'candidate_service': service.name, 'candidate_port': candidate_port, 'backup': str(backup), 'old_service_preserved': True, 'old_caddy_sha256': old_sha, 'new_caddy_sha256': new_sha}, ensure_ascii=False))
    finally:
        if stage is not None and stage.exists(): shutil.rmtree(stage)
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()

if __name__ == '__main__': main()
