"""Supply-chain rules CMP013 to CMP016, and the stricter ADR rule."""

from __future__ import annotations

from auditor.agents.compliance import ComplianceAgent
from auditor.agents.superseded import find_superseded
from auditor.models import RepoSnapshot

SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
SAFE = f"permissions:\n  contents: read\njobs:\n  t:\n    steps:\n      - uses: a/b@{SHA} # v7\n"


def rules(**kwargs) -> set[str]:
    snap = RepoSnapshot(owner="o", name="r", **kwargs)
    return {f.rule_id for f in ComplianceAgent().run(snap).findings}


def test_pinned_and_limited_workflow_is_clean() -> None:
    assert not {"CMP013", "CMP014"} & rules(workflows={".github/workflows/ci.yml": SAFE})


def test_tag_reference_is_flagged() -> None:
    assert "CMP013" in rules(workflows={"w.yml": SAFE.replace(SHA, "v7")})


def test_local_action_is_not_flagged() -> None:
    text = "permissions: {}\nsteps:\n  - uses: ./.github/actions/x\n"
    assert "CMP013" not in rules(workflows={"w.yml": text})


def test_missing_or_write_all_permissions_are_flagged() -> None:
    assert "CMP014" in rules(workflows={"w.yml": "jobs: {}\n"})
    assert "CMP014" in rules(workflows={"w.yml": "permissions: write-all\n"})


def test_security_policy_and_lock_file() -> None:
    files = {"pyproject.toml": 'dependencies = [\n  "httpx",\n]\n'}
    assert {"CMP015", "CMP016"} <= rules(paths=["pyproject.toml"], files=files)
    assert not {"CMP015", "CMP016"} & rules(
        paths=["pyproject.toml", "uv.lock", "SECURITY.md"], files=files
    )


def test_no_dependencies_needs_no_lock() -> None:
    assert "CMP016" not in rules(files={"pyproject.toml": "dependencies = []\n"})


def test_an_adr_folder_with_only_a_readme_has_no_adrs() -> None:
    assert "CMP009" in rules(paths=["docs/adr/README.md"])
    assert "CMP009" in rules(paths=["docs/quadrants.md"])
    assert "CMP009" not in rules(paths=["docs/adr/README.md", "docs/adr/0001-x.md"])


def test_superseded_standards_versions() -> None:
    assert "pci-dss-4-0" in find_superseded({"a.md": "Meets PCI-DSS v4.0 Requirement 1."})
    assert "iso-27001-2013" in find_superseded({"a.md": "Per ISO/IEC 27001:2013."})
    assert find_superseded({"a.md": "Meets PCI DSS v4.0.1 and ISO 27001:2022."}) == {}
