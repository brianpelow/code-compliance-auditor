"""Superseded regulatory citations (CMP012)."""

from __future__ import annotations

from auditor.agents.compliance import ComplianceAgent
from auditor.agents.superseded import find_superseded
from auditor.models import RepoSnapshot


def _cmp012(snap: RepoSnapshot) -> list:
    return [f for f in ComplianceAgent().run(snap).findings if f.rule_id == "CMP012"]


def test_current_citation_of_sr_11_7_is_flagged():
    hits = find_superseded({"README.md": "Model risk follows SR 11-7 expectations."})
    assert hits == {"sr-11-7": [("README.md", 1)]}


def test_line_naming_the_replacement_is_a_correction():
    text = "SR 26-2 replaced SR 11-7 on April 17, 2026."
    assert find_superseded({"README.md": text}) == {}


def test_line_saying_superseded_is_not_flagged():
    text = "OCC Bulletin 2011-12 was rescinded in 2026."
    assert find_superseded({"GOV.md": text}) == {}


def test_changelog_is_history_not_a_claim():
    assert find_superseded({"CHANGELOG.md": "- Cites SR 11-7 throughout."}) == {}


def test_cfpb_circulars_and_occ_variants():
    text = "See CFPB Circular 2022-03.\n\nOCC 2021-19 governs BSA models.\n\nSR11-7 again."
    hits = find_superseded({"src/prompts.py": text})
    assert set(hits) == {"cfpb-circular-2022-03", "occ-2021-19", "sr-11-7"}


def test_reg_b_on_the_same_line_counts_as_the_replacement():
    text = "Adverse action reasons: Regulation B, not Circular 2022-03."
    assert find_superseded({"README.md": text}) == {}


def test_agent_reads_top_level_docs_and_skips_tests():
    snap = RepoSnapshot(
        owner="o",
        name="r",
        paths=["README.md", "AI-GOVERNANCE.md", "tests/test_x.py"],
        files={
            "README.md": "Clean readme.",
            "tests/test_x.py": "assert 'SR 11-7' in text",
        },
        docs={"AI-GOVERNANCE.md": "Line one.\nExaminers ask under SR 11-7.\n"},
    )
    findings = _cmp012(snap)
    assert len(findings) == 1
    assert findings[0].path == "AI-GOVERNANCE.md"
    assert "AI-GOVERNANCE.md:2" in findings[0].detail
    assert "2026-04-17" in findings[0].detail


def test_clean_repo_has_no_cmp012(clean_repo):
    assert _cmp012(clean_repo) == []


def test_context_is_the_paragraph_not_the_line():
    text = "One of those lines cited SR 11-7\nas current after SR 26-2 rescinded it."
    assert find_superseded({"src/x.py": text}) == {}


def test_file_slugs_are_not_citations():
    assert find_superseded({"scripts/p.py": 'BODY = "corrections/2026-12-sr-11-7.md"'}) == {}


def test_removed_claim_in_a_change_list_is_history():
    text = "- Removed the claim that SR 11-7 already required retention."
    assert find_superseded({"AI-GOVERNANCE.md": text}) == {}


def test_unrelated_paragraph_does_not_excuse_a_citation():
    text = "SR 26-2 is the current guidance.\n\nExaminers expect SR 11-7 documentation."
    assert find_superseded({"README.md": text}) == {"sr-11-7": [("README.md", 3)]}
