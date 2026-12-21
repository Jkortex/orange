# Comment Patterns

An effective comment is objective, specific, and outcome-focused.

Workflow checklists for volume, ordering, and common smells live in [review-comments/SKILL.md](/skills/review-comments).

## Signals

Pick one system per team. Do not mix them. Default to comment signals:

| Signal | Meaning | Blocking by default |
|---|---|---|
| `needs change:` | Small change, fixable in one commit | Yes |
| `needs rework:` | Large change or refactor; usually move offline | Yes |
| `align:` | Works technically, but violates team convention | Yes |
| `levelup:` | Nice improvement, not required now | No |
| `nitpick:` | Pure preference, no code impact | Never |

Rules:

- `needs change` must state what done looks like.
- `needs rework` starts with a comment, then moves offline; write the conclusion back.
- `align` must link the convention or show a neighboring example.
- `levelup` does not block; the author may ignore it with no reason.
- `nitpick` is omitted by default; even when written, it never blocks.

Alternatives: MoSCoW (`M/S/C/W` = Must / Should / Could / Won't) or Conventional Comments (`suggestion:`, `issue:`, `question:`, etc.). Choose one and define it in the team review agreement. If the boundaries are fuzzy, do not use it.

## Request + Rationale + Result

Format: **Request + Rationale + Result**.

- Request: what to do, starting with a verb: rename / remove / move / replace / consolidate / expand / fix.
- Rationale: why, citing ticket, convention, test, reproduction, or precedent.
- Result: what done looks like, so the author can tell when to stop.

In `report.md`, keep the Signal in the finding heading and map Rationale to `Why`, Request + Result to `Expected`; keep `Observation`, `Confidence`, and `Evidence`. Do not add separate Request/Rationale/Result fields.

Example 1, move a method:

```text
Can we move the AuthenticateUser() method into our AuthenticationUtilities library?
```

Rationale: similar methods already live there (`ReauthenticateUser()`, `AuthenticateThirdPartyUser()`), it is called frequently, and the team review agreement requires authentication behavior in that library.

Result: callers use the library instead of declaring their own.

Example 2, replace iteration:

```text
Can we replace the map on line 32 with a for loop?
```

Rationale: `map` is used only for iteration; the returned array is unused.

Result: `map` is replaced with a `for` loop.

Example 3, rename:

```text
Can the variable "item" be renamed to something less ambiguous?
```

Rationale: the name loses the "discount-eligible item" semantics.

Result: rename to `discountEligibleItem` or `discountEligibleProduct`.

## Complete example

```text
needs change: Can we update this endpoint to use version 3 (v3)? The call
to our getCoordinates() method currently references version 2 (v2), a soon-
to-be-deprecated (link) version, which will cause functionality to break.
Also, our other endpoints are already using v3; updating this will keep our
code consistent.
```

Why it works: one sentence states the action; a deprecation link and consistency argument provide rationale; the author knows the change ends at v3.

## Objectivity

Subjective:

```text
The changes shown could be better.
```

Problem: better how? What is unacceptable? The author can only ask follow-ups, which slows the review.

Objective:

```text
needs change: Can we move the SanitizeCustomerInput() method into our utils
library? It is reused more than three times, and our coding convention puts
reusable methods there.
```

Evidence: reuse count + team convention.

If the only reason is "I would write it differently" and you cannot explain the benefit, do not raise it.

## Tone

Research finding: toxic comments contain the second-person `you` more often, and are more likely to begin with `you`; nontoxic comments contain more technical terms such as `test`, `files`, and `pull request`.

Two principles:

1. Replace `you` with `we`.
2. Ask, do not command.

Rewrite chain:

```text
You should move the Vehicle class to a separate file.
We should move the Vehicle class to a separate file.
Can we move the Vehicle class to a separate file?
```

Add signal and rationale:

```text
needs change: Can we move the Vehicle class to a separate file? This
follows our team guidelines (link) and will improve the readability of
this section.
```

Self-check:

- Do I talk about the person more than the code?
- Is it commanding, mocking, or passive-aggressive?
- Does this comment add value?
- Is the metaphor clear across cultures?
- Are we deadlocked? If so, bring in a third person.

If emotions rise, step away for five minutes before writing.

## Question vs conclusion

When unsure, ask:

```text
question: Is this null check reachable? I could not find a call path that
passes null here. If it is defensive, can we add a test that documents it?
```

If the answer confirms a defect, upgrade it to `needs change`.

## Praise

Say something when the code is genuinely good. Do not praise everything.

Worth praising:

- Clever but readable performance work
- Deep understanding of the language or framework
- Something you learned

Examples:

```text
What an elegant solution. I would have never thought to approach it in that way. Bravo!
Huh, I didn't know JavaScript could do that. Today I Learned :)
I wasn't aware of this library. That's super useful!
Daaaang. Your optimizations brought our load times down to 3ms!
```

When reviewing interns or junior engineers, give more praise; positive feedback reinforces what good code looks like.
