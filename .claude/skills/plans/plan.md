# Plan Review Policy

> **Level:** MANDATORY — applies whenever the current task relates to an existing plan.
> **Applies to:** All plan files, wherever the user stores them (default: `.claude/plans/`).

---

## When to Trigger

Before starting any task, check: **does this task relate to a plan in `.claude/plans/`?**

Match conditions (any one is enough):
- The user mentions a feature, epic, or initiative by name
- The task involves a file, module, or domain covered by a plan
- The user asks to continue, resume, or build something

If **no match** → skip. Do not review plans for unrelated tasks.

---

## Locating the Plans Folder

Before reviewing, resolve where plans are stored:

1. Check if `.claude/plans/` exists.
2. If it **does not exist** — ask the user **once**:
   > *"Where do you store your plan files? (e.g. `PLANS/`, `docs/plans/`, `.claude/plans/`)"*
3. Remember the answer for the **rest of the session** — do not ask again.
4. If the user never answers or says they have no plans → skip plan review for this session.

---

## Review Process

When a match is found:

1. **List** all files in the resolved plans folder.
2. **Read** the plan(s) relevant to the current task.
3. **Assess** each plan against the current state:
   - Is the status (todo / in-progress / done) still accurate?
   - Are any completed tasks not yet marked done?
   - Are there decisions or scope changes from the conversation that should be reflected?
4. **Update** the plan file if any of the above are true.
   - Use `Edit` (surgical) — never `Write` to overwrite the whole file unless creating from scratch.
   - Only change what is factually outdated — do not rewrite style or restructure.
5. **Inform** the user in one line: *"Updated `plan-name.md`: marked X as done, added Y."*
   - If nothing changed: say nothing — no output.

---

## Update Rules

- Mark tasks `done` only when work is confirmed complete (code merged, feature verified).
- Mark tasks `in-progress` when work has started but is not yet complete.
- Add new tasks only if they emerged from the current conversation and are within scope.
- Do NOT remove tasks — mark them `cancelled` with a reason if dropped.
- Do NOT change the plan's goals or architecture without explicit user instruction.

---

## Plan File Format (expected)

Plans in the resolved plans folder should follow this structure so the review is consistent:

```markdown
# Plan — [Feature / Epic Name]

## Goal
[1-2 sentences: what this plan achieves]

## Status: [todo | in-progress | done]

## Tasks
- [ ] Task A
- [x] Task B (done)
- [ ] Task C

## Decisions
- [decision made]: [reason]

## Out of Scope
- [item excluded from this plan]
```

If a plan does not follow this format, do not reformat it — only update the content that is stale.

---

## Anti-patterns (forbidden)

- Reviewing plans when the task has no relation to them.
- Rewriting or restructuring a plan beyond what is stale.
- Marking tasks done speculatively (only mark done when confirmed).
- Creating new plan files autonomously — only the user initiates new plans.
- Asking the user where plans are stored more than once per session.
- Assuming `.claude/plans/` exists without checking first.
- Outputting a full plan diff when only 1 field changed — one-line summary only.
