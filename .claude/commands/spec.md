---
name: spec
description: Spec before code — structured PRD creation for new features
---

# /spec — Specification-Driven Development

> "Plan the work, then work the plan."

## Prerequisites

- **Business case approved** by Head of Product (`/business-case` → GO decision)
- Strategic alignment and ROI validated

## Purpose

Create a comprehensive specification document **before** writing any code. This ensures alignment on requirements, constraints, and acceptance criteria.

## Workflow

```
/business-case (HoP) → /spec (PM) → /stories (PO) → /plan → /build
      ↓
  GO Decision
```

### Phase 1: Discovery (Ask Questions)

Before generating a spec, gather requirements by asking:

**Scope**
- What is the objective of this feature?
- Who are the target users?
- What problem does this solve?

**Features**
- What are the core features (MVP)?
- What are the acceptance criteria for each?
- What is explicitly out of scope?

**Technical**
- Any tech stack preferences or constraints?
- Integration points with existing systems?
- Performance requirements?

### Phase 2: Generate Specification

After discovery, produce `SPEC.md` with these sections:

```markdown
# Feature: [Name]

## Business Case Reference
- Link: [path to approved business case]
- Strategic Hypothesis: [copy from business case]

## Feature Hypothesis
**We believe that** [this specific feature]
**For** [target user segment]
**Will result in** [feature-level outcome that supports business case]
**We will know this is true when** [feature-specific metric with target]

| Metric | Baseline | Target | Measurement |
|--------|----------|--------|-------------|
| [metric] | [current] | [target] | [method] |

## Objective
[1-2 sentences describing the goal]

## Target Users
[Who will use this and why]

## Visual Diagrams (Required)
Include ALL five diagrams using Mermaid code blocks:

1. **Before/After Flow** — Current pain vs proposed solution
2. **System Architecture** — All technical components and their connections
3. **User Journey** — Primary flow with decision points and error states
4. **Project Timeline** — Gantt chart with phases and milestones
5. **Metrics Visualization** — Baseline vs target table across time

## Detailed Feature Specifications

For EACH feature, write a subsection with ALL of the following that apply:

### Feature N: [Name]

**Flow / Logic:**
Step-by-step description of what happens, in order. Include decision branches.

**State Machine (if the feature has states):**
```
STATE_A → STATE_B (on trigger X)
STATE_B → STATE_C (on trigger Y)
STATE_B → STATE_ERROR (on failure Z)
```

**Validation Rules:**
- Field-by-field: type, required, min/max, format, uniqueness
- Backend enforced (not just frontend)

**Error Codes:**
| Code | HTTP | Trigger |
|------|------|---------|
| ERROR_CODE | 4xx | When this happens |

**Business Rules / Edge Cases:**
- What happens at the boundary (0 items, max items, concurrent requests)
- Immutability constraints
- Rate limits with exact numbers
- Caching rules (key pattern, TTL)

**UI Behavior:**
- Default state
- Loading, empty, error states
- What is shown vs hidden and under what condition
- Keyboard shortcuts (if any)

**Exact Limits & Constants:**
- Character limits, file size limits, count limits
- Timeout values, retry counts
- All hardcoded thresholds

## Data Models (Complete)

Write full CREATE TABLE SQL for every table, including:
- Column types, NOT NULL, DEFAULT values
- CHECK constraints for enums
- UNIQUE constraints
- REFERENCES with ON DELETE behavior
- All indexes (idx_ naming convention)
- Comments on non-obvious design decisions (inline)

## API Contracts (Detailed)

For each endpoint:
```
METHOD /path
Body: { field: type, field2?: type }  -- ? = optional
200: { data: { ... } }
4xx: { error: "ERROR_CODE", field?: value }
```

Include ALL error responses, not just happy path.

## Out of Scope
- [What we are NOT building — be specific]

## Technical Approach
- Stack decisions with rationale
- External service configuration (API keys, models, limits)
- Caching strategy (Redis key patterns, TTLs)

## Code Style
- Follow rules in `.claude/rules/`
- [Feature-specific conventions]

## Testing Strategy (High-Level)
| Layer | What to test |
|-------|-------------|
| Unit | [specific functions/services] |
| Integration | [specific flows with real DB] |
| E2E | [specific user paths in Playwright] |

> Detailed test cases defined during `/stories`.

## Boundaries
### Always Do
- [Non-negotiables with reason]

### Ask First
- [Decisions requiring approval]

### Never Do
- [Hard constraints with reason]
```

**Quality bar:** A developer should be able to read any single Feature section and implement it without asking clarifying questions. If a behavior is ambiguous, the spec is not done.

### Phase 3: Review & Confirm

- Present the spec to the user
- Confirm before proceeding to `/plan`
- Save as `PLANS/[FEATURE_NAME]_SPEC.md`

## Output

- `SPEC.md` — The specification document
- Clear alignment on what to build

## Next Step

After spec is approved:
1. **Product Owner** runs `/stories` to break the spec into small, independent user stories
2. Then run `/plan` to decompose stories into technical tasks
