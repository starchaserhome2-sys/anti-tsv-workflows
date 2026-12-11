"""Qualify pinned Dots calendar candidates with the maintained project's own tests."""

from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree


SOURCE = "mlqahftss/edge_engine/calendar_coverage_contract.py"
TESTS = (
    "mlqahftss/tests/test_calendar_coverage_contract.py",
    "mlqahftss/tests/test_f13_timezone_validation.py",
)
EXPECTED_FILES = {
    SOURCE: "874f64175c1060a7ed540d4d02d02b06196602d8515fe1b14a466eb4f703e805",
    TESTS[0]: "c75563bfebfc4ebfabab0a0d8e040c3dce56b17d436985b51e6af2ea57c2e254",
    TESTS[1]: "f3e1eb57da5f41310686bc9e50cf8f7c46bf565dc9405f65239f0ea0fab15904",
    "mlqahftss/__init__.py": "63fe2c33e4d54ac6469b74b37fe2dcd67906f84ba4749fa098cce918e09f404b",
    "mlqahftss/edge_engine/__init__.py": "cfa8ede0df099145aa72668894cbd4e50f2ff2881e435fe90fba3b842f0e7de4",
}
MUTANT_SHA256 = "185aaac399508180cfb8dd215788ca62d8d2ec4be101d590fddf1be68eda9a87"
ARCHIVE_REVISION = "901d115a2d2bb15801a045fc0356934a84bbc9f3"
ARCHIVE_SHA256 = "414664ce409e66211edfd98c9f5d78cf9375a4d46b267cd4aa03f888c07bfe40"
# Hash of the 24 sorted qualified pytest case names, including parameter IDs.
CASE_NAMES_SHA256 = "284a15c593a18a1811c09e4fa76a24e3ddf66c554e577e8bdc3df3e0036a8c9c"


def _sha(data):
    return sha256(data).hexdigest()


def _environment():
    versions = {"python": platform.python_version(), "interpreter": platform.python_implementation()}
    for name in ("pytest", "tzdata"):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


class DotsCalendarProfile:
    requirement = "dots-calendar-coverage-v1"
    criteria = {
        "scope": "Qualify the pinned maintained Dots calendar coverage module using its native tests.",
        "coverage": "Only complete OPEN bars are expected. Missing OPEN bars must produce an exact gap.",
        "timezone": "Malformed timezone inputs must retain lineage and yield a typed unknown result.",
        "verification": "Run all 24 identified native cases against the submitted bytes in a fresh process.",
    }

    def __init__(self, root: Path):
        self.root = Path(root).resolve()

    def builtin_candidates(self):
        return {"seed": MUTANT_SHA256, "repair": EXPECTED_FILES[SOURCE], "archived": ARCHIVE_SHA256}

    def suite_identity(self):
        manifest = {
            "verifier": _sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
            "inputs": EXPECTED_FILES,
            "environment": _environment(),
        }
        return _sha(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode())

    def _frozen_inputs(self, submitted):
        if submitted not in self.builtin_candidates().values():
            raise ValueError("The submitted bytes are outside this Dots study.")
        files = {}
        for name, expected in EXPECTED_FILES.items():
            data = (self.root / name).read_bytes()
            if _sha(data) != expected:
                raise ValueError(f"The Dots snapshot differs at {name}.")
            files[name] = data
        if submitted == ARCHIVE_SHA256:
            archive = subprocess.run(
                ["git", "--no-replace-objects", "-C", str(self.root), "cat-file", "blob",
                 f"{ARCHIVE_REVISION}:{SOURCE}"],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=15, check=False,
            )
            if archive.returncode:
                raise ValueError("The pinned Dots Git object is unavailable.")
            files[SOURCE] = archive.stdout
        elif submitted == MUTANT_SHA256:
            old = b"CoverageState.GAP_INCOMPLETE"
            if files[SOURCE].count(old) != 1:
                raise ValueError("The controlled mutation requires one matching decision.")
            files[SOURCE] = files[SOURCE].replace(old, b"CoverageState.COMPLETE")
        if _sha(files[SOURCE]) != submitted:
            raise ValueError("The frozen candidate differs from the submitted bytes.")
        return files

    def verify(self, db, candidate_sha256):
        """Execute from frozen files on each call. The workflow owns the receipt journal."""
        receipt = {
            "candidate_sha256": candidate_sha256, "verifier_sha256": self.suite_identity(),
            "origin": "dots-native-pytest", "checks": [], "traces": [],
            "outcome": "UNRESOLVED", "passed": False,
        }
        try:
            files = self._frozen_inputs(candidate_sha256)
            if None in _environment().values():
                raise ValueError("The native suite requires pytest and tzdata.")
            with TemporaryDirectory(prefix="dots-calendar-testops-") as scratch:
                stage = Path(scratch)
                for name, data in files.items():
                    destination = stage / ("tests/" + Path(name).name if name in TESTS else name)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(data)
                env = os.environ.copy()
                for key in ("PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
                    env.pop(key, None)
                env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONNOUSERSITE="1", PYTHONTZPATH="")
                completed = subprocess.run(
                    [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                     "--noconftest", "--rootdir=.", "--junitxml=results.xml",
                     *["tests/" + Path(name).name for name in TESTS]],
                    cwd=stage, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=45, check=False,
                )
                if completed.returncode not in (0, 1):
                    raise ValueError(f"The native pytest process exited {completed.returncode}.")
                cases = ElementTree.parse(stage / "results.xml").findall(".//testcase")
            checks = []
            for case in cases:
                if case.find("skipped") is not None or case.find("error") is not None:
                    raise ValueError("The native suite reports a skipped case or infrastructure error.")
                checks.append({
                    "name": case.attrib["classname"] + "::" + case.attrib["name"],
                    "passed": case.find("failure") is None,
                })
            names = sorted(row["name"] for row in checks)
            if len(names) != 24 or _sha("\n".join(names).encode()) != CASE_NAMES_SHA256:
                raise ValueError("The native result does not identify the 24 pinned test cases.")
            passed = all(row["passed"] for row in checks)
            if passed != (completed.returncode == 0):
                raise ValueError("The pytest exit status conflicts with the recorded decisions.")
            return {**receipt, "checks": checks, "passed": passed, "outcome": "PASS" if passed else "FAIL"}
        except (OSError, subprocess.TimeoutExpired, ElementTree.ParseError, KeyError):
            return {**receipt, "reason": "The native verifier could not produce a complete receipt."}
        except ValueError as exc:
            return {**receipt, "reason": str(exc)}

    def rehearsal_suite(self):
        from research.dots_calendar.packets import rehearsal_suite

        return rehearsal_suite(self.root)
