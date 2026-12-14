#!/bin/bash

DATABASE_USERNAME=$(kubectl exec -n seqam signoz-0 -- sh -c 'echo $CLICKHOUSE_USER')
DATABASE_PASSWORD=$(kubectl exec -n seqam signoz-0 -- sh -c 'echo $CLICKHOUSE_PASSWORD')

echo "${DATABASE_USERNAME}/${DATABASE_PASSWORD}"
