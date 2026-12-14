#!/bin/bash -x

cd ~/work/emulate-edge-diagnostics-platform/k8s/demo

curl -X 'POST' \
  'http://203.0.113.31:8000/config/ExperimentConfig.json' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d @stress-cpu-static.json

