# SeQaM

SeQaM is Service Quality Management platform. It is used by Edge Computing researchers and DevOps.
It allows investigating how different resource conditions and stress conditions affect end-to-end latency.
It gives recommendations on how to minimize the end-to-end latency.


## Architecture

The project is a monorepo.


## Conventions

- **Autonomy.** Work in
  autopilot; you may do everything **except** deleting files or force-pushing.
- **No CLI questions in autonomous runs.** Ask clarifying questions as comments
  on the relevant issue/MR (e.g. `glab issue note` / `glab mr note`), and
  expect answers there.
- **Trust no stale git ref.** Before reasoning about or deploying from any remote
  branch (e.g. `origin/main`), run `git fetch --all --prune` first.
- **Tests first.** Write a failing test, then make it pass.
- **Version discipline.** Bump the `VERSION` git tag in every PR following semver:
  new user-facing feature → minor, bug fix / internal-only change → patch,
  backward-incompatible change → major. Update any hardcoded image/artifact tags
  that must match `VERSION` in the same change.
- **Branching.** Branch off `origin/main` as `feat/<TICKET-ID>` or
  `fix/<TICKET-ID>`.
- **Humans own the merge.** Never merge PRs or close issues yourself.
- **Implement only after the plan is approved.** Land a "plan" PR first, then
  implement.
