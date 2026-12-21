# Team Review Agreement (Code Review)

> Filled in and changed by the whole team. Keep it in its own repository and under version control.
> Changes to the team review agreement itself also go through review and require team approval.

## 1. Goals

Our highest-priority review goal:

- [ ] Find bugs
- [ ] Codebase stability and maintainability
- [ ] Knowledge transfer and sharing
- [ ] Mentoring
- [ ] Recordkeeping

What we want the review process to do:

## 2. Tools and Workflow

We use: <tool/platform>

Workflow:

1. Starting point:
2. Request review:
3. Review mechanism:
4. Feedback loop:
5. Signoff conditions:
6. End point:

## 3. Author Responsibilities

- Be your own first reviewer
- Keep PRs small, atomic, and context-rich
- Target: ≤500 changed lines, <20 files
- Complete the PR template
- Address blocking feedback within 24 hours
- Focus on the code, not the person

## 4. Reviewer Responsibilities

- Review the code, not the developer
- Use comments for small issues; discuss large issues directly
- Make comments objective, specific, and outcome-focused
- Aim to complete reviews within 24 hours
- Do not rubber-stamp
- You are responsible for what passes your review

## 5. Review Focus

- [ ] Complexity
- [ ] Consistency
- [ ] Conventions
- [ ] Cross-platform compatibility
- [ ] Documentation
- [ ] Error handling
- [ ] Naming
- [ ] Resource management
- [ ] Scalability
- [ ] Security
- [ ] Tests

## 6. Blocking and Non-blocking

Blocking:

- Fails acceptance criteria
- Security vulnerability
- Major convention violation
- Code smell / anti-pattern
- Regression
- Performance/resource issue
- Existing tests fail

Non-blocking:

- Personal style, spacing, indentation
- Documentation typos
- Missing optional feature
- Unrelated small refactor
- Suggestions unrelated to this PR

## 7. Approval Policy

- Eligible approvers:
- Minimum approvals: 2
- Authors may self-approve: No
- Informational reviewer rights:
- Changes affecting the whole team:

## 8. Response Times

- Target:
- Maximum:
- Reminder method:

## 9. PR Size

- Line limit: 500
- File limit: 20
- Target review time: 30 minutes

## 10. Nitpicks

- [ ] Label as nitpick
- [ ] Never block
- [ ] Omit by default

## 11. Violations

- Light:
- Serious:
- Enforced by:

## 12. Emergency Path

See the Emergency Playbook. Self-approval is disallowed by default; exceptions require a recorded reason and team notification.
