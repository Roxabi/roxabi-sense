# Issue tracker: GitHub

Issues and specs for this repo live as GitHub issues in `Roxabi/roxabi-sense`.
Infer the repo from `git remote -v`; `gh` does this automatically inside a clone.

**Reads use `gh` directly. issue-triage is the only writer of labels and
relations** — run the `issue-triage` skill's CLI (`init`, `create`, `set`, …). Nothing else writes them.
Not `gh issue create`, not `gh issue edit --add-label`, not a `Blocked by:` line in a body.

## Relations

Relations are **native GitHub**: sub-issues for parent/child, issue dependencies
for blocked-by / blocks. A `Blocked by:` line in a body is **not** a relation.

| Need | Flag |
|---|---|
| Create an issue | `create --title "..."` |
| Parent | `--parent "#N"` |
| Blocked by | `--blocked-by "#N"` |
| Tier | `--size S` \| `M` \| `L` \| `XL` |
| Priority | `--priority P0` \| `P1` \| `P2` \| `P3` |
| Change an existing issue | `set <number> <same flags>` |

### Tier is mandatory

Every ticket carries a `size:` label. It is the only source of the review tier.
A ticket without one is reviewed as M; say so out loud.

| Label | τ | κ | Delivery and review requirements |
|---|---|---|---|
| `size:S` | S | 1–3 | No SC→Test matrix or decision brief; one independent reviewer. |
| `size:M` | M | 4–6 | SC→Test matrix in the PR body; native `/feature` writes the decision brief. One independent reviewer. |
| `size:L` | L | 7 | Same as M; one independent reviewer plus one targeted reviewer per affected risk axis (authn/authz, organization isolation, migrations, external effects: real sends, payments, production). |
| `size:XL` | XL | 8–10 | Never implemented: before any branch or worktree split into children at most L via `issue-triage create --parent "#N"`; XL remains the parent and is never delivered. |

### Review rules

1. Review starts on the draft PR head, never plans, slices, candidates, local diffs or claims before a PR exists. Framing decisions go to the operator (`grilling`) or `codebase-design`.
2. Review the diff against the issue's acceptance criteria, not the framing.
3. Bind each independent verdict to the exact head SHA. After corrections, the same reviewers check the delta and confirm every blocker is fixed. Record non-blocking remarks as known limits or follow-up issues.
4. Write a witness (falsifying) test only for a blocking finding possible in normal use.
5. Only the operator can change scope, acceptance criteria or accepted risk. Record any risk exception before merge.
6. R-advisor, elon and R-architect run only on explicit operator request.

### Deferred follow-ups are siblings

A follow-up deferred out of issue A is a **sibling** of A under their shared
parent, blocked-by A — never a child of A.

### No `ready-for-agent`

This repo does not use that label. A ticket is grabbable when every blocker is
closed. Applying `ready-for-agent` would be a second copy of a fact GitHub
already computes.

## Labels in use

- `P0-critical`
- `P1-high`
- `P2-medium`
- `P3-low`
- `autorelease: pending`
- `bug`
- `documentation`
- `duplicate`
- `enhancement`
- `epic`
- `good first issue`
- `help wanted`
- `invalid`
- `question`
- `reviewed`
- `size:S`
- `size:M`
- `size:L`
- `size:XL`
- `wontfix`
