# Changelog

## [Unreleased]

## 2026-12-30

### Fixed
- CMP009 accepted an ADR directory that held only a placeholder.
- `scripts/audit_all.py` no longer runs commands through a shell.

### Changed
- CMP012 also flags PCI DSS v3.2.1 and v4.0, and ISO/IEC 27001:2013.

### Added
- CMP013: GitHub Actions not pinned to a commit.
- CMP014: workflows without a token permissions block.
- CMP015: no security policy.
- CMP016: a Python project with no committed lock file.

### Security
- GitHub Actions are pinned to commit hashes, and workflows run with read-only tokens unless a job needs more.
- The dependency lock file is committed, checked in CI and refreshed.

## [0.2.0] - 2026-12-13

### Added
- CMP012: flags regulatory guidance cited as current after it was superseded, from a dated, sourced table (SR 11-7; OCC Bulletins 2011-12, 2021-19, 1997-24; CFPB Circulars 2022-03, 2023-03). Corrections, changelogs and archived versions are not flagged.
- Snapshots read top-level Markdown into a separate `docs` field used only by CMP012.
- ADR 0008.

## [0.1.0] - 2026-07-18

### Added
- SecurityAgent with 6 credential patterns and 6 dangerous-code rules
- ComplianceAgent with 10 governance rules mapped to public control standards
- DebtAgent with 6 maintainability signals
- VerdictAgent with weighted scoring and critical-finding grade cap
- CLI with terminal, markdown, file output, and --fail-under CI gate
- Nightly agent that audits a repository set and commits scorecards
- 50+ tests, all fixture-driven with no network calls