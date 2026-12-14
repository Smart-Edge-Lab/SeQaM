#!/bin/bash

curl -s -X POST http://10.20.175.187/rpc \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 3,
    "method": "call",
    "params": [
      "'$1'",
      "modem",
      "get_status",
      {}
    ]
  }'
