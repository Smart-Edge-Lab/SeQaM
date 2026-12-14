# SeQaM-89 Kubernetes-based orchestrator for front-end component of eShop with browser as client app

We run a small benchmarking pod (BP) on every worker node as a DeamonSet. 
Every one of these pods exposes a NodePort, accessible for user devices.

The BP accepts `POST /benchmark` requests with the following body:

```json
{
  "body": "string",
  "cpu_ops": int,
  "expected_response_length": int,
  "compute_time": int, ignored
}
```

where `body` is any arbitrary string of any lenght, that is used to estimate the network performance; 
`cpu_ops` is the number Ackermann function iterations, that are used to estimate computing performance;
`expected_response_length` is the expected response length in bytes, that is also used to estimate the network 
performance.


We install an agent app on every user device that sends the `POST /benchmark` requests to all the 
benchmarking pods on all the worker nodes 
in regular time periods, say every 5 seconds.

The agent app measures how long does it take to send the request, compute a benchmark and 
receive a response. We call this measure `end_to_end_latency`.
The benchmarking pod responds to the agent with the time measure `compute_time` of 
how long did the benchmarking operation take.

The agent app sends `end_to_end_latency` and `compute_time` collected for every worker node
to the SeQaM api.

We collect average CPU usage on every worker node using Distributed event manager. 
