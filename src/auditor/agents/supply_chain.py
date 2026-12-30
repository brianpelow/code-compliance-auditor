"""Supply-chain checks over CI workflows and dependency manifests.

The rules follow GitHub's published hardening guidance for Actions and the
OpenSSF Scorecard checks Pinned-Dependencies, Token-Permissions and
Security-Policy. They read text; they never run a workflow.
"""

from __future__ import annotations

import re

from auditor.models import Finding, RepoSnapshot, Severity

_USES = re.compile(r"^\s*(?:-\s*)?uses:\s*[\"']?([^\s\"'#]+)", re.MULTILINE)
_PINNED = re.compile(r"@[0-9a-f]{40}$")
_PERMISSIONS = re.compile(r"^(\s*)permissions:", re.MULTILINE)
_WRITE_ALL = re.compile(r"^\s*permissions:\s*write-all\b", re.MULTILINE)
_PY_DEPS = re.compile(r"^dependencies\s*=\s*\[\s*[\"']", re.MULTILINE)
PYTHON_LOCKS = ("uv.lock", "poetry.lock", "pdm.lock", "requirements.lock")


def unpinned_actions(text: str) -> list[str]:
    """Actions referenced by a tag or branch. Local actions and digests are not listed."""
    return [
        ref
        for ref in _USES.findall(text)
        if not ref.startswith("./") and not _PINNED.search(ref) and "@sha256:" not in ref
    ]


def check_supply_chain(snap: RepoSnapshot, findings: list[Finding]) -> int:
    """Append findings and return the number of checks run."""
    unpinned = {p: refs for p, t in sorted(snap.workflows.items()) if (refs := unpinned_actions(t))}
    if unpinned:
        total = sum(len(refs) for refs in unpinned.values())
        findings.append(
            Finding(
                rule_id="CMP013",
                title="GitHub Actions are not pinned to a commit",
                severity=Severity.LOW,
                detail=(
                    f"{total} action reference(s) use a tag or branch, which its owner can move. "
                    f"First: {next(iter(unpinned.values()))[0]}."
                ),
                path=next(iter(unpinned)),
                remediation="Pin each action to a full commit SHA and let Dependabot update it.",
            )
        )

    loose = [
        path
        for path, text in sorted(snap.workflows.items())
        if _WRITE_ALL.search(text) or not _PERMISSIONS.search(text)
    ]
    if loose:
        findings.append(
            Finding(
                rule_id="CMP014",
                title="Workflow token permissions are not limited",
                severity=Severity.MEDIUM,
                detail=(
                    f"{len(loose)} workflow(s) declare no permissions, or write-all, so the job "
                    "token gets the repository default."
                ),
                path=loose[0],
                remediation="Add a top-level permissions block, starting from contents: read.",
            )
        )

    if not snap.has_path("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md"):
        findings.append(
            Finding(
                rule_id="CMP015",
                title="No security policy",
                severity=Severity.LOW,
                detail="There is no stated way to report a vulnerability privately.",
                remediation="Add SECURITY.md with a private reporting route.",
            )
        )

    declares = _PY_DEPS.search(snap.files.get("pyproject.toml", ""))
    if declares and not snap.has_path(*PYTHON_LOCKS):
        findings.append(
            Finding(
                rule_id="CMP016",
                title="Dependencies are not locked",
                severity=Severity.LOW,
                detail="pyproject.toml declares dependencies and no lock file is committed.",
                path="pyproject.toml",
                remediation="Commit the lock file and install from it in CI.",
            )
        )
    return 4
