# Review: <PR title or commit range summary>

<!-- Write the report in English. Keep code, identifiers, commands, and quoted errors unchanged. -->

- PR: <id or link, or n/a for local commit review>
- Range: <branch origin/dev...HEAD | last:2 | commit:HEAD> (<N> commits)
- Verdict: APPROVE | COMMENT | REQUEST_CHANGES | NEEDS_CONTEXT | HUMAN_REVIEW
- Risk: low | medium | high
- Scope: <files> files, +<added>/-<deleted>
- Review mode: prepare | review | process

## Evidence

| Check | Command | Result | Evidence |
|---|---|---|---|
| tests | `<cmd>` | PASS / FAIL / NOT RUN | exit code, summary |
| lint | `<cmd>` | PASS / FAIL / NOT RUN | exit code, summary |
| typecheck | `<cmd>` | PASS / FAIL / NOT RUN | exit code, summary |
| build | `<cmd>` | PASS / FAIL / NOT RUN | exit code, summary |
| secrets | `<cmd>` | PASS / FAIL / NOT RUN | no hits / paths |

## Blocking findings

### F1 [needs change] `path/to/file.ts:42`

- Observation: <what the code does>
- Why: <objective reason: ticket, convention, test, repro>
- Expected: <requested change and what done looks like>
- Confidence: high | medium | low
- Evidence: <command output, link, repro>

## Non-blocking findings

### F2 [levelup] `path/to/file.ts:88`

- Observation: <what the code does>
- Why: <objective reason>
- Expected: <requested change and what done looks like>
- Confidence: high | medium | low
- Evidence: <command output, link, repro>

## Questions / missing context

- Q1: <question> — needed to decide <what>

## Praise

- <genuine specific praise, or "None">

## Human decision required

- <approval to post comments / approve / merge / push branch / push fix>
- <risk or conflict that needs a human call>

## Next action

1. <action>
2. <action>
