import hashlib
import importlib.util
import os
import stat
import tempfile
import unittest
from pathlib import Path


MODULE = Path(__file__).parents[1] / 'scripts/deploy-remote-receiver.py'
spec = importlib.util.spec_from_file_location('billkit_receiver', MODULE)
receiver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receiver)


def raises(fn):
    try:
        fn()
    except SystemExit:
        return
    raise AssertionError('expected receiver rejection')


def row(path, data):
    return {'path': path, 'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}


class ReceiverTests(unittest.TestCase):
    def test_existing_candidate_must_be_exact_and_unchanged(self):
        with tempfile.TemporaryDirectory() as raw:
            candidate = Path(raw) / 'candidate'
            candidate.mkdir()
            expected = {'src/billkit/server/app.py': row('src/billkit/server/app.py', b'good')}
            (candidate / 'src/billkit/server').mkdir(parents=True)
            (candidate / 'src/billkit/server/app.py').write_bytes(b'changed')
            raises(lambda: receiver.verify_tree(candidate, expected))
            (candidate / 'src/billkit/server/app.py').write_bytes(b'good')
            (candidate / 'old.py').write_bytes(b'extra')
            raises(lambda: receiver.verify_tree(candidate, expected))

    def test_symlink_path_duplicate_json_and_invalid_identity_rejected(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw)
            target = path / 'target'; target.write_bytes(b'x')
            link = path / 'link'; link.symlink_to(target)
            raises(lambda: receiver.regular(link, 'test'))
            archive = path / 'archive'; archive.write_bytes(b'a')
            script = path / 'receiver.py'; script.write_bytes(b'r')
            base = {
                'schema_version': 1, 'profile': receiver.PROFILE,
                'target_commit': 'a' * 40, 'source_commit': 'b' * 40,
                'fingerprint': 'c' * 64,
                'archive_sha256': receiver.digest(archive),
                'receiver_sha256': receiver.digest(script),
                'expected_current': {
                    'service': 'billkit-' + 'd' * 64 + '.service',
                    'upstream': '8792', 'caddy_sha256': 'e' * 64,
                },
                'files': [row('src/billkit/server/app.py', b'good')],
            }
            self.assertIn('src/billkit/server/app.py', receiver.validate_release(base, archive, script))
            bad = dict(base, fingerprint='../' + 'c' * 61)
            raises(lambda: receiver.validate_release(bad, archive, script))
            duplicate = path / 'duplicate.json'
            duplicate.write_text('{"fingerprint":"' + 'c' * 64 + '","fingerprint":"' + 'd' * 64 + '"}')
            raises(lambda: receiver.unique_json(duplicate))

    def test_current_state_is_a_read_only_cas_and_detects_drift(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'caddy'; path.write_text('reverse_proxy 127.0.0.1:8792\n')
            original = receiver.CADDY
            receiver.CADDY = path
            try:
                receiver.active_service_for_port = lambda port: 'billkit-' + 'd' * 64 + '.service'
                state = receiver.current_state()
                before = (path.read_bytes(), path.stat().st_mtime_ns)
                doc = {'expected_current': state}
                receiver.require_state(doc, receiver.current_state())
                self.assertEqual(before, (path.read_bytes(), path.stat().st_mtime_ns))
                path.write_text('reverse_proxy 127.0.0.1:8791\n')
                with self.assertRaises(SystemExit): receiver.require_state(doc, receiver.current_state())
            finally:
                receiver.CADDY = original

    def test_release_lock_is_nofollow_private_and_exclusive(self):
        with tempfile.TemporaryDirectory() as raw:
            original = receiver.LOCK
            receiver.LOCK = Path(raw) / 'release.lock'
            try:
                lock = receiver.release_lock()
                self.assertEqual(stat.S_IMODE(os.fstat(lock.fileno()).st_mode), 0o600)
                lock.close()
                receiver.LOCK.unlink()
                receiver.LOCK.symlink_to(Path(raw) / 'outside')
                with self.assertRaises(SystemExit): receiver.release_lock()
            finally:
                receiver.LOCK = original

    def test_failed_cutover_restores_exact_old_caddy_and_health(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'caddy'; old = 'reverse_proxy 127.0.0.1:8792\n'; new = 'reverse_proxy 127.0.0.1:8791\n'
            path.write_text(old)
            old_sha = receiver.digest(path)
            original_path, original_run, original_health = receiver.CADDY, receiver.run, receiver.wait_health
            calls = []
            receiver.CADDY = path
            receiver.run = lambda *args, **kwargs: calls.append(args)
            receiver.wait_health = lambda url: calls.append(('health', url))
            try:
                receiver.write_atomic(path, new)
                with self.assertRaises(RuntimeError):
                    # Simulate a failing reload after our write; rollback must leave the old state.
                    receiver.run = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('fake caddy failure')) if args[:2] == ('caddy', 'validate') else calls.append(args)
                    try:
                        receiver.restore_caddy(old, old_sha, '8792', receiver.digest(path))
                    except RuntimeError:
                        raise
                self.assertEqual(path.read_text(), old)
                self.assertEqual(receiver.caddy_upstream(path.read_text()), '8792')
            finally:
                receiver.CADDY, receiver.run, receiver.wait_health = original_path, original_run, original_health
