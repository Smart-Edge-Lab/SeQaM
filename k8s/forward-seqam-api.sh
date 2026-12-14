#!/bin/bash


cd "$(dirname "$0")" || exit $?

. ../api/bin/config.sh

kubectl port-forward --address 0.0.0.0 -n seqam svc/edpapi ${API_PORT}:${API_PORT}
