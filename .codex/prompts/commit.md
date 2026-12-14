Run the **commit** procedure for the SeQaM project, defined in
`.agents/skills/commit/SKILL.md`:

1. Run tests (and any local smoke check); ensure no failures.
2. Bump `VERSION` per semver and update any tags that must match it.
3. Commit with the conventional message format `<feat or fix>: ...` including
   `issue: <TICKET-ID>`.
4. `git push origin HEAD`.
