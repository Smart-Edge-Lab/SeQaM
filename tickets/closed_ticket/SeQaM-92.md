# SeQaM-92 Test

please test the implementation that we currently have in the `origin/feat/SeQaM-86` branch.

* build SeQaM and run the central component as docker compose up.
* configure the small benchmarking pod to have device name "worker_test" and run it as a docker compose up. 
* configure the Distributed Event Manager to have the same device name and run it on the same machine where the 
  "small benchmarking pod" is running.
* configure the Network Event Manager to have the same device name and run it on the same machine where the 
  "small benchmarking pod" is running.   
* run the benchmarking client as a docker compose up.

* try running some cpu load using the "SeQaM chat" and check if cpu load is really happening.
