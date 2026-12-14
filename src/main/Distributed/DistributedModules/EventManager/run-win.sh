#!/bin/bash

cd "$(dirname "$0")" || exit $?

. ../../.venv/Scripts/activate

export DISTRIBUTED_EVENT_MANAGER_PORT=9000
export SEQAM_DEVICE_TYPE=server
export SEQAM_DEVICE_NAME=worker_test #local-laptop-wn
##################################################################
export OTLP_URL=10.20.174.148
export API_HOST=10.20.174.148
export API_PORT=8000

python DistEventManagerModule.py
