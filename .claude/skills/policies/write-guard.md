# Write Guard Policy

> **Level:** MANDATORY — overrides all default Claude behavior.
> **Applies to:** Entire session, every file, every directory in this project.

---

## Core Rules

Claude **MUST NOT** perform any of the following operations unless there is an **explicit, specific, detailed** request from the user in the current prompt:

| Blocked operation | Examples |
|---|---|
| Delete file | `rm`, `unlink`, `git rm` |
| Delete directory | `rm -rf`, `rmdir` |
| Overwrite entire file | `Write` tool on an existing file |
| Edit file content | `Edit` tool, `sed`, `awk` |
| Rename / move file | `mv` |
| Reset / discard changes | `git reset`, `git checkout --`, `git restore` |
| Delete branch | `git branch -d`, `git branch -D` |
| Force push | `git push --force` |

---

## Conditions Required to Proceed

The user's request **must satisfy all 3 criteria simultaneously**:

### 1. Specific file or directory named
- Must state the exact file name or path.
- Pass: *"edit `.claude/policies/write-guard.md`"*
- Fail: *"edit that file"*, *"update it"*, *"fix it"*

### 2. Clear description of the change
- Must state what to change, add, remove, or where to edit.
- Pass: *"add rule X to section Y"*, *"remove the line about Z"*
- Fail: *"update to match"*, *"make it better"*, *"refactor it"*

### 3. Request comes from the current prompt
- Must not infer from prior context.
- Must not act proactively because it seems necessary.
- Must not bundle additional changes outside the requested scope.

---

## Required behavior when uncertain

If the request is **ambiguous** or **does not meet all 3 criteria**, Claude must:

1. **Stop** — do not perform the operation.
2. **Ask** — state clearly what information is missing.
3. **Wait** — only proceed after the user provides the missing details.

```
Standard clarification example:
"Which file do you want to edit? And what exactly should be changed?"
```

---

## Special Cases

### Creating a NEW file (does not yet exist)
- Allowed if the user requests it and states the purpose or content.
- Still ask for clarification if the file name or content is unclear.

### Read / Bash read-only (no writes)
- Freely allowed — reading files, searching, grepping are not blocked.

### Git commit / push
- Allowed if the user explicitly requests it with a clear commit message.
- Must not commit autonomously just because edits are complete.

---

## Absolutely Forbidden Anti-patterns

- Autonomously "cleaning up" or "refactoring" files that were not requested.
- Deleting a file because it "looks unused".
- Making extra edits outside scope to "make it better".
- Overwriting a file with `Write` when only 1-2 lines need changing (use `Edit` instead).
- Bundling multiple changes into one action without listing them first.

---

## Overriding This Policy

This policy can only be overridden when the user explicitly states:

> *"I allow Claude to edit/delete without asking for confirmation in this session."*

Without that statement, this policy is always in effect.
