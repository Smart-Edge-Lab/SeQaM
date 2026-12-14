---
name: commit
description: Commit and push current changes. Run tests, bump version, commit with a conventional message, and push.
allowed-tools: shell
---
Run @api/bin/build.sh and ensure its exit status ($?) is 0

Commit all uncommited changes with commit message in the following format:

```text
feat(fix): short description

issue: ABC-000
```

where `feat(fix)` shall be replaced with either `feat` or `fix` depending on the nature of the changes, 
but not both `feat(fix)` simultaneously.

Observe current version tag using

```bash
git describe --tags
```

Create new git tag `$TAG` in the form of `v1.minor.patch-yyyymmdd-uat`,
where `yyyymmdd` is today's date. An example tag is `v1.21.0-20260611-uat`.
Tag the current commit and push it

```bash
git push --tags origin HEAD
```

Ensure the script `release-on-public-repo.sh` is in your execution path using `which`. 

Run

```text
release-on-public-repo.sh $TAG
```
