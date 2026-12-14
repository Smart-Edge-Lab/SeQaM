#!/bin/bash -x

cd ~/work/emulate-edge-diagnostics-platform/k8s


# WFW cluster
. ipceicis-sap-wfw-kubeconfig.sh

./remove-x-pods.sh Completed

kubectl scale deploy -n seqam --replicas 0 rome-server-deployment


# OTC cluster
. ipceicis-sap-otc-kubeconfig.sh

./remove-x-pods.sh stress-pod-cpu-load-

kubectl scale deploy -n seqam --replicas 0 rome-server-deployment


# Start watchers

curl -X 'POST' \
  'http://203.0.113.31:8000/config/ExperimentConfig.json' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d @demo/stop-watching.json


