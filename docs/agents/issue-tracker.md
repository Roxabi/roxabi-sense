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

| Label | τ | κ | Delivery and review budget |
|---|---|---|---|
| `size:S` | S | 1–3 | No SC→Test matrix or decision brief; one independent reviewer, at most one round. |
| `size:M` | M | 4–6 | SC→Test matrix in the PR body; native `/feature` writes the decision brief. One independent reviewer, at most two rounds. |
| `size:L` | L | 7 | Same as M; one independent reviewer plus one targeted reviewer per affected risk axis (authn/authz, organization isolation, migrations, external effects: real sends, payments, production). At most three rounds. |
| `size:XL` | XL | 8–10 | Never implemented: before any branch or worktree split into children at most L via `issue-triage create --parent "#N"`; XL remains the parent and is never delivered. |

For manual OMP reviews only, `review-loop` governs the budget. Beyond the initial tier limit, only diagnosed technical fixes within that budget and the existing mandate may proceed with recorded authority. The budget grants no consent. Independent review of the exact head and all merge requirements still apply.

### Review rules

1. Review starts on the draft PR head, never plans, slices, candidates, local diffs or claims before a PR exists. Framing decisions go to the operator (`grilling`) or `codebase-design`.
2. Review the diff against the issue's acceptance criteria, not the framing.
3. A round is one full review of a head by the tier's reviewers, then its corrections.
4. After corrections, the same reviewers check only the delta since the reviewed head, confirm every blocking finding is fixed and bind their verdict to the new head. This is not a new round unless the delta leaves or introduces a blocking defect; non-blocking remarks become known limits or follow-up issues.
5. Write a witness (falsifying) test only for a blocking finding possible in normal use.
6. The round counter belongs to the PR; renaming or re-prefixing rounds never resets it. At the tier's bound, outside the continuation above, the operator decides to redesign, split, abandon or merge with an explicitly accepted and recorded risk exception.
7. R-advisor, elon and R-architect run only on explicit operator request.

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
