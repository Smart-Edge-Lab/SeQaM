#!/bin/bash -x


cd ~/work/rome-demo

echo Paderborn > /home/yuri/work/emulate-edge-diagnostics-platform/k8s/demo/current-server

nohup ./client_app/run-client.sh &


