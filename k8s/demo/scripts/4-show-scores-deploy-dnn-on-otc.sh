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


# Start dnn app on OTC cluster
. ipceicis-sap-otc-kubeconfig.sh

kubectl scale deploy -n seqam --replicas 2 rome-server-deployment

kill-by-port.sh 5001

sleep 5

kubectl get pod -n seqam

nohup kubectl port-forward --address 0.0.0.0 -n seqam svc/rome-server-service 5001:5001 &

sleep 5

echo Muenster > /home/yuri/work/emulate-edge-diagnostics-platform/k8s/demo/current-server

sleep 5

# Remove dnn app from WFW cluster
. ipceicis-sap-wfw-kubeconfig.sh

kubectl scale deploy -n seqam --replicas 0 rome-server-deployment

