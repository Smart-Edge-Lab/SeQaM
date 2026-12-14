#!/bin/bash

kubectl exec -n seqam -it chi-signoz-clickhouse-cluster-0-0-0 -- clickhouse-client
