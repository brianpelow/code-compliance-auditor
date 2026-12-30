"""Superseded regulatory citations.

A dated table of regulatory guidance that has been rescinded, replaced or
withdrawn, and the rule that flags any repository text still citing it as
current. The table is the rule's only knowledge: every entry names the date
it stopped being current, what replaced it, and the public source that says so.

A citation is not flagged when its paragraph (the run of non-blank lines
around it) also names the replacement or says the item was superseded,
removed or corrected. That keeps corrections, changelogs and history from
being reported as the stale claim they correct. Context is the paragraph, not
the line, because prose and docstrings wrap mid-sentence.

This module lives under auditor/agents/, so the security and debt scanners
skip it: the citations below are the patterns, not instances of them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SupersededCitation:
    key: str
    label: str
    pattern: re.Pattern[str]
    superseded_on: str
    replaced_by: str
    replacement_pattern: re.Pattern[str]
    source: str


_SR_26_2 = re.compile(r"\bSR[\s-]?26-2\b", re.IGNORECASE)
_OCC_2026_13 = re.compile(r"\b(?:OCC\s+)?(?:Bulletin\s+)?2026-13\b", re.IGNORECASE)
_REG_B = re.compile(r"\b(?:Regulation\s+B|Reg\.?\s+B|ECOA|12\s+CFR\s+(?:Part\s+)?1002)\b", re.IGNORECASE)

SR_SOURCE = "https://www.federalreserve.gov/supervisionreg/srletters/sr2602.htm"
OCC_SOURCE = "https://www.occ.gov/news-issuances/bulletins/2026/bulletin-2026-13.html"
CFPB_SOURCE = "https://www.consumerfinance.gov/compliance/guidance/withdrawn-guidance/"

TABLE: tuple[SupersededCitation, ...] = (
    SupersededCitation(
        key="sr-11-7",
        label="SR 11-7 (Supervisory Guidance on Model Risk Management)",
        # Case-sensitive: citations write "SR"; lowercase slugs such as
        # "2026-12-sr-11-7.md" are file names, not citations.
        pattern=re.compile(r"\bSR[\s-]?(?:[Ll]etter\s+)?11-7\b"),
        superseded_on="2026-04-17",
        replaced_by="SR 26-2, which excludes generative and agentic AI from its scope",
        replacement_pattern=_SR_26_2,
        source=SR_SOURCE,
    ),
    SupersededCitation(
        key="occ-2011-12",
        label="OCC Bulletin 2011-12 (Sound Practices for Model Risk Management)",
        pattern=re.compile(r"\bOCC(?:\s+Bulletin)?\s+2011-12\b", re.IGNORECASE),
        superseded_on="2026-04-17",
        replaced_by="OCC Bulletin 2026-13",
        replacement_pattern=_OCC_2026_13,
        source=OCC_SOURCE,
    ),
    SupersededCitation(
        key="occ-2021-19",
        label="OCC Bulletin 2021-19 (BSA/AML model risk management statement)",
        pattern=re.compile(r"\bOCC(?:\s+Bulletin)?\s+2021-19\b", re.IGNORECASE),
        superseded_on="2026-04-17",
        replaced_by="OCC Bulletin 2026-13",
        replacement_pattern=_OCC_2026_13,
        source=OCC_SOURCE,
    ),
    SupersededCitation(
        key="occ-1997-24",
        label="OCC Bulletin 1997-24 (Credit Scoring Models: Examination Guidance)",
        pattern=re.compile(r"\bOCC(?:\s+Bulletin)?\s+1997-24\b", re.IGNORECASE),
        superseded_on="2026-04-17",
        replaced_by="OCC Bulletin 2026-13",
        replacement_pattern=_OCC_2026_13,
        source=OCC_SOURCE,
    ),
    SupersededCitation(
        key="cfpb-circular-2022-03",
        label="CFPB Circular 2022-03 (adverse action and complex algorithms)",
        pattern=re.compile(r"\b(?:CFPB\s+)?Circular\s+2022-03\b", re.IGNORECASE),
        superseded_on="2025-05-12",
        replaced_by="ECOA and Regulation B (12 CFR 1002.9), which still require specific reasons",
        replacement_pattern=_REG_B,
        source=CFPB_SOURCE,
    ),
    SupersededCitation(
        key="cfpb-circular-2023-03",
        label="CFPB Circular 2023-03 (adverse action and sample forms)",
        pattern=re.compile(r"\b(?:CFPB\s+)?Circular\s+2023-03\b", re.IGNORECASE),
        superseded_on="2025-05-12",
        replaced_by="ECOA and Regulation B (12 CFR 1002.9), which still require specific reasons",
        replacement_pattern=_REG_B,
        source=CFPB_SOURCE,
    ),
    SupersededCitation(
        key="pci-dss-4-0",
        label="PCI DSS v4.0",
        pattern=re.compile(r"\bPCI[\s-]DSS\s+v?(?:3\.2(?:\.1)?|4\.0)(?!\.?\d)", re.IGNORECASE),
        superseded_on="2024-12-31",
        replaced_by="PCI DSS v4.0.1",
        replacement_pattern=re.compile(r"\b4\.0\.1\b"),
        source="https://www.pcisecuritystandards.org/document_library/",
    ),
    SupersededCitation(
        key="iso-27001-2013",
        label="ISO/IEC 27001:2013",
        pattern=re.compile(r"\bISO(?:/IEC)?\s*27001:2013\b", re.IGNORECASE),
        superseded_on="2025-10-31",
        replaced_by="ISO/IEC 27001:2022, which renumbers the Annex A controls",
        replacement_pattern=re.compile(r"\b27001:2022\b"),
        source="https://www.iso.org/standard/27001",
    ),
)

# Words that mark a line as describing the change rather than relying on the
# superseded item.
HISTORY_WORDS = re.compile(
    r"\b(supersed\w*|replac\w*|rescind\w*|rescission|withdr[ae]w\w*|formerly|retired|"
    r"no longer|previously|removed|correct(?:ion|ed|s)?|stale|outdated)\b",
    re.IGNORECASE,
)

# Files that record history by design.
HISTORY_FILES = ("changelog",)


def _is_history_file(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    return name.startswith(HISTORY_FILES)


def find_superseded(files: dict[str, str]) -> dict[str, list[tuple[str, int]]]:
    """Map each superseded citation key to the (path, line) pairs citing it as current."""
    hits: dict[str, list[tuple[str, int]]] = {}
    for path in sorted(files):
        if _is_history_file(path):
            continue
        for start, block in _paragraphs(files[path]):
            text = " ".join(block)
            for entry in TABLE:
                if not entry.pattern.search(text):
                    continue
                if entry.replacement_pattern.search(text) or HISTORY_WORDS.search(text):
                    continue
                for offset, line in enumerate(block):
                    if entry.pattern.search(line):
                        hits.setdefault(entry.key, []).append((path, start + offset))
    return hits


def _paragraphs(text: str) -> list[tuple[int, list[str]]]:
    """Runs of non-blank lines, each with its 1-based starting line number."""
    out: list[tuple[int, list[str]]] = []
    block: list[str] = []
    start = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            if not block:
                start = lineno
            block.append(line)
        elif block:
            out.append((start, block))
            block = []
    if block:
        out.append((start, block))
    return out


BY_KEY = {entry.key: entry for entry in TABLE}
