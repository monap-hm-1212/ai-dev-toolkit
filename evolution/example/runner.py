"""Deterministic stand-in for an agent that interprets one example instruction."""
import json
from pathlib import Path

request = json.loads(Path("request.json").read_text())
value = request["input"]
instructions = [r["text"] for r in request["rules"].values()]
trim = "Strip surrounding whitespace before returning the label." in instructions
print(json.dumps({"answer": value.strip() if trim else value, "actions": ["strip" if trim else "copy"]}))
