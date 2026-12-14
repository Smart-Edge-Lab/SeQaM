#!/bin/bash -x

cd "$(dirname "$0")" || exit $?
curl -v -X 'POST' \
  'http://localhost:8000/config/ExperimentConfig.json' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d @stop-all.json || exit $?

cd ~/grafana_dashboard || exit $?
docker compose down || exit $?

cd ~/grafana_dashboard/metrics_collector || exit $?
docker compose down || exit $?

cd ~/sp_core || exit $?
docker compose down || exit $?

cd ~/jetson_profiler_module/jetson-profiler-service || exit $?
docker compose down || exit $?

cd ~/sp_network || exit $?
if [ -f run_sp_network.pid ]; then
  kill "$(cat run_sp_network.pid)" && rm run_sp_network.pid || exit $?
else
  pkill run_sp_network.sh || exit $?
fi

cd ~/Fast-Loop-Dashboard || exit $?
docker compose down || exit $?

cd ~/kafka-python-demo || exit $?
docker compose down || exit $?
