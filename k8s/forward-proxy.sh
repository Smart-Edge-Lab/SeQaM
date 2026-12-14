#!/bin/bash

kubectl port-forward --address 0.0.0.0 -n seqam svc/nginx-proxy 30081:30081

