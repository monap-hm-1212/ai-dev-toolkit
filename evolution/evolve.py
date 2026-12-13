"""Command line interface for the project's skill registry."""
import argparse
import getpass
import json
import os
import sys
import sqlite3
from uuid import uuid4
from pathlib import Path

from project import Project
from records import digest, read, record, sanitize
from trials import experiment, fingerprint, programs


def confirm(action, key):
    with open("/dev/tty", "w") as tty, open("/dev/tty") as response:
        tty.write(f"Type '{action} {key}' to authorize this exact change: ")
        tty.flush()
        if response.readline().strip() != f"{action} {key}":
            raise ValueError("Approval declined")
    return getpass.getuser()


def change(project, key, action, dry, approve=confirm):
    proposal = project.latest("proposal", key)
    if action == "apply":
        _, before, after = project.variants(key)
        report = project.latest("validate", key)
        if not report["passed"] or report["conditions"] != fingerprint(project, programs(project)):
            raise ValueError("Passing validation under current conditions is required")
        held = project.latest("test", key, optional=True)
        if held and (not held["passed"] or held["conditions"] != report["conditions"]):
            raise ValueError("Held-out result failed or conditions changed")
    else:
        active = []
        for entry in project.entries("adoption"):
            if entry[1]["action"] == "apply":
                active.append(entry)
            else:
                active.pop()
        if not active or active[-1][0] != key:
            raise ValueError("Rollback requires the latest active adoption")
        before = project.skills()
        after = active[-1][1]["snapshot"]
    review = dict(action=action, proposal=key, forward_patch=proposal["patch"], before=digest(before),
                  after=digest(after), evidence=proposal["evidence"])
    if dry:
        return review
    print(json.dumps(review, indent=2), flush=True)
    actor = approve(action, key)
    project.save("skills", "active", after)
    project.save("adoption", key, dict(**review, actor=actor, snapshot=before))
    return review


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="project JSON configuration")
    commands = parser.add_subparsers(dest="command", required=True)
    cmd = commands.add_parser("log")
    cmd.add_argument("provider", choices=["claude-code", "codex", "normalized"])
    cmd.add_argument("metadata")
    cmd.add_argument("--events", help="provider stream JSONL")
    commands.add_parser("diagnose").add_argument("run")
    cmd = commands.add_parser("category")
    cmd.add_argument("category")
    cmd.add_argument("terms", nargs="+", help="replace matching phrases")
    cmd = commands.add_parser("propose")
    cmd.add_argument("run")
    cmd.add_argument("rule")
    group = cmd.add_mutually_exclusive_group()
    group.add_argument("--text")
    group.add_argument("--remove", action="store_true")
    for command in ("validate", "test", "ablate", "apply", "rollback"):
        cmd = commands.add_parser(command)
        cmd.add_argument("proposal")
        if command in ("apply", "rollback"):
            cmd.add_argument("--dry-run", action="store_true")
    cmd = commands.add_parser("history")
    cmd.add_argument("kind", choices=["category", "run", "proposal", "validate", "test", "ablate", "attribute", "trial_error", "adoption", "skills"])
    commands.add_parser("render").add_argument("--category", help="emit the active category as Markdown")
    commands.add_parser("attribute").add_argument("rule")
    commands.add_parser("prune").add_argument("rule")
    return parser.parse_args()


def dispatch(p, a):
    if a.command == "log":
        events = []
        if a.provider != "normalized" and not a.events:
            raise ValueError("Provider adapter requires an event stream")
        if a.events:
            with open(a.events) as stream:
                item = record(p, a.provider, read(a.metadata), (json.loads(line) for line in stream if line.strip()))
        else:
            item = record(p, a.provider, read(a.metadata), events)
        return p.save("run", uuid4().hex, item)
    if a.command == "diagnose":
        return p.diagnose(a.run)
    if a.command == "category":
        previous = p.latest("category", a.category)
        terms = sanitize(a.terms, p.config.get("redact", []))
        if any(not term.strip() for term in terms):
            raise ValueError("Empty category term")
        return p.save("category", a.category, dict(previous, terms=terms))
    if a.command == "propose":
        key = p.propose(a.run, a.rule, a.text, a.remove)
        return dict(id=key, **p.latest("proposal", key))
    if a.command == "prune":
        return p.prune(a.rule)
    if a.command in ("validate", "ablate", "test", "attribute"):
        key = a.rule if a.command == "attribute" else a.proposal
        if a.command == "test" and p.latest("test", key, optional=True):
            raise ValueError("Held-out result already recorded for this candidate")
        try:
            return experiment(p, key, a.command)
        except (ValueError, KeyError, TypeError, OSError) as error:
            # Persist failed trials so an earlier passing run cannot authorize adoption.
            failure = dict(passed=False, error=str(error) if type(error) is ValueError else type(error).__name__)
            p.save("trial_error" if a.command == "test" else a.command, key, failure)
            return failure
    if a.command in ("apply", "rollback"):
        return change(p, a.proposal, a.command, a.dry_run)
    if a.command == "history":
        return [dict(id=i, time=t, data=json.loads(v)) for i, t, v in p.db.execute(
            "SELECT id,time,data FROM history WHERE kind=? ORDER BY seq", (a.kind,))]
    if a.category:
        blocks = [f"<!-- rule {key} -->\n{rule['text']}" for key, rule in p.skills().items()
                  if rule["category"] == a.category]
        return "\n\n".join(blocks)
    return p.skills()


if __name__ == "__main__":
    os.umask(0o077)
    args = cli()
    try:
        project = Project(args.project)
        with project.db:
            result = dispatch(project, args)
        print(result if args.command == "render" and args.category else json.dumps(result, indent=2))
        if isinstance(result, dict) and result.get("passed") is False:
            sys.exit(1)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, sqlite3.Error) as error:
        # Parsing and lookup errors may contain raw user input.
        message = str(error) if type(error) is ValueError else type(error).__name__
        sys.exit("Evolution command failed: " + message)
