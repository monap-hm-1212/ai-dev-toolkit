"""Review every Syft license declaration, including mixed-license packages."""
import json
import re
import sys
from pathlib import Path


def review(sbom, policy):
    allowed = policy["allow"]
    if (not isinstance(allowed, list) or not allowed
            or not all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9.+-]+", x) for x in allowed)
            or policy != {"allow": allowed, "require-license": True, "require-known-license": True}):
        raise ValueError("policy requires exact license IDs and both license checks")
    packages = sbom["artifacts"]
    if not isinstance(packages, list) or not packages:
        raise ValueError("empty or invalid package inventory")
    findings = []
    for package in packages:
        for item in package.get("licenses") or [{}]:
            value = item.get("spdxExpression") or item.get("value") or "NOASSERTION"
            if value in {"NOASSERTION", "NONE", "UNKNOWN"} or value.startswith("LicenseRef-"):
                reason = "unknown"
            elif re.search(r"(?:A?GPL|LGPL|MPL|EPL|CDDL|CC-BY-NC|non.?commercial)", value, re.I):
                reason = "restricted"
            elif value not in allowed:
                reason = "unapproved"
            else:
                continue
            findings.append({"package": package["name"], "license": value, "review": reason})
    return findings


if __name__ == "__main__":
    findings = review(*(json.loads(Path(p).read_text()) for p in sys.argv[1:]))
    print(json.dumps(findings, indent=2))
    sys.exit(bool(findings))
