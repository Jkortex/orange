# Escalation and Emergency Bypass

Default is read-only. The agent may review, draft, and run checks; humans own direction, standards, and final approval.

## Five intervention modes

| Mode | Definition | Use in code review |
|---|---|---|
| Full involvement | Human directs every step | Do not use; reserve for teaching or extremely high risk |
| Approve before action | Approve consequential actions first | Required before posting comments, pushing a branch or fix, approving, or merging |
| Approve before commit | Approve before artifacts become persistent/visible | Primary mode: agent produces report and comment drafts; human approves before publication |
| Escalate by exception | Intervene only when risk/confidence crosses a threshold | Security, data, public API, low confidence, oversized PR |
| Full autonomy | Audit after the fact | Only read-only analysis, format/lint autofix, local drafts |

Decision rule: **reversibility + external visibility + blast radius**. Higher values move you toward the top of the table.

## Mandatory escalation triggers

If any of these appear, set the verdict to at least `HUMAN_REVIEW`:

- Security, authentication, authorization, payments, PII, secrets
- Billing, tax, invoicing, reconciliation
- Data migration, deletion, irreversible operations
- Breaking changes to public APIs, protocols, or event contracts
- Concurrency, distributed systems, infrastructure, production configuration
- Behavior changes without tests
- Review scope exceeds 500 changed lines or 20 files
- Low reviewer confidence or insufficient evidence
- Conflicting team conventions with no team review agreement answer
- More than 10 comments back and forth without agreement

Escalation is not "dump the problem on a human". Include:

- Facts: what changed, what is affected
- Evidence: commands, logs, reproduction, conventions
- Options: at least two actionable choices with tradeoffs
- Recommendation: which one the agent prefers and why
- The specific question the human must answer

## Synchronous communication

Stop asynchronous back-and-forth when:

- The same issue exceeds 10 comments
- The PR has been stalled for more than 2 business days
- A major rewrite is needed
- The two sides disagree about requirements or code behavior
- Tone is escalating

Bookend rule:

1. Leave a comment before the conversation: state the issue to discuss offline.
2. Write the conclusion back afterward: decisions, owners, whether a new PR is needed.
3. If a major rewrite is confirmed, close the old PR and open a new one instead of patching the problematic PR repeatedly.

## Emergency Playbook

"Emergency" is not "I do not want to review". Valid emergencies are usually only three:

| Scenario | Valid emergency? | Reason |
|---|---|---|
| Boss's deadline | No | Teaches the team that urgency can bypass process |
| Deploy before someone's PTO | No | PTO is planned; account for it in planning |
| Regulatory/compliance deadline | Yes | Fines or legal liability; retrospective still required |
| Security incident | Yes | Data or external users affected; loss outweighs review risk |
| Revenue loss in progress | Yes | Treat like a compliance scenario |

The fewer paths to "yes", the better.

## Four bypass mechanisms

1. Require a single approver
2. Require no approvers (not recommended; if used, add heavy documentation and communication)
3. Allow self-approval (requires a reason field + automatic notification to the team/lead)
4. Allow a manager or stakeholder to approve (requires a reason)

For each, specify: temporary permissions, validity window, and executor.

## Emergency Procedure Record

Emergency Procedure Record. Record at least:

1. Who participated
2. Who actually executed the bypass
3. What was actually done, including deviations from official steps
4. What temporary access/control was granted
5. Which tools/accounts were affected
6. When and where it happened
7. Link to the justification document

Without a justification link, treat it as serious misuse.

## After the fact

- Confirm with security/compliance whether a formal report is required.
- Explain in the next team meeting: what happened, why it was a valid emergency, which playbook was used, and the outcome.
- Review the playbook itself: what worked, what should change.
- Add automatable checks to the gate so the next incident does not depend on a human catching it.
