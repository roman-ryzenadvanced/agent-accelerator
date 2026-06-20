# Design Document Template

> Copy this skeleton for technical design docs (system design, architecture,
> schema design, API design). Replace `[BRACKETS]` with specifics.

---

**Document**: [System/Component Name] Design Doc
**Author**: [Author]
**Date**: [YYYY-MM-DD]
**Status**: Draft / Review / Approved
**Reviewers**: [Names]

## 1. Context

[2-3 paragraphs. What problem is this design solving? What's the current
architecture's limitation? Why are we designing this now? Link to the
originating PRD, ticket, or incident.]

## 2. Goals & Non-Goals

### 2.1 Goals
- [Goal 1 — measurable if possible]
- [Goal 2]
- [Goal 3]

### 2.2 Non-Goals
- [Explicitly out of scope item 1] — deferred to [future design / never]
- [Explicitly out of scope item 2] — handled by [existing system]

## 3. Architecture Overview

[2-3 paragraphs describing the high-level architecture. Reference the diagram
below.]

```mermaid
[ASCII or Mermaid diagram showing major components and data flow]
```

### 3.1 Components

| Component | Responsibility | Tech | Owner |
| --- | --- | --- | --- |
| [Component 1] | [What it does] | [Language/framework] | [Team] |
| [Component 2] | [What it does] | [Language/framework] | [Team] |

### 3.2 Data Flow

[Walk through a typical request end-to-end. "User clicks X → API gateway →
auth service → ... → response." Include async flows if relevant.]

## 4. Detailed Design

### 4.1 [Component 1] Deep Dive

[2-4 paragraphs. Internal structure, key algorithms, data structures, threading
model, error handling. Be specific enough that another engineer could implement
it without further questions.]

### 4.2 [Component 2] Deep Dive

[Same depth as above.]

### 4.3 Data Model

```sql
-- Schema definition with comments explaining non-obvious choices
CREATE TABLE [table_name] (
    id UUID PRIMARY KEY,
    field1 VARCHAR(255) NOT NULL,
    field2 TIMESTAMP,
    -- ... etc
);
```

### 4.4 API Contracts

```yaml
# Example API endpoint
POST /api/v1/[resource]
  Request:
    {
      "field1": "string",
      "field2": "integer"
    }
  Response (201):
    {
      "id": "uuid",
      "field1": "string",
      "field2": "integer",
      "created_at": "iso8601"
    }
  Errors:
    400 — invalid input
    401 — unauthenticated
    409 — duplicate
```

## 5. Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
| --- | --- | --- | --- |
| [Alt 1] | [Pros] | [Cons] | [Reason] |
| [Alt 2] | [Pros] | [Cons] | [Reason] |

## 6. Performance

| Operation | Target Latency | Target Throughput |
| --- | --- | --- |
| [Op 1] | [e.g., p95 < 100ms] | [e.g., 1K RPS] |
| [Op 2] | [e.g., p95 < 500ms] | [e.g., 100 RPS] |

[2 paragraphs explaining the performance analysis: what bottlenecks are
expected, how they'll be measured, and what fallbacks exist if targets aren't
met.]

## 7. Reliability & Operations

### 7.1 Failure Modes

| Failure | Detection | Impact | Recovery |
| --- | --- | --- | --- |
| [Failure 1] | [How detected] | [User impact] | [Recovery procedure] |

### 7.2 Monitoring

- **Metrics**: [list of metrics to track, with alert thresholds]
- **Logs**: [what to log, retention]
- **Dashboards**: [links to dashboards]

### 7.3 Deployment

[Rollout strategy: feature flags, canary, blue-green, etc. Rollback procedure.]

## 8. Security & Privacy

- **Authentication**: [mechanism]
- **Authorization**: [mechanism]
- **Data encryption**: [at rest, in transit]
- **PII handling**: [what PII is stored, how it's protected]
- **Compliance**: [GDPR / SOC 2 / HIPAA / etc.]

## 9. Open Questions

- [Question 1] — owner: [name], due: [date]
- [Question 2] — owner: [name], due: [date]

## 10. Milestones

| Milestone | Target Date | Owner | Done Criteria |
| --- | --- | --- | --- |
| [Milestone 1] | [Date] | [Name] | [Criteria] |
| [Milestone 2] | [Date] | [Name] | [Criteria] |

## 11. References

- [Link to PRD]
- [Link to related design docs]
- [External references / papers]
