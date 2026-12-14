#!/bin/bash

kubectl get pods -n seqam | grep Evicted | awk '{print $1}' | xargs kubectl delete pod -n seqam
