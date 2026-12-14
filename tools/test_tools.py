import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"


def load(path):
    spec = importlib.util.spec_from_file_location("fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ToolTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def run_cli(self, *args, **kwargs):
        return subprocess.run(args, cwd=self.work, capture_output=True, text=True, **kwargs)

    def test_install_targets_and_no_overwrites(self):
        for agent, root in (("claude", ".claude"), ("codex", ".agents"), ("copilot", ".github")):
            dest = self.work / root / "skills"
            dest.mkdir(parents=True)
            saved = dest / "agent-evaluation"
            saved.mkdir()
            (saved / "SKILL.md").write_text("local edits")
            (dest / "oss-license-audit").symlink_to(self.work / "absent")
            for _ in range(2):
                self.run_cli("bash", ROOT / "add-skills.sh", agent, check=True)
            self.assertEqual((saved / "SKILL.md").read_text(), "local edits")
            self.assertFalse((self.work / "absent").exists())
            self.assertTrue((dest / "oss-license-audit").is_symlink())
            self.assertTrue((dest / "structural-code-search/SKILL.md").is_file())
            self.assertTrue((dest.parent / "ai-dev-toolkit-licenses/pstack").is_file())

    def test_symlink_parent(self):
        (self.work / ".agents").symlink_to(self.work)
        self.assertNotEqual(self.run_cli("bash", ROOT / "add-skills.sh", "codex").returncode, 0)
        self.assertFalse((self.work / "skills").exists())

    def test_missing_optional_tool(self):
        for exe in ("bash", "python3", "dirname"):
            (self.work / exe).symlink_to(shutil.which(exe))
        run = self.run_cli("bash", TOOLS / "tool-check.sh", "syft", env={"PATH": str(self.work)})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("syft: missing", run.stdout)

    def test_audit_results_and_failures(self):
        # Stub the sandbox boundary with canned output. Never execute its payload.
        kit = self.work / "kit"
        shutil.copytree(TOOLS, kit / "tools")
        target = self.work / "project"
        target.mkdir()
        (kit / "sandbox.sh").write_text(
            'if [[ $PWD == "$TARGET" ]]; then cat "$FIXTURE"; exit "$SCAN"; fi\n'
            'echo grant-check; exit "$GRANT"\n')
        fixture = self.work / "fixture.json"
        for i, (licenses, scan, grant, success) in enumerate([
            (["MIT"], 0, 0, True), (["MIT", "GPL-3.0-only", "Custom"], 0, 0, False),
            ([], 0, 0, False), (["MIT"], 127, 0, False), (["MIT"], 0, 127, False),
            (["MIT"], 0, 1, False),
        ]):
            fixture.write_text(json.dumps({"artifacts": [{"name": "sample", "licenses":
                [{"value": value} for value in licenses]}]}))
            report = self.work / str(i)
            env = dict(os.environ, TARGET=str(target), FIXTURE=str(fixture), SCAN=str(scan), GRANT=str(grant))
            run = self.run_cli("bash", kit / "tools/license-audit.sh", target, report, env=env)
            self.assertEqual(run.returncode == 0, success, run.stderr)
            if i in (1, 2):
                kinds = [f["review"] for f in json.loads((report / "review.json").read_text())]
                self.assertEqual(kinds, ["restricted", "unapproved"] if i == 1 else ["unknown"])
        self.assertNotEqual(self.run_cli("bash", kit / "tools/license-audit.sh", target, report).returncode, 0)

    def test_empty_inventory_or_invalid_policy(self):
        review = load(TOOLS / "license-report.py").review
        policy = json.loads((TOOLS / "license-policy.yaml").read_text())
        with self.assertRaises(ValueError):
            review({"artifacts": []}, policy)
        with self.assertRaises(ValueError):
            review({"artifacts": [{"name": "x"}]}, dict(policy, allow=["*"]))

    def test_synthetic_provider(self):
        for filename in ("runner.py", "failure.json"):
            shutil.copy(ROOT / "evolution/example" / filename, self.work)
        shutil.copy(ROOT / "evolution/promptfoo/provider.py", self.work)
        provider = load(self.work / "provider.py")
        for arm, expected in (("baseline", " B "), ("candidate", "B")):
            for _ in range(2):
                result = provider.call_api(arm, {}, {"vars": {"sample": " B "}})
                self.assertEqual(json.loads(result["output"]), {"answer": expected})

    @unittest.skipUnless(shutil.which("ast-grep"), "optional ast-grep unavailable")
    def test_structural_examples(self):
        for lang, pattern, sample in [
            ("python", "$T.cpu()", "tensor.cpu()"), ("python", "torch.matmul($A, $B)", "torch.matmul(x,y)"),
            ("cpp", "cudaDeviceSynchronize()", "void f(){cudaDeviceSynchronize();}"),
            ("cpp", "cudaMemcpy($DST, $SRC, $N, cudaMemcpyDeviceToHost)", "void f(){cudaMemcpy(d,s,n,cudaMemcpyDeviceToHost);}"),
            ("javascript", "new Buffer($$$ARGS)", "new Buffer(42);")
        ]:
            result = self.run_cli("ast-grep", "run", "--lang", lang, "-p", pattern,
                                  "--stdin", input=sample, check=True)
            self.assertTrue(result.stdout.strip())


if __name__ == "__main__":
    unittest.main()
