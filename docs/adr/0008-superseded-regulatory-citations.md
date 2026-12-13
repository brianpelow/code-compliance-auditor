# 0008. Flag regulatory guidance cited after it was superseded

**Status:** Accepted (December 2026)

## Context

On April 17, 2026, SR 26-2 and OCC Bulletin 2026-13 replaced SR 11-7 and rescinded OCC Bulletins 2011-12, 1997-24 and 2021-19. The CFPB had already withdrawn adverse action Circulars 2022-03 and 2023-03 on May 12, 2025.

This portfolio kept citing SR 11-7 as current for months afterward. The governance framework said examiners ask for decision records "under SR 11-7". The regulation tracker's fallback text told readers to review against "current SR 11-7 expectations" in 30 published digests. A person found both. No rule here would have, although a superseded citation is as deterministic a fact as a missing LICENSE file.

## Decision

CMP012 flags any citation of an item in a dated table of superseded guidance. Each entry records the date it stopped being current, what replaced it, and the public source that says so. The table is the rule's only knowledge. Adding an entry is a reviewed change with a source, not a judgment the rule makes at run time.

The rule reads the README, source files and top-level Markdown. Top-level Markdown is held in a separate `docs` field on the snapshot so prose never feeds the code and debt rules. Archived copies below the top level, such as `versions/`, are not read: preserving an old version is not citing it.

A citation is a correction, not a claim, when its paragraph also names the replacement or says the item was superseded, removed or corrected. CHANGELOG files are history and are skipped. Context is the paragraph rather than the line, because prose and docstrings wrap mid-sentence. SR citations match only in uppercase, so file slugs such as `2026-12-sr-11-7.md` do not count.

Severity is medium. A stale citation misstates the regulatory basis for a control, but it does not by itself create the control gap.

## Consequences

**Verified:** Run against all 44 portfolio repositories after the December corrections, the rule reports nothing. Run against the May 2026 text of AI-GOVERNANCE.md, it flags lines 59 and 113. Run against the tracker's synthesizer before the fix, it flags the canned SR 11-7 line. It catches the defect that started the December review and stays quiet on the corrections.

**Accepted:** A paragraph that mentions a replacement for an unrelated reason excuses a stale citation in the same paragraph. That trades a rare false negative for not flagging every correction, which would teach readers to ignore the rule (ADR 0003).

**Maintained:** The table goes stale too. Each new rescission needs an entry, and each entry needs its source.
