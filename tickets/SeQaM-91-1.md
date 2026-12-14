# SeQaM-91-1: Find dependency of Active Power on CPU load

* Deploy and run Distributed Event Manager on "Power Consumer" computer.
  Name it `power-consumer` and put it into the `server` section of the `ScenarioConfig`.
  Point it to the latest SeQaM central.
* Connect the "Power Consumer" computer to the `Gude Expert Power Control`
  energy meter.
* Run the following experiment
```json
{
  "experiment_name": "Active Power vs CPU",
  "eventList": [
    {
      "command": "watch_device src_device_type:energy_meter src_device_name:str interval:1000",
      "executionTime": 0
    },
    {
      "command": "cpu_load src_device_type:server src_device_name:power-consumer cores:0 load:50 time:100s mode:inc load_min:10 load_max:100 load_step:10 time_step:10",
      "executionTime": 0
    },
    {
      "command": "exit",
      "executionTime": 100001
    }
  ]
}
```

* Investigate the results using https://git.inf.fh-dortmund.de/01/iupig001/seqam-draw
