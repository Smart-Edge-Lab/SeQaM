#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

# The registry login is not part of the repository: put it into k8s/.docker-config.json (ignored by git),
# or point DOCKER_CONFIG_JSON at it, e.g. DOCKER_CONFIG_JSON=~/.docker/config.json.
DOCKER_CONFIG_JSON=${DOCKER_CONFIG_JSON:-.docker-config.json}
[ -f "$DOCKER_CONFIG_JSON" ] || { echo "no registry login in $DOCKER_CONFIG_JSON" >&2; exit 1; }

kubectl create namespace seqam

kubectl create secret generic regcred \
    --namespace seqam \
    --from-file=.dockerconfigjson="$DOCKER_CONFIG_JSON" \
    --type=kubernetes.io/dockerconfigjson
