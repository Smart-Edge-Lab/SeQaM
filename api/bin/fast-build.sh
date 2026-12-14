#!/bin/bash

# Builds and pushes the multi-platform images to $PRIVATE_DOCKER_REGISTRY.
# With --local, builds them for this machine's platform only and keeps them in the local Docker
# (no registry and no login needed); install.sh uses this.

cd "$(dirname "$0")" || exit $?

if [ "$1" = "--local" ]; then
  MULTI_PLATFORM_ARGS=(--load)
  SINGLE_PLATFORM_ARGS=(--load)
else
  MULTI_PLATFORM_ARGS=(--platform linux/amd64,linux/arm64 --push)
  SINGLE_PLATFORM_ARGS=(--push)
fi

. config.sh

cd ../.. || exit $?

docker buildx build "${MULTI_PLATFORM_ARGS[@]}" \
  --build-arg VERSION="$VERSION" -t "$EDPAPI_IMAGE_NAME" -f api/Dockerfile . || exit $?

docker buildx build "${MULTI_PLATFORM_ARGS[@]}" \
  --build-arg VERSION="$VERSION" -t "${SEQAM_DISTRIBUTED_EVENT_MANAGER_IMAGE_NAME}" \
  -f src/main/Distributed/DistributedModules/EventManager/Dockerfile . || exit $?

docker buildx build "${MULTI_PLATFORM_ARGS[@]}" \
  --build-arg VERSION="$VERSION" -t "${SEQAM_NETWORK_EVENT_MANAGER_IMAGE_NAME}" \
  -f src/main/Network/NetworkModules/EventManager/Dockerfile . || exit $?

docker buildx build "${SINGLE_PLATFORM_ARGS[@]}" --build-arg VERSION="$VERSION" -t "${SEQAM_NET_SPY_IMAGE_NAME}" \
 -f src/main/Network/seqam-net-spy/Dockerfile . || exit $?

docker buildx build "${SINGLE_PLATFORM_ARGS[@]}" --build-arg VERSION="$VERSION" -t "${SEQAM_DOCKER_COMPOSE_GENERATOR}" \
 -f bare-composes/Dockerfile . || exit $?

docker buildx build "${MULTI_PLATFORM_ARGS[@]}" \
  --build-arg VERSION="$VERSION" -t "${PRIVATE_DOCKER_REGISTRY}/small_benchmarking_client_fh_dortmund_project_emulate:${VERSION}" \
 -f small_benchmarking_client_fh_dortmund_project_emulate/Dockerfile . || exit $?

docker buildx build "${MULTI_PLATFORM_ARGS[@]}" \
  --build-arg VERSION="$VERSION" -t "${PRIVATE_DOCKER_REGISTRY}/small_benchmarking_pod_fh_dortmund_project_emulate:${VERSION}" \
 -f small_benchmarking_pod_fh_dortmund_project_emulate/Dockerfile . || exit $?

docker buildx build "${MULTI_PLATFORM_ARGS[@]}" \
  --build-arg VERSION="$VERSION" -t "${PRIVATE_DOCKER_REGISTRY}/local_resource_fetcher_fh_dortmund_project_emulate:${VERSION}" \
 -f local_resource_fetcher_fh_dortmund_project_emulate/Dockerfile . || exit $?
