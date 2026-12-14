#!/bin/bash -x

cd ~/work/emulate-edge-diagnostics-platform/k8s/demo

cat placement-payload.json 

curl -X 'POST' \
  'http://203.0.113.31:8000/api/v1/placement' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d @placement-payload.json | json_pp

cd ..

echo

# Start dnn app on WFW cluster
. ipceicis-sap-wfw-kubeconfig.sh

kubectl scale deploy -n seqam --replicas 2 rome-server-deployment

