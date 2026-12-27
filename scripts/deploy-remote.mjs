#!/usr/bin/env node
import { createHash } from 'node:crypto'
import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, statSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'

const ROOT = resolve(dirname(new URL(import.meta.url).pathname), '..')
const PROFILE = join(ROOT, 'deploy/remote-build-billkit.json')
const RECEIVER = join(ROOT, 'scripts/deploy-remote-receiver.py')
const HOST = 'sanjiaozhou'
const args = process.argv.slice(2)
const flag = name => args.includes(name)
const value = name => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined }
function fail(message) { console.error(`✗ ${message}`); process.exit(1) }
function git(...parts) { return execFileSync('git', ['-C', ROOT, ...parts], { encoding: 'utf8' }).trim() }
function runnerPath() {
  if (process.env.BILLKIT_SHARED_RUNNER) return resolve(process.env.BILLKIT_SHARED_RUNNER)
  for (let p = ROOT; p !== dirname(p); p = dirname(p)) {
    const candidate = join(p, '_shared/scripts/remote_build.py')
    if (existsSync(candidate)) return candidate
  }
  fail('找不到受管 shared remote_build.py；设置 BILLKIT_SHARED_RUNNER')
}
function runRunner(subcommand, commandArgs) {
  const r = spawnSync('python3', [runnerPath(), subcommand, ...commandArgs], { encoding: 'utf8' })
  if (r.status !== 0) fail((r.stderr || r.stdout || 'remote_build 失败').trim())
  try { return JSON.parse(r.stdout) } catch { fail(`remote_build 输出不是 JSON: ${r.stdout}`) }
}
function digest(file) { return createHash('sha256').update(readFileSync(file)).digest('hex') }
function walk(root, prefix = '') {
  return readdirSync(root, { withFileTypes: true }).flatMap(entry => {
    const rel = join(prefix, entry.name).replaceAll('\\', '/'); const path = join(root, entry.name)
    if (entry.isSymbolicLink()) fail(`制品包含链接: ${rel}`)
    return entry.isDirectory() ? walk(path, rel) : [{ path: rel, sha256: digest(path), size: statSync(path).size }]
  })
}
function ssh(command) {
  const r = spawnSync('ssh', ['-o', 'BatchMode=yes', '-o', 'ControlMaster=no', '-o', 'ControlPath=none', HOST, command], { encoding: 'utf8' })
  if (r.status !== 0) fail((r.stderr || r.stdout || '远端命令失败').trim())
  return r.stdout
}
function upload(local, remote) {
  const r = spawnSync('scp', ['-o', 'BatchMode=yes', '-o', 'ControlMaster=no', '-o', 'ControlPath=none', local, `${HOST}:${remote}`], { encoding: 'utf8' })
  if (r.status !== 0) fail((r.stderr || '上传失败').trim())
}
function remoteTempDir() {
  const dir = ssh("umask 077; d=$(mktemp -d -p /tmp .billkit-release.XXXXXXXX); chmod 700 -- \"$d\"; printf '%s' \"$d\"").trim()
  if (!/^\/tmp\/\.billkit-release\.[A-Za-z0-9]{8}$/.test(dir)) fail('远端暂存目录格式异常')
  return dir
}
function uploadChecked(local, remote) {
  upload(local, remote)
  const expected = digest(local)
  const actual = ssh(`test -f ${remote} && test ! -L ${remote} && sha256sum -- ${remote} | cut -d ' ' -f1`).trim()
  if (actual !== expected) fail(`远端传输 SHA 不匹配: ${remote}`)
}

