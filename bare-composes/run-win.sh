#!/usr/bin/env bash

. .venv/Scripts/activate

export BARE_COMPOSES_DIR=/app/bare-composes
export SEQAM_CONFIG_PATH=/app/bare-composes/seqam-central/config
export SEQAM_DISTRIBUTED_EVENT_MANAGER_IMAGE_NAME=${SEQAM_DISTRIBUTED_EVENT_MANAGER_IMAGE_NAME}
export SEQAM_NETWORK_EVENT_MANAGER_IMAGE_NAME=${SEQAM_NETWORK_EVENT_MANAGER_IMAGE_NAME}
export OTLP_URL=${OTLP_URL}
export API_HOST=${API_HOST}
export API_PORT=${API_PORT}


python api/src/edpapi_fh_dortmund_project_emulate/app.py



