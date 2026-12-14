#!/bin/bash

envsubst < templates/"${_SEQAM_TEMPLATE}" >> "${_SEQAM_DEVICE_DIR}"/docker-compose.yaml
