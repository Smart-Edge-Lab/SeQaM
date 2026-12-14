#!/bin/bash -x

cd ~/kafka-python-demo || exit $?
docker compose up -d || exit $?

sleep 15

cd ~/sp_core || exit $?
docker compose up -d || exit $?

cd ~/grafana_dashboard || exit $?
docker compose up -d || exit $?

cd ~/grafana_dashboard/metrics_collector || exit $?
docker compose up -d || exit $?

cd ~/jetson_profiler_module/jetson-profiler-service || exit $?
docker compose up -d || exit $?

cd ~/sp_network || exit $?
nohup ./run_sp_network.sh &
echo $! > run_sp_network.pid

cd ~/Fast-Loop-Dashboard || exit $?
docker compose up -d || exit $?

sleep 5

cd "$(dirname "$0")" || exit $?
curl -v -X 'POST' \
  'http://localhost:8000/config/ExperimentConfig.json' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d @start-all.json || exit $?