function captureCurrent() {
  const output = ssh(`set -eu
cfg=/etc/caddy/conf.d/billkit.finlaw.cloud.caddy
test -f "$cfg" && test ! -L "$cfg"
upstream=$(sed -nE 's/^[[:space:]]*reverse_proxy[[:space:]]+127\\.0\\.0\\.1:([0-9]+)[[:space:]]*$/\\1/p' "$cfg" | sort -u)
test "$(printf '%s\\n' "$upstream" | wc -l | tr -d ' ')" = 1
service=$(systemctl list-units --type=service --state=active --no-legend 'billkit-*.service' | awk '{print $1}' | while read -r unit; do
  systemctl show "$unit" --property=ExecStart --value | grep -Eq -- "(^|[ =])--port[ =]${upstream}([[:space:]]|$)" && printf '%s\\n' "$unit"
done | sort -u)
test "$(printf '%s\\n' "$service" | wc -l | tr -d ' ')" = 1
printf '%s\\t%s\\t%s' "$service" "$upstream" "$(sha256sum "$cfg" | awk '{print $1}')"`)
  const line = output.trim()
  if (!/^billkit-[0-9a-f]{64}\.service\t[0-9]{1,5}\t[0-9a-f]{64}$/.test(line)) fail('生产 current state 格式异常')
  const [service, upstream, caddy_sha256] = line.split('\t')
  return { service, upstream, caddy_sha256 }
}

const commit = value('--commit') || git('rev-parse', 'HEAD')
if (!/^[0-9a-f]{40}$/.test(commit)) fail('--commit 必须是完整 40 位提交')
const artifactArg = value('--artifact-dir')
const dryRun = !flag('--yes')
if (dryRun && !flag('--prepare-only') && !flag('--only-apply')) {
  console.log(`dry-run: profile=${PROFILE} commit=${commit} host=${HOST}; no upload or service change`)
  process.exit(0)
}
let built
if (flag('--only-apply')) {
  if (!artifactArg) fail('--only-apply 需要 --artifact-dir')
  const artifact_dir = resolve(artifactArg)
  built = { artifact_dir, profile: 'bill-review-billkit', commit, fingerprint: artifact_dir.split('/').pop() }
} else {
  built = runRunner('build', ['--root', ROOT, '--commit', commit, '--profile', PROFILE, '--host', 'linux-dev-oob'])
}
if (flag('--prepare-only')) { console.log(JSON.stringify(built)); process.exit(0) }
if (dryRun) { console.log(`dry-run: verified artifact=${built.artifact_dir}; no upload`); process.exit(0) }

const manifest = built.manifest_path || join(dirname(built.artifact_dir), `${built.fingerprint}.manifest.json`)
if (!existsSync(manifest)) fail(`缺少 canonical manifest: ${manifest}`)
const verify = runRunner('verify-artifact', ['--root', ROOT, '--commit', commit, '--profile', PROFILE, '--artifact-dir', built.artifact_dir, '--manifest', manifest])
if (!verify.verified) fail('canonical artifact verify 未验证文件')
const expected_current = captureCurrent()
const payloadDir = join(dirname(built.artifact_dir), '.payload'); mkdirSync(payloadDir, { recursive: true })
const tarPath = join(payloadDir, `${built.fingerprint}.tar`)
const release = { schema_version: 1, profile: 'bill-review-billkit', target_commit: commit, source_commit: JSON.parse(readFileSync(manifest, 'utf8')).source_commit, fingerprint: built.fingerprint, expected_current, files: walk(built.artifact_dir), archive_sha256: '', receiver_sha256: digest(RECEIVER) }
execFileSync('tar', ['-C', built.artifact_dir, '-cf', tarPath, '.'], { env: { ...process.env, COPYFILE_DISABLE: '1' } })
release.archive_sha256 = digest(tarPath)
const releasePath = join(payloadDir, `${built.fingerprint}.release.json`); writeFileSync(releasePath, `${JSON.stringify(release)}\n`, { mode: 0o600 })
let remoteDir
try {
  remoteDir = remoteTempDir()
  const base = `${remoteDir}/payload`
  uploadChecked(tarPath, `${base}.tar`); uploadChecked(releasePath, `${base}.json`); uploadChecked(RECEIVER, `${base}.py`)
  console.log(ssh(`sudo -n python3 -I ${base}.py --archive ${base}.tar --release ${base}.json --yes`).trim())
} finally {
  if (remoteDir) ssh(`rm -rf -- ${remoteDir}`)
}
