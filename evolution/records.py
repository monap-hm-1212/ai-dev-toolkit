"""Normalize public execution evidence before it reaches persistent storage."""
import hashlib
import json
import re
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", value):
        raise ValueError("Expected a short public identifier")
    return value


def read(path):
    return json.loads(Path(path).read_text())


def sanitize(value, patterns):
    sensitive = r"(?i)passw(or)?d|secret|token|api.?key|authorization|cookie|credential|private.?key"
    if isinstance(value, dict):
        return {key: "[redacted]" if re.search(sensitive, key) else sanitize(v, patterns)
                for key, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v, patterns) for v in value]
    if isinstance(value, str):
        filters = [r"(?s)-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----",
                   r"(?i)\bBearer\s+[^\s,;]+",
                   r"(?i)\b(?:api[_-]?key|password|token|secret)\s*[:=]\s*[^\s,;]+",
                   r"\b(?:sk-|gh[pousr]_|github_pat_|AKIA)[\w-]{8,}",
                   r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", *patterns]
        for pattern in filters:
            value = re.sub(pattern, "[redacted]", value)
    return value


def actions(provider, events):
    for event in events:
        if provider == "claude-code" and event.get("type") == "assistant":
            for part in event.get("message", {}).get("content", []):
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    yield part["name"]
        if provider == "codex" and event.get("type") == "item.completed":
            item = event["item"]
            if item["type"] in {"command_execution", "file_change", "web_search", "mcp_tool_call"}:
                yield item.get("tool", item["type"])


def record(project, provider, meta, events):
    if provider not in ("claude-code", "codex", "normalized"):
        raise ValueError("Unknown adapter")
    task = project.task(meta["task"])
    if task["split"] != "evolution":
        raise ValueError("Only evolution tasks can supply proposal evidence")
    feedback = meta.get("feedback", {})
    evaluation = meta["evaluation"]
    if type(evaluation.get("passed")) is not bool:
        raise ValueError("evaluation.passed must be boolean")
    if "check" in evaluation:
        ident(evaluation["check"])
    for item in (evaluation, feedback):
        for key in ("cause", "correction"):
            if key in item and not isinstance(item[key], str):
                raise ValueError("Expected textual evidence")
    if not isinstance(meta.get("rules"), list):
        raise ValueError("Expected a list of loaded rule IDs")
    aliases = project.config["actions"]
    observed = meta.get("actions", []) if provider == "normalized" else actions(provider, events)
    result = dict(schema=1, provider=provider, task=task["id"], split="evolution",
                  context=meta.get("context", {}), model=meta["model"],
                  skills={ident(k): ident(v) for k, v in meta["skills"].items()},
                  rules=[ident(r) for r in meta["rules"]],
                  actions=[aliases[a] for a in observed if a in aliases],
                  evaluation={k: evaluation[k] for k in ("passed", "check", "cause", "correction") if k in evaluation},
                  feedback={k: feedback[k] for k in ("cause", "correction") if k in feedback})
    if not isinstance(result["model"], dict) or not result["model"].get("name"):
        raise ValueError("Expected model configuration with a name")
    # Only explicitly approved context/model fields survive the projection.
    for field in ("model", "context"):
        allowed = project.config.get(field + "_fields", []) + (["name"] if field == "model" else [])
        result[field] = {k: v for k, v in result[field].items() if k in allowed}
    return sanitize(result, project.config.get("redact", []))
