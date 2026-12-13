"""Project configuration and transactional, append-only histories."""
import difflib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from records import digest, ident, read, sanitize


class Project:
    def __init__(self, path):
        self.root = Path(path).resolve().parent
        self.config = read(path)
        aliases = self.config["actions"]
        for value in aliases.values():
            ident(value)
        tasks = self.config["tasks"]
        for t in tasks:
            ident(t["category"])
        if not isinstance(self.config["model"], dict) or not self.config["model"].get("name"):
            raise ValueError("Trial model needs a name")
        threshold = self.config["min_score"]
        if type(threshold) not in (int, float) or not 0 <= threshold <= 1:
            raise ValueError("min_score must be between zero and one")
        self.tasks = {ident(t["id"]): t for t in tasks}
        inputs = {digest(t["input"]) for t in tasks}
        splits = {t["split"] for t in tasks}
        if (len(tasks) != len(self.tasks) or len(inputs) != len(tasks)
                or splits != {"evolution", "validation", "test"}):
            raise ValueError("Provide unique task IDs and inputs across all three splits")
        self.db = sqlite3.connect(self.root / "evolution.sqlite3", timeout=5)
        self.db.execute("""CREATE TABLE IF NOT EXISTS history
            (seq INTEGER PRIMARY KEY, kind TEXT, id TEXT, data TEXT, time TEXT)""")
        self.db.execute("BEGIN IMMEDIATE")
        # Pin the split assignment, including inputs, across invocations.
        manifest = {t["id"]: [t["split"], digest(t["input"])] for t in tasks}
        previous = self.latest("manifest", "tasks", optional=True)
        if previous is None:
            self.save("manifest", "tasks", manifest)
            for key, terms in self.config.get("categories", {}).items():
                if not terms or not all(isinstance(v, str) and v.strip() for v in terms):
                    raise ValueError("Categories need matching terms")
                self.save("category", ident(key), dict(terms=terms, evidence="initial"))
            rules = self.config.get("initial_rules", {})
            for key, rule in rules.items():
                ident(key)
                self.latest("category", rule["category"])
                if not isinstance(rule["text"], str) or not rule["text"].strip():
                    raise ValueError("Empty initial rule")
            self.save("skills", "active", rules)
        elif previous != manifest:
            raise ValueError("Dataset changed. Use a new experiment directory.")

    def task(self, key):
        return self.tasks[key]

    def save(self, kind, key, value):
        self.db.execute("INSERT INTO history(kind,id,data,time) VALUES(?,?,?,?)",
                        (kind, key, json.dumps(value, allow_nan=False), datetime.now(timezone.utc).isoformat()))
        return key

    def entries(self, kind):
        return [(i, json.loads(v)) for i, v in self.db.execute(
            "SELECT id,data FROM history WHERE kind=? ORDER BY seq", (kind,))]

    def latest(self, kind, key, optional=False):
        row = self.db.execute("SELECT data FROM history WHERE kind=? AND id=? ORDER BY seq DESC LIMIT 1",
                              (kind, key)).fetchone()
        if row:
            return json.loads(row[0])
        if not optional:
            raise ValueError("Unknown " + kind)

    def skills(self):
        current = self.latest("skills", "active", optional=True)
        return current if current is not None else {}

    def diagnose(self, run):
        log = self.latest("run", run)
        human, evaluator = log["feedback"], log["evaluation"]
        cause = human.get("cause") or (not evaluator["passed"] and evaluator.get("cause"))
        if not cause and not evaluator["passed"]:
            # Prefer a project diagnosis for a known failed check or observed behavior.
            for pattern in self.config.get("failure_patterns", []):
                if (("check" in pattern and pattern["check"] == evaluator.get("check"))
                        or ("action" in pattern and pattern["action"] in log["actions"])):
                    cause = pattern["cause"]
                    break
        if not cause:
            raise ValueError("An actionable failure cause is required")
        cats = dict(self.entries("category"))
        matches = [k for k, v in cats.items() if any(
            term.casefold() in cause.casefold() for term in v["terms"])]
        if len(matches) > 1:
            raise ValueError("Ambiguous cause. Refine category terms.")
        key = matches[0] if matches else "err-" + digest(cause.casefold())[:16]
        return dict(category=key, new=not matches, cause=cause, evidence=run,
                    correction=human.get("correction") or evaluator.get("correction"))

    def propose(self, run, rule, edit, removal):
        rule = ident(rule)
        diagnosis = self.diagnose(run)
        cat = diagnosis["category"]
        if diagnosis["new"]:
            self.save("category", cat, dict(terms=[diagnosis["cause"]], evidence=run))
        base = self.skills()
        old = base.get(rule)
        if old and old["category"] != cat:
            raise ValueError("Rule belongs to another category")
        for previous in self.entries("proposal"):
            prior = previous[1]
            if prior["rule"] == rule and prior["category"] != cat:
                raise ValueError("Rule identifier already assigned")
        body = edit or diagnosis["correction"]
        if removal and not old:
            raise ValueError("Cannot remove an absent rule")
        if not removal and (not isinstance(body, str) or not body.strip()):
            raise ValueError("Supply a correction or reviewed rule text")
        body = sanitize(body, self.config.get("redact", []))
        new = None if removal else dict(category=cat, text=body)
        if old == new:
            raise ValueError("Empty change")
        return self.patch(base, rule, cat, old, new, run)

    def prune(self, rule):
        from trials import fingerprint, programs
        base = self.skills()
        report = self.latest("attribute", rule)
        if (report.get("baseline") != digest(base)
                or report["conditions"] != fingerprint(self, programs(self))
                or report["classification"] not in {"neutral", "harmful"}):
            raise ValueError("Pruning requires a current neutral or harmful ablation")
        old = base[rule]
        return self.patch(base, rule, old["category"], old, None, report["id"])

    def patch(self, base, rule, cat, old, new, run):
        proposal = dict(base=digest(base), rule=rule, category=cat, old=old, new=new, evidence=run)
        proposal["patch"] = list(difflib.unified_diff(
            (old["text"] if old else "").splitlines(), (new["text"] if new else "").splitlines(),
            "baseline/" + rule, "candidate/" + rule, lineterm=""))
        key = digest(proposal)
        self.save("proposal", key, proposal)
        return key

    def variants(self, key):
        p = self.latest("proposal", key)
        base = self.skills()
        if p["base"] != digest(base):
            raise ValueError("Stale proposal. Rebuild and validate against active skills.")
        candidate = base.copy()
        if p["new"] is None:
            del candidate[p["rule"]]
        else:
            candidate[p["rule"]] = p["new"]
        return p, base, candidate
