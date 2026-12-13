import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from evolve import change, dispatch
from project import Project
from records import read, record
from trials import classify, experiment

EXAMPLE = Path(__file__).parent / "example"


class FrameworkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in EXAMPLE.glob("*"):
            if path.is_file():
                shutil.copy(path, self.root)
        self.path = self.root / "project.json"
        self.p = Project(self.path)
        self.addCleanup(self.p.db.close)
        self.meta = read(self.root / "failure.json")
        self.run = self.log(self.meta)
        self.key = self.p.propose(self.run, "trim", None, False)

    def log(self, meta):
        value = record(self.p, "normalized", meta, [])
        return self.p.save("run", str(len(self.p.entries("run"))), value)

    def workers(self, program, req, timeout):
        if "observation" in req:
            return {"score": int(req["expected"] == req["observation"]["answer"])}
        self.assertNotIn("expected", req)
        trim = "trim" in req["rules"]
        return {"actions": ["strip" if trim else "copy"],
                "answer": req["input"].strip() if trim else req["input"]}

    def validate(self):
        return experiment(self.p, self.key, "validate", self.workers)

    def test_adapters_and_redaction(self):
        self.p.config["redact"] = ["SensitiveName"]
        self.meta["context"] = {"workflow": "email a@b.com SensitiveName", "other": "private"}
        self.meta["model"]["temperature"] = {"password": "secret bytes"}
        claude = read(self.root / "events.jsonl")
        codex = {"type": "item.completed", "item": {"type": "mcp_tool_call", "tool": "copy", "arguments": "private"}}
        for adapter, event in [("claude-code", claude), ("codex", codex)]:
            rec = record(self.p, adapter, self.meta, [event])
            self.assertEqual(rec["actions"], ["copy"])
            for raw in ("a@b.com", "SensitiveName", "private", "secret bytes"):
                self.assertNotIn(raw, json.dumps(rec))

    def test_governance_and_rollback(self):
        with self.assertRaises(ValueError):
            change(self.p, self.key, "apply", False)
        self.assertTrue(self.validate()["passed"])
        change(self.p, self.key, "apply", True)
        self.assertEqual(self.p.skills(), {})
        with self.assertRaises(PermissionError):
            change(self.p, self.key, "apply", False, unittest.mock.Mock(side_effect=PermissionError))
        change(self.p, self.key, "apply", False, lambda *_: "reviewer")
        self.assertIn("trim", self.p.skills())
        with self.assertRaises(ValueError):
            self.p.variants(self.key)
        change(self.p, self.key, "rollback", False, lambda *_: "reviewer")
        self.assertEqual(self.p.skills(), {})
        self.assertEqual(len(self.p.entries("adoption")), 2)

    def test_same_category_and_separate_content(self):
        meta = dict(self.meta, feedback={"cause": "Surrounding whitespace survived in a new case"})
        run = self.log(meta)
        self.assertEqual(self.p.diagnose(run)["category"], self.p.diagnose(self.run)["category"])
        other = {"other": {"category": "different", "text": "Unrelated.\nExact spacing."}}
        self.p.save("skills", "active", other)
        key = self.p.propose(self.run, "trim", None, False)
        self.assertEqual(self.p.variants(key)[2]["other"], other["other"])
        with self.assertRaises(ValueError):
            self.p.propose(self.run, "other", None, False)

    def test_separation_budgets_and_timeout(self):
        with self.assertRaises(ValueError):
            self.log(dict(self.meta, task="label-c"))
        self.p.config["max_executions"] = 7
        with self.assertRaisesRegex(ValueError, "budget"):
            self.validate()
        self.p.config["max_executions"] = 8
        with patch("trials.time.monotonic", side_effect=[1, 70]):
            with self.assertRaisesRegex(ValueError, "timed out"):
                self.validate()

    def test_ablation_and_held_out(self):
        report = experiment(self.p, self.key, "ablate", self.workers)
        self.assertEqual(report["by_category"][self.p.diagnose(self.run)["category"]], "beneficial")
        self.assertEqual(report["by_category"]["clean"], "neutral")
        for row in report["rows"]:
            self.assertEqual(row["arms"]["without"]["actions"], ["copy"])
            self.assertEqual(row["arms"]["with"]["actions"], ["strip"])
        with self.assertRaises(ValueError):
            experiment(self.p, self.key, "test", self.workers)
        self.validate()
        held = experiment(self.p, self.key, "test", self.workers)
        self.assertEqual({r["task"] for r in held["rows"]}, {"label-c", "clean-c"})
        with self.assertRaises(ValueError):
            experiment(self.p, self.key, "test", self.workers)

    def test_regression_and_stale_validation(self):
        def regresses(program, req, timeout):
            out = self.workers(program, req, timeout)
            if req.get("rules") and req.get("input") == "B":
                out["answer"] = "bad"
            return out
        report = experiment(self.p, self.key, "validate", regresses)
        self.assertFalse(report["passed"])
        with self.assertRaises(ValueError):
            change(self.p, self.key, "apply", True)
        self.validate()
        (self.root / "score.py").write_text("# changed")
        with self.assertRaises(ValueError):
            change(self.p, self.key, "apply", True)

    def test_prune_requires_intervention(self):
        category = self.p.diagnose(self.run)["category"]
        self.p.save("skills", "active", {"extra": {"category": category, "text": "Duplicate."}})
        with self.assertRaises(ValueError):
            self.p.prune("extra")
        report = experiment(self.p, "extra", "attribute", self.workers)
        self.assertEqual(report["classification"], "neutral")
        key = self.p.prune("extra")
        self.assertEqual(self.p.variants(key)[2], {})
        self.assertEqual(classify([-1, -1], 2), "harmful")
        self.assertEqual(classify([-1, 1], 2), "inconclusive")

    def test_revision_from_project_check_and_audit(self):
        self.p.config["failure_patterns"] = [{"check": "trim-check", "cause": "Leading space"}]
        cat = self.p.diagnose(self.run)["category"]
        dispatch(self.p, SimpleNamespace(command="category", category=cat, terms=["space", "whitespace"]))
        meta = dict(self.meta, evaluation={"passed": False, "check": "trim-check"})
        run = self.log(meta)
        self.assertEqual(self.p.diagnose(run)["category"], cat)
        self.assertEqual(len(self.p.entries("category")), 2)
        self.validate()
        change(self.p, self.key, "apply", False, lambda *_: "test operator")
        revision = self.p.propose(run, "trim", "Trim once.", False)
        proposal, _, after = self.p.variants(revision)
        self.assertEqual(proposal["evidence"], run)
        self.assertEqual(after["trim"]["text"], "Trim once.")
        self.assertEqual(proposal["old"]["text"], self.meta["feedback"]["correction"])

    def test_failed_retry_invalidates_passing_report(self):
        self.validate()
        self.p.config["max_executions"] = 1
        result = dispatch(self.p, SimpleNamespace(command="validate", proposal=self.key))
        self.assertFalse(result["passed"])
        self.p.config["max_executions"] = 8
        with self.assertRaises(ValueError):
            change(self.p, self.key, "apply", True)

    def test_split_manifest_and_content_duplicates(self):
        self.p.db.commit()
        cfg = read(self.path)
        cfg["tasks"][-1]["split"] = "validation"
        self.path.write_text(json.dumps(cfg))
        with self.assertRaisesRegex(ValueError, "Dataset changed"):
            Project(self.path)
        cfg["tasks"][-1]["input"] = cfg["tasks"][0]["input"]
        self.path.write_text(json.dumps(cfg))
        with self.assertRaisesRegex(ValueError, "unique"):
            Project(self.path)


if __name__ == "__main__":
    unittest.main()
