#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

./build.sh || exit $?

. config.sh

./push-docker-images.sh || exit $?
