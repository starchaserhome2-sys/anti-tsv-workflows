from pathlib import Path
import runpy
import tempfile
import unittest


FITNESS = runpy.run_path(str(Path(__file__).resolve().parents[1] / "quality" / "fitness.py"))


class ArchitectureMutationTests(unittest.TestCase):
    def test_domain_importing_host_entry_point_or_external_sdk_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)
            (src / "server.py").touch()
            (src / "change.py").write_text("from . import server\nimport host_only_sdk\n")
            failures = FITNESS["boundary_errors"](src)
            self.assertEqual(len(failures), 2)
            (src / "change.py").write_text("from hashlib import sha256\n")
            self.assertEqual(FITNESS["boundary_errors"](src), [])
