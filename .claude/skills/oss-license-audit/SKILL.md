---
name: oss-license-audit
description: Check a local project for missing, restricted or unapproved package licenses with Syft and Grant.
---

Run `bash "$TOOLKIT/tools/license-audit.sh" PROJECT NEW_REPORT_DIR [POLICY]` with TOOLKIT set to the toolkit checkout. Retain the SBOM and both policy reports. For each finding identify the package, declaration and upstream license evidence. Inspect loose scripts, bundled assets, notices and service terms separately. An empty inventory or a failed check leaves the audit incomplete. A pass conveys no legal approval.
