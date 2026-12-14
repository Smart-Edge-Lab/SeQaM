#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

. config.sh

docker push "${SEQAM_DOCKER_COMPOSE_GENERATOR}" || exit $?
docker push "${EDPAPI_IMAGE_NAME}" || exit $?
docker push "${SEQAM_DISTRIBUTED_EVENT_MANAGER_IMAGE_NAME}" || exit $?
docker push "${SEQAM_NETWORK_EVENT_MANAGER_IMAGE_NAME}" || exit $?
docker push "${PRIVATE_DOCKER_REGISTRY}/small_benchmarking_client_fh_dortmund_project_emulate:${VERSION}" || exit $?
docker push "${PRIVATE_DOCKER_REGISTRY}/small_benchmarking_pod_fh_dortmund_project_emulate:${VERSION}" || exit $?
