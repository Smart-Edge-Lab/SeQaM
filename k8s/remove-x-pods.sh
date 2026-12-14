#!/bin/bash

kubectl get pods -n seqam | grep "$1" | awk '{print $1}' | xargs kubectl delete pod -n seqam
