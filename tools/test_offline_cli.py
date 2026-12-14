"""Opt-in tests for the reviewed system CLIs on a Bubblewrap-capable Linux host."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get("TOOLKIT_TEST_OFFLINE_CLI") == "1",
                     "set TOOLKIT_TEST_OFFLINE_CLI=1 with Syft, Grant and Promptfoo installed")
class OfflineCliTests(unittest.TestCase):
    def test_license_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            for label, license_id, reason in [
                ("approved", "MIT", None), ("copyleft", "GPL-3.0-only", "restricted"),
                ("unapproved", "Unlicense", "unapproved"), ("missing", None, "unknown")
            ]:
                with self.subTest(label=label):
                    project = work / label
                    project.mkdir()
                    package = {"name": "fixture", "version": "1.0.0", "license": "MIT"}
                    dependency = {"version": "1.2.3"}
                    if license_id:
                        dependency["license"] = license_id
                    lock = dict(package, lockfileVersion=3, packages={
                        "": dict(package, dependencies={"sample": "1.2.3"}),
                        "node_modules/sample": dependency})
                    (project / "package-lock.json").write_text(json.dumps(lock))
                    report = work / (label + "-report")
                    run = subprocess.run(["bash", ROOT / "tools/license-audit.sh", project, report],
                                         capture_output=True, text=True)
                    self.assertEqual(run.returncode, int(reason is not None), run.stderr)
                    findings = json.loads((report / "review.json").read_text())
                    self.assertEqual([(f["package"], f["review"]) for f in findings],
                                     [("sample", reason)] if reason else [])

    def test_promptfoo_comparison(self):
        run = subprocess.run(["bash", ROOT / "evolution/promptfoo/demo.sh"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 100, run.stderr)
        results = json.loads(run.stdout)["results"]
        self.assertEqual(results["stats"]["errors"], 0)
        rows = [(r["prompt"]["raw"], r["vars"]["sample"], r["repeatIndex"], r["success"])
                for r in results["results"]]
        expected = [(arm, sample, repeat, arm == "candidate" or sample == "B")
                    for arm in ["baseline", "candidate"] for sample in [" B ", "B"]
                    for repeat in range(2)]
        self.assertCountEqual(rows, expected)
