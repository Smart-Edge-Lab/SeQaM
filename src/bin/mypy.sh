#!/bin/bash -x

cd "$(dirname "$0")"

. venv.sh

pwd

cd ../.. || exit $?

python3 -m mypy --exclude locust-scripts --exclude ContainerLab --exclude main/Test . || exit $?
