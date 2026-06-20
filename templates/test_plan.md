# Test Plan Template

> Copy this skeleton for any test plan. Replace `[BRACKETS]` with specifics.

---

**Document**: [Feature/Release Name] Test Plan
**Author**: [Author]
**Date**: [YYYY-MM-DD]
**Status**: Draft / In Progress / Complete
**Target Release**: [Version / Date]

## 1. Scope

### 1.1 In Scope
- [Feature 1]
- [Feature 2]
- [Feature 3]

### 1.2 Out of Scope
- [Explicitly excluded item 1] — tested separately in [other plan]
- [Explicitly excluded item 2]

## 2. Test Strategy

[2-3 paragraphs. Describe the testing approach: pyramid weighting (unit /
integration / e2e), test environments, automation level, and any risk-based
prioritization.]

### 2.1 Test Pyramid

| Layer | Count Target | Coverage Target | Tooling |
| --- | --- | --- | --- |
| Unit | [e.g., 200+] | [e.g., 90%] | pytest |
| Integration | [e.g., 50+] | [e.g., 70%] | pytest + test DB |
| E2E | [e.g., 20+] | [e.g., critical paths] | Playwright |
| Performance | [e.g., 5+] | [benchmarks] | Locust |

## 3. Test Cases

### 3.1 [Feature 1]

| ID | Title | Steps | Expected | Priority |
| --- | --- | --- | --- | --- |
| TC-001 | [Happy path] | 1. Do X<br>2. Do Y | [Outcome] | P0 |
| TC-002 | [Edge case] | 1. Do X with empty input | [Error message] | P1 |
| TC-003 | [Error case] | 1. Do X with invalid auth | 401 response | P0 |

### 3.2 [Feature 2]

| ID | Title | Steps | Expected | Priority |
| --- | --- | --- | --- | --- |
| TC-010 | [Test] | ... | ... | ... |

## 4. Test Environments

| Environment | Purpose | Data | Reset Strategy |
| --- | --- | --- | --- |
| Local | Dev iteration | Synthetic | Per-test teardown |
| CI | Automated runs | Fixtures | Fresh DB per run |
| Staging | Pre-prod validation | Anonymized prod snapshot | Nightly refresh |
| Prod | Smoke tests | Real users | N/A |

## 5. Test Data

[2 paragraphs. How is test data sourced? Synthetic vs anonymized production?
How is it reset between runs? What fixtures exist?]

### 5.1 Fixtures

- `fixtures/users.json` — 100 synthetic users with varied attributes
- `fixtures/orders.json` — 1000 orders spanning 6 months
- `fixtures/edge_cases.json` — 50 known-tricky cases

## 6. Entry & Exit Criteria

### 6.1 Entry (start testing when)
- [x] Feature code merged to main
- [x] Unit tests pass in CI
- [x] Test environment provisioned
- [x] Test data loaded

### 6.2 Exit (release when)
- [ ] 100% of P0 test cases pass
- [ ] 95% of P1 test cases pass
- [ ] No open Sev-1 or Sev-2 bugs
- [ ] Performance benchmarks within 10% of baseline
- [ ] Smoke tests pass on staging

## 7. Bug Triage

| Severity | Definition | SLA |
| --- | --- | --- |
| Sev-1 | Blocker, no workaround | Fix before release |
| Sev-2 | Major, has workaround | Fix within 1 week |
| Sev-3 | Minor, cosmetic | Fix in next release |
| Sev-4 | Nice-to-have | Backlog |

## 8. Performance Testing

### 8.1 Load Tests
- **Target**: [e.g., 1000 RPS sustained for 30 min]
- **Acceptance**: p95 latency < [target], error rate < [target]

### 8.2 Stress Tests
- **Target**: [e.g., ramp to 5000 RPS until failure]
- **Acceptance**: graceful degradation, no data corruption

### 8.3 Endurance Tests
- **Target**: [e.g., 500 RPS for 24 hours]
- **Acceptance**: no memory leaks, no perf degradation > 10%

## 9. Security Testing

- [ ] OWASP Top 10 scan
- [ ] Dependency vulnerability scan (`pip-audit` / `npm audit`)
- [ ] Auth & authz penetration test
- [ ] Input fuzzing on all endpoints
- [ ] Rate limiting verification

## 10. Compatibility Testing

| Dimension | Targets |
| --- | --- |
| Browsers | Chrome, Firefox, Safari, Edge (latest 2 versions) |
| OS | macOS 13+, Windows 11, Ubuntu 22.04+ |
| Mobile | iOS 16+, Android 13+ |
| Python | 3.10, 3.11, 3.12 |

## 11. Risks

| Risk | Probability | Impact | Mitigation |
| --- | --- | --- | --- |
| [Risk] | H/M/L | H/M/L | [Mitigation] |

## 12. Schedule

| Phase | Dates | Owner |
| --- | --- | --- |
| Test design | [Date range] | [Name] |
| Test implementation | [Date range] | [Name] |
| Execution | [Date range] | [Name] |
| Regression | [Date range] | [Name] |
| Sign-off | [Date] | [Name] |

## 13. Deliverables

- [ ] Test plan (this document)
- [ ] Test cases in test management tool
- [ ] Automated test suite committed to repo
- [ ] Test execution report
- [ ] Bug reports in tracker
- [ ] Final sign-off document
