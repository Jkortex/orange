# PR Readiness

Authors own reviewability. If reviewers cannot understand the PR, the usual cause is an unprepared PR, not a bad reviewer.

## Title: state the what

Rules:

- State what changed
- ≤80 characters
- Use a category prefix
- Let reviewers enter the right mindset from the title alone

Five-stage evolution:

```text
bug fix for invoice issue
fix issue #1462
fix incorrect invoice calculation (issue #1462)
fix: invoice calculates incorrectly because of decimal point being in the wrong place, causing subtotal to be wrong
fix: misplaced decimal point miscalculates invoice subtotal
```

Best: short, specific, hints at where to look.

Prefixes:

| Prefix | Use for | Example |
|---|---|---|
| `feat:` / `feat(component):` | New feature | `feat(sidenav): customize width using percentages` |
| `fix:` / `fix(component):` | Bug fix | `fix(flags): detect schedule set from env` |
| `docs:` | Documentation | `docs: fix typo in getting started` |
| `chore:` | Dependencies, lint, CI | `chore(deps): bump alpine from 3.17.3 to 3.18.0` |
| `breaking:` | Breaking change | `breaking: remove deprecated hooks, methods and options for v13` |

## Description: state the why

Never omit context / justification:

- Why was it implemented this way?
- Why was this approach chosen over the obvious one?
- What public or private discussions mattered?
- Which decisions influenced the change?
- What steps led here?

Add by type:

| Type | Include |
|---|---|
| `feat:` | Context, use cases, how to test, preview, docs, tests |
| `fix:` | Context, linked issue, before/after, how to test, docs, tests |
| `docs:` | Context, linked issue, use cases, preview |
| `chore:` | Context only |
| `breaking:` | Context, how to test, affected projects, important dates, migration/next steps, docs, tests |

"How to test" must be executable by someone else:

```text
1. Open the shopping cart page.
2. Enter HALFOFFEVERYTHING in the Discount Code input and click Apply.
3. Confirm the "You Have No Items" warning appears.
4. After dismissing the warning, confirm HALFOFFEVERYTHING is cleared.
```

Put ticket links in the description, not only in the title. Links are fine, but copy the key content into the PR.

## Labels

- Component/project
- Type: Bug / Feature / Docs / Chore
- Priority
- Platform/device/browser
- State: Good first issue / Blocked / Needs design

Start with only `Bug` and `Feature`. Label quality matters more than quantity.

## States

```text
DRAFT → READY FOR REVIEW → IN REVIEW → NEEDS FIXES → APPROVED
```

- Draft: not ready, or seeking directional feedback
- Ready for Review: author believes it is complete
- In Review: someone is reading
- Needs Fixes: small fixes; large issues go offline
- Approved: no more changes needed, can merge

The team must define which states exist, what each means, and how they transition.

## Size

- ≤500 changed lines; stay well below when possible
- <20 files
- Target: detailed review within 30 minutes

Evidence: larger PRs have lower engagement per 100 lines; more files reduce useful feedback.

When over the limit, split:

1. Make acceptance criteria explicit
2. Separate UI from business logic
3. Use feature flags
4. Separate details from integration (view/model/integration)
5. Separate refactoring from feature work

## Author self-review

Before submitting, leave your desk, stretch, get a drink, come back, and pretend you are the reviewer:

- Did I run linter / formatter / static analysis / unit tests?
- Does it meet acceptance criteria?
- Does the PR contain only necessary files?
- Can the PR alone explain the change?
- Did I consider edge cases?
- Are title, description, test steps, ticket, and labels complete?
- Any debug leftovers, commented-out code, or TODOs?
- Any docs or migration notes needed?

Nine-item reviewability checklist:

1. Succinct title
2. Clear description
3. Relevant details and context
4. Documentation complete and included
5. Meaningful, atomic commit messages
6. Tests added or updated
7. Ticket/task linked
8. Appropriate labels
9. Prechecks/tests passing
