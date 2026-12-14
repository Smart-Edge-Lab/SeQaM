---
name: deploy
description: Deploy all services to the target environment.
argument-hint: <env-file> <ssh-host>   e.g. env.AWS-SeQaM AWS-SeQaM
allowed-tools: shell
---

Arguments (positional, both required):

- `$0`: env file name in `~/.seqam_fh_dortmund_project_emulate/` (or an absolute
  path), e.g. `env.AWS-SeQaM`. It sets `PRIVATE_DOCKER_REGISTRY`, the hosts and
  the endpoints.
- `$1`: ssh host alias of the cluster's control-plane node, e.g. `AWS-SeQaM`.

If either is missing, or `$0` doesn't exist as a file, stop and ask. Don't guess.

## 1. Pre-flight

Execute from the repository root:

```bash
git fetch --all --prune --tags
git checkout <release tag>   # the VERSION tag being deployed, so `git describe --tags` is exact
```

The images are pushed to `PRIVATE_DOCKER_REGISTRY` from the env file. Make sure
`docker login <that registry>` has been done. If a push fails with
"insufficient_scope", the login is missing; ask the user.

The cluster must be able to pull from that registry: the `seqam` namespace needs
an image pull secret for it, attached to the deployments.

## 2. Build, push and generate the manifests

```bash
./bare-composes/generate-docker-composes.sh --env-file $0 --no-compose-up
```

`--no-compose-up` is required. Without it, the script finishes with a local
`docker compose up` that blocks and starts the central stack on this machine.

## 3. Apply

```bash
scp bare-composes/seqam-central/k8s-deployment.yaml $1:
ssh $1 kubectl apply -n seqam -f k8s-deployment.yaml
```

If that fails with a kubeconfig permission error, use:

```bash
ssh $1 sudo kubectl apply -n seqam -f k8s-deployment.yaml
```

No password entry is required for ssh or sudo.

## 4. Verify

```bash
ssh $1 sudo kubectl -n seqam rollout status deploy --timeout=300s
ssh $1 sudo kubectl -n seqam get pods
```

All pods must be `Running`/`Ready`, and `edpapi` must run the image tagged with
the release tag. Finally, return to the original branch (`git checkout -`).
