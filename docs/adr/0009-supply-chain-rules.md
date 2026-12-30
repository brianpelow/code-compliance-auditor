# ADR 0009: Supply-chain rules, and an ADR check that reads past the folder

**Status:** Accepted
**Date:** 2026-12-30

## Context

A portfolio review in December 2026 found problems that every repository's A grade had hidden:

- Every workflow used actions by tag, and 40 CI workflows declared no token permissions.
- 18 Python repositories ignored their own lock file, so CI tested whatever versions were newest that day.
- 26 repositories had no security policy.
- 21 repositories passed CMP009 with a `docs/adr` folder that held only a two-line README.

## Decision

1. Add CMP013 (actions pinned to a commit), CMP014 (token permissions declared), CMP015 (security policy) and CMP016 (lock file committed).
2. CMP009 now looks inside an ADR or decisions folder and ignores README, index and template files.
3. CMP012 gains PCI DSS v3.2.1 and v4.0, and ISO/IEC 27001:2013.
4. CMP014 is medium, because a broad token turns a compromised action into a repository write. The others are low.

## Consequences

Scores for repositories outside this portfolio will drop where these apply. The rules follow GitHub's Actions hardening guidance and the OpenSSF Scorecard checks of the same intent. They read workflow text only, so a permissions block that is present but too broad is not flagged, except for `write-all`.
