# Debug Handoff

> Hand this document to a new debug session (`debugging-harness`). This review session is paused and refuses further review work until the user reports the fix is complete.

- Review ID: <YYYYMMDD-slug>
- Status: paused_for_debug
- Handoff Reason: <confirmed or suspected blocking bug found in review>
- Base / Head: <base_sha..head_sha; include worktree state if dirty>
- Resume Condition: <user reports fix complete with fix scope/commits/files and verification evidence>

## Possible Issues

### F1 [needs change] `path/to/file.ts:42`

- Classification: confirmed | suspected
- Observation: <what the code does>
- Why / Impact: <why it is blocking; ticket/requirement/convention/test/reproduction>
- Expected: <what done looks like>
- Blocking: yes
- Confidence: high | medium | low
- Evidence / Repro: <commands, logs, test output, file paths>
- Suggested Debug Entry: <debug-reproduce | debug-probe | debug-examine | debug-fix>

## Reviewed Scope

- <files/chunks already reviewed>

## Unreviewed Scope

- <files/chunks not yet reviewed; review resumes here after fix>

## Debug Session Return Requirements

- Fix range or changed files/commits (commits preferred; include working-tree diff if uncommitted)
- Root cause and fix summary
- Verification evidence against this handoff (baseline/fixed/rollback/independent as applicable)
- Regression tests added and side effects / related-code scan
- Remaining risks or follow-ups
