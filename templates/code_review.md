# Code Review Checklist Template

> Copy this skeleton for any code review. Be specific and actionable. Replace
> `[BRACKETS]` with specifics.

---

**PR**: [#XXX — Title]
**Author**: [Author]
**Reviewer**: [Reviewer]
**Date**: [YYYY-MM-DD]
**Files Changed**: [N]
**Lines**: +[X] -[Y]

## Summary

[1-2 sentences. What does this PR do? Why? Reference the ticket/issue.]

## Verdict

- [ ] **Approve** — ship it
- [ ] **Approve with comments** — ship after addressing minor notes
- [ ] **Request changes** — address blocking issues before merge
- [ ] **Reject** — fundamental design issues, start over

## Review Categories

### 1. Correctness

- [ ] Does the code do what the PR claims?
- [ ] Are edge cases handled? (empty input, None, max int, unicode, concurrency)
- [ ] Are error paths tested?
- [ ] Are off-by-one errors checked in loops and slicing?
- [ ] Are null/None checks where needed?
- [ ] Does the code handle partial failure gracefully?

**Issues found**:
- [file:line] — [Description of issue]
- [file:line] — [Description of issue]

### 2. Design

- [ ] Does the design fit the existing architecture?
- [ ] Are abstractions at the right level? (not too clever, not too leaky)
- [ ] Is the public API minimal and intuitive?
- [ ] Are responsibilities clearly separated (SRP)?
- [ ] Is the code reusable where appropriate (DRY) without over-abstraction?

**Issues found**:
- [Description]

### 3. Readability

- [ ] Are names clear and consistent with codebase conventions?
- [ ] Are complex sections commented explaining WHY, not WHAT?
- [ ] Is the code structured for top-down readability?
- [ ] Are functions short enough to fit on one screen (<50 lines)?
- [ ] Are magic numbers extracted to named constants?

**Issues found**:
- [file:line] — [Description]

### 4. Testing

- [ ] Are there tests for the new behavior?
- [ ] Do tests cover happy path + edge cases + error cases?
- [ ] Are tests fast (<1s each for unit tests)?
- [ ] Are tests deterministic (no flakiness)?
- [ ] Do tests use real objects where possible (avoid excessive mocking)?
- [ ] Is the test naming clear? (`test_[thing]_[condition]_[expected]`)

**Issues found**:
- [Description]

### 5. Performance

- [ ] No O(n²) where O(n) is possible?
- [ ] No unnecessary DB queries in loops (N+1 problem)?
- [ ] No synchronous I/O in hot paths?
- [ ] Are large data sets paginated / streamed?
- [ ] Are expensive computations cached where appropriate?

**Issues found**:
- [file:line] — [Description]

### 6. Security

- [ ] Input validated and sanitized?
- [ ] No SQL injection (parameterized queries)?
- [ ] No XSS (output encoded)?
- [ ] No secrets in code (API keys, passwords, tokens)?
- [ ] Auth checks on all endpoints?
- [ ] Authz checks (user can only access their own data)?
- [ ] Sensitive data logged appropriately (no PII in logs)?

**Issues found**:
- [file:line] — [Description] — **severity: HIGH/MED/LOW**

### 7. Error Handling

- [ ] Are exceptions caught at the right level (not too broad, not too narrow)?
- [ ] Are error messages actionable (tell user how to fix)?
- [ ] Are custom exceptions used where appropriate?
- [ ] Is there a fallback for external service failures?
- [ ] Are retries with backoff for transient failures?

**Issues found**:
- [Description]

### 8. Dependencies

- [ ] Are new dependencies necessary? (could existing libs do this?)
- [ ] Are dependency versions pinned?
- [ ] Are dependencies licensed compatibly?
- [ ] Are dependencies maintained (no abandoned packages)?

**Issues found**:
- [Description]

### 9. Documentation

- [ ] Are public APIs documented (docstrings / OpenAPI)?
- [ ] Is the README updated if behavior changed?
- [ ] Are breaking changes noted in CHANGELOG?
- [ ] Are architectural decisions recorded (ADRs)?

**Issues found**:
- [Description]

### 10. CI/CD

- [ ] Does CI pass?
- [ ] Are new tests running in CI?
- [ ] Is the deploy strategy appropriate (canary / blue-green)?
- [ ] Are feature flags used for risky changes?
- [ ] Is rollback possible?

**Issues found**:
- [Description]

## Blocking Issues

[List the issues that MUST be fixed before merge. Empty if none.]

1. [Issue] — [file:line] — [suggested fix]
2. [Issue] — [file:line] — [suggested fix]

## Nits (Optional)

[Minor stylistic suggestions. Don't block merge on these.]

- [file:line] — [suggestion]

## Praise

[Call out 1-2 things the author did well. Positive reinforcement improves
code review culture.]

- [Thing done well]

## Follow-up

[Tasks to do after merge. Don't block on these.]

- [ ] [Follow-up task] — [owner] — [due date]
