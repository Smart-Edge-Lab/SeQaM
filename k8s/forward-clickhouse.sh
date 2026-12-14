#!/bin/bash

kubectl port-forward --address 0.0.0.0 -n seqam svc/signoz-clickhouse 8123:8123
