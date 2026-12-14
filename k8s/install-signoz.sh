#!/bin/bash -x

cd "$(dirname "$0")" || exit $?

helm repo add signoz https://charts.signoz.io
helm repo update
helm install signoz signoz/signoz \
   --namespace seqam --create-namespace \
   --wait \
   --timeout 1h \
   -f overwrite-values.yaml
