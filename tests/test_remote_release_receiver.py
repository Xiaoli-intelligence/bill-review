import hashlib
import importlib.util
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
                'files': [row('src/billkit/server/app.py', b'good')],
            }
            bad = dict(base, fingerprint='../' + 'c' * 61)
            raises(lambda: receiver.validate_release(bad, archive, script))
            duplicate = path / 'duplicate.json'
            duplicate.write_text('{"fingerprint":"' + 'c' * 64 + '","fingerprint":"' + 'd' * 64 + '"}')
            raises(lambda: receiver.unique_json(duplicate))
