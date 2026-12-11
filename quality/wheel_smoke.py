"""Install the wheel into an empty environment and exercise both workflows."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, help="Wheel file or directory containing exactly one wheel")
    args = parser.parse_args()
    wheels = list(args.wheel.glob("*.whl")) if args.wheel.is_dir() else [args.wheel]
    if len(wheels) != 1:
        parser.error("Provide exactly one built wheel")
    wheel = wheels[0].resolve(strict=True)
    root = Path(__file__).resolve().parents[1]
    with TemporaryDirectory(prefix="tsv-wheel-") as temp:
        scratch = Path(temp)
        prefix = scratch / "env"
        venv.EnvBuilder(with_pip=True).create(prefix)
        python = prefix / "bin" / "python"
        if not python.exists():
            python = prefix / "Scripts" / "python.exe"

        def run(*command, output=False):
            result = subprocess.run([python, "-I", *command], cwd=scratch, check=True, timeout=180,
                                    stdout=subprocess.PIPE if output else None, text=True)
            return result.stdout

        run("-m", "pip", "install", "--no-index", "--no-deps", str(wheel))
        skill_root = prefix / "share" / "anti-tsv-workflows" / "skills"
        skills = sorted(p.parent.name for p in skill_root.glob("*/SKILL.md"))
        expected = sorted(p.name for p in (root / "skills").iterdir() if p.is_dir())
        if skills != expected or not skills:
            raise RuntimeError("Installed distribution omitted a skill")
        for name in skills:
            shipped = (skill_root / name / "SKILL.md").read_bytes()
            if shipped != (root / "skills" / name / "SKILL.md").read_bytes():
                raise RuntimeError(f"Installed instructions differ for {name}")
        config_script = skill_root.parent / "hosts" / "config.py"
        for host in ("codex", "antigravity", "hermes"):
            fragment = run(str(config_script), host, "liaison", "--db",
                           str(scratch / "dossier.sqlite"), output=True)
            if "tsv_liaison" not in fragment:
                raise RuntimeError(f"Missing installed server entry for {host}")
        # A copy prevents unittest discovery from placing the source checkout on sys.path.
        test = scratch / "test_composition.py"
        test.write_bytes((root / "tests" / test.name).read_bytes())
        run("-m", "unittest", "discover", "-s", str(scratch), "-p", test.name, "-v")
        for host in ("codex", "antigravity", "hermes"):
            result = run("-m", "anti_tsv.hooks", host, "config", "--case", "work",
                         "--audit", str(scratch / "audit.sqlite"), output=True)
            if not json.loads(result):
                raise RuntimeError(f"Missing hook configuration for {host}")
        print(json.dumps({"wheel": wheel.name, "sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
                          "installed_skills": skills, "stdio_composition": "passed"}, indent=2))


if __name__ == "__main__":
    main()
