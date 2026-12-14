# RM-002 — Prompt register (stories)

[Epic and increments](../README.md) · [Progress and evidence](../progress.md)

Each implementation prompt is one **story** (or a time-boxed **spike**) and is delivered as
one PR. Create prompts from the
[implementation-prompt template](../../templates/implementation-prompt.md), one at a time and
only when the owner requests it. Do not create placeholder files.

| Story | Title | Increment | Type | Depends on | Evidence tier | Status | Branch / PR / evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [RM-002/001](001-reproducible-green-baseline.md) | Reproducible green baseline | RM-002-P1 | Story | E01–E20 resolved | Release-grade | **Done** | Merged in [PR #21](https://github.com/DioneGate/ariaephemeris/pull/21) at `efad436` (1 Dec 2026); [baseline evidence](../progress.md#r10-baseline-replay--rm-002001-1-december-2026) |
| [RM-002/002](002-lunar-nodes-and-mean-lilith.md) | Lunar nodes and mean Lilith | RM-002-P2 | Story | RM-002/001 Done; E01, E04, E07, E12, E14 | Pilot-grade | **Done** | Merged in [PR #23](https://github.com/DioneGate/ariaephemeris/pull/23) at `a46c3e2` (5 Dec 2026), implementation `0ce665f`; [evidence](../progress.md#rm-002002-lunar-nodes-and-mean-lilith--1-december-2026) |
| [RM-002/003](003-durable-eop-archive-and-ci.md) | Durable Earth-orientation archive and CI restore | RM-002-P1 | Story | RM-002/002 Done; owner approved a public data release (14 Dec 2026) | Pilot-grade | Ready | Not started; for Codex |
| [RM-002/004](004-chart-angles-vertex-sect-fortune.md) | Chart angles with rates, Vertex, sect and Part of Fortune | RM-002-P2 | Story | RM-002/002 Done; E01, E04, E07, E08, E12 | Pilot-grade | In review | [PR #26](https://github.com/DioneGate/ariaephemeris/pull/26) (`69574fb`); [evidence](../progress.md#rm-002004-chart-angles-vertex-sect-and-part-of-fortune--14-december-2026) |

Numbering is consecutive across the whole roadmap: RM-002/001, RM-002/002, and so on. These are
unrelated to RM-001 prompt numbers and to any similarly numbered item in the Aria Galaxy
repository. Use the framework statuses. A story stays **In review** until its merge is
verified, and becomes **Done** only after acceptance and merge.
