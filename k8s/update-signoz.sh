#!/bin/bash

helm upgrade signoz signoz/signoz \
  --namespace seqam \
  --reuse-values \
  -f k8s/overwrite-values.yaml
