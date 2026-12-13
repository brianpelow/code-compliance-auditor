# Changelog

## [Unreleased]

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