# Review Focus Areas

Review in order. When an earlier area fails, later style issues usually do not matter.

## 0. Scope check

Ask: does this change do only what the PR description promises?

- Unrelated refactors, formatting, or dependency upgrades → non-blocking; suggest a separate PR.
- Renames or large refactors → confirm behavior is unchanged; ask for a navigation note.
- Generated code, vendor, lock files → skip line-by-line; verify the generator and version.

## 1. Correctness and acceptance criteria

Look for:

- Meets the PR description, ticket, and acceptance criteria.
- Boundary values, nulls, defaults, time zones, rounding, precision, sorting, pagination.
- State machines cannot enter illegal states.
- Concurrency, retries, idempotency.
- Error paths return correct results instead of swallowing failures.

Default blocking: yes.

Evidence: ticket/AC, repro steps, tests, before/after output.

Common false positive: code looks convoluted but behavior is correct. Ask about intent before judging style.

## 2. Security and permissions

Look for:

- Injection: SQL, command, template, logs, path traversal.
- XSS, CSRF, SSRF, deserialization.
- Authentication, authorization, tenant isolation, privilege escalation.
- Secrets, tokens, PII (personally identifiable information) in code, logs, or error messages.
- Known vulnerabilities in dependencies.
- Correct use of encryption, randomness, hashing.

Default blocking: yes, for any suspected security issue.

Evidence: attack path, affected data, scan result, reproduction.

Do not downgrade because it is an "internal system"; do not invent a vulnerability without an exploit path or explicit risk.

## 3. Error handling and edge cases

Look for:

- Exceptions swallowed silently.
- Retries have limits, backoff, idempotency.
- Timeouts, network loss, partial failure, rollback.
- Empty collections, single elements, huge input, malformed encoding.
- Error messages are actionable and do not leak internals.

Default blocking: when it can corrupt data, fail silently, or create an unrecoverable state.

Evidence: failure injection, logs, tests, call chain.

## 4. Tests

Look for:

- Behavior changes have corresponding tests.
- Tests verify behavior, not implementation details.
- Failure paths and boundaries are covered.
- Tests exist only to raise coverage, with no meaningful assertion.
- Tests are repeatable, without external dependencies or time/order coupling.

Default blocking: behavior change without tests, or tests failing.

Evidence: test files, run output, coverage report.

Exception: docs-only, config-only, generated code, or an explicitly waived emergency hotfix. Record the waiver.

## 5. Complexity and readability

Look for:

- Can a competent reviewer understand it in reasonable time?
- Nesting, branching, function length, too many responsibilities.
- Temporary workarounds, commented-out code, debug leftovers.
- Duplicated logic that could be consolidated.
- Cleverness that sacrifices readability.

Default blocking: too complex to change safely in the future, or a clear maintenance trap.

Evidence: specific code, call chain, team convention.

Do not package a personal style preference as a complexity problem.

## 6. Consistency and team conventions

Look for:

- Follows existing patterns, libraries, layering, and error handling.
- Does not reinvent an existing wheel.
- Does not violate `AGENTS.md`, team review agreement, lint rules, or directory conventions.
- Does not introduce two ways to do the same thing in one area.

Default blocking: major convention violation, or long-term inconsistency.

Evidence: existing code example, convention link, team review agreement entry.

Use `align:` for minor deviations; "best practice" alone is not evidence.

## 7. Naming

Look for:

- Variables, functions, classes, and files express intent.
- Vague words: `data`, `item`, `temp`, `handle`, `process`.
- Consistent with domain terminology.
- Understandable across a multilingual team.

Default blocking: naming causes misuse or misunderstanding.

Evidence: glossary, neighboring code, ticket.

Pure naming preference → `nitpick`, never blocking.

## 8. Resource management

Look for:

- Memory, connections, files, threads, goroutines, channels are released.
- No leaks, unclosed resources, or uncancelled contexts.
- Large objects are not cached accidentally.
- Expensive resources are not created inside loops.

Default blocking: possible leak or resource exhaustion.

Evidence: code path, load test, profiler, logs.

## 9. Scalability

Look for:

- Adding a type/platform/tenant requires changes in many places.
- Variable parts are hard-coded.
- Conflicts with the overall architecture.
- Can be refactored without breaking callers.

Default blocking: wrong direction that will force a major rewrite.

Evidence: architecture doc, caller list, extension points.

Do not over-design for hypothetical future needs; raise it only when there is a concrete near-term requirement.

## 10. Cross-platform compatibility

Look for:

- Path separators, case sensitivity, encoding, line endings.
- Runtime versions and platform-specific dependencies.
- Browser/device/OS differences.
- Time zones, locales, currencies, date formats.

Default blocking: will clearly fail on a target platform.

Evidence: target platform list, CI matrix, reproduction.

## 11. Documentation

Look for:

- Behavior, configuration, or API changes update the docs.
- README, examples, and migration notes remain accurate.
- Comments explain why, not repeat what.
- Deprecation and migration paths are documented.

Default blocking: public API, configuration, or migration path changes without docs.

Evidence: docs diff, links, examples.

The team must decide whether missing docs block approval; write it in the team review agreement.

## 12. LLM-assisted changes

Extra checks when the commits were produced with an LLM:

- Verify APIs, flags, packages, and versions actually exist and are compatible; do not trust plausible names.
- Check for scope creep: unrelated refactors, formatting, config, or dependency changes.
- Look for overly broad exception handling that silently degrades or swallows errors.
- Check that tests verify behavior rather than mirror the implementation, mock the code under test, or weaken existing assertions.
- Look for duplicated logic, dead scaffolding, or unnecessary new dependencies.
- Check intermediate commits for secrets, debug output, temp files, or generated artifacts that the net diff hides.

Evidence rules and default blocking levels are the same as the corresponding focus areas above.

## Pre-output self-check

- Was this issue introduced by this PR?
- Am I repeating what linter or tests already said?
- Is my evidence a convention, ticket, test, or reproduction, or just personal preference?
- If the author disagrees, can I show evidence?
- Is this blocking, or can it be a separate PR?
- Did I miss security, tests, or edge cases?
