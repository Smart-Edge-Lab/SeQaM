# SeQaM (Service Quality Management) Platform Specification

## Intro

SeQaM Platform should be useful for conducting experiments with client-server application response time 
(end-to-end latency) under different loads. The results of the experiments should help getting insights on how to reduce 
this response time for mission-critical applications.


## Conformance

In the current specification, “shall” is to be interpreted as a requirement on an implementation or
on a program; conversely, “shall not” is to be interpreted as a prohibition. 
This convention is borrowed from ISO/IEC 9899:2017.


## Architecture

SeQaM shall consist of the following components:

1. [**Command Translator**](#1-command-translator) --- a function of the [**API**](#8-api), 
   @common/src/seqam_component_vocabulary_fh_dortmund_project_emulate/utils.py (`process_command`)
2. [**Event Orchestrator**](#2-event-orchestrator) --- a function of the [**API**](#8-api), 
   @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py (`EventService.post_event`)
3. [**Experiment Dispatcher**](#3-experiment-dispatcher) --- a function of the [**API**](#8-api), 
   @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py (`EventService.dispatch_experiment`)
4. [**Web Frontend Console**](#4-web-frontend-console) @api/src/edpapi_fh_dortmund_project_emulate/static
5. [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) @src/main/Distributed/DistributedModules/EventManager/DistEventManagerModule.py
6. [**Network Event Manager Agent**](#6-network-event-manager-agent) @src/main/Network/NetworkModules/EventManager/NetworkEventManagerModule.py
7. [**Agentless (ssh) Manager**](#7-agentless-ssh-manager) @src/main/agent-less
8. [**API**](#8-api) @api
9. [**Small Benchmarking Client**](#9-small-benchmarking-client) @small_benchmarking_client_fh_dortmund_project_emulate
10. [**Small Benchmarking Pod**](#10-small-benchmarking-pod) @small_benchmarking_pod_fh_dortmund_project_emulate
11. [**Local Resource Fetcher**](#11-local-resource-fetcher) @local_resource_fetcher_fh_dortmund_project_emulate
12. [**Net Spy**](#12-net-spy) @src/main/Network/seqam-net-spy
13. [**5G Spy**](#13-5g-spy) --- a function of the [**API**](#8-api), @api/src/seqam_5g_spy_fh_dortmund_project_emulate
14. [**WiFi Spy**](#14-wifi-spy) --- a function of the [**API**](#8-api), @api/src/seqam_wifi_spy_fh_dortmund_project_emulate
15. [**MQTT Spy**](#15-mqtt-spy) --- a function of the [**API**](#8-api), @api/src/seqam_mqtt_spy_fh_dortmund_project_emulate
16. [**Router Emulator**](#16-router-emulator) --- a function of the [**API**](#8-api), 
    @api/src/edpapi_fh_dortmund_project_emulate/metric/router_emulator.py

The [**Command Translator**](#1-command-translator), the [**Event Orchestrator**](#2-event-orchestrator) and the 
[**Experiment Dispatcher**](#3-experiment-dispatcher) are logical roles, and the [**5G Spy**](#13-5g-spy), the 
[**WiFi Spy**](#14-wifi-spy), the [**MQTT Spy**](#15-mqtt-spy) and the [**Router Emulator**](#16-router-emulator) are 
functions of the API. They shall run inside the [**API**](#8-api) process and shall not be deployed, addressed or 
health-checked as separate components.

All components, except of [**Agentless (ssh) Manager**](#7-agentless-ssh-manager), the 
[**Local Resource Fetcher**](#11-local-resource-fetcher), the [**Net Spy**](#12-net-spy) and the functions of the API 
above, 
shall have a [**/health**](#health-api) endpoint, responding on 
http GET requests with http **200 OK**, and shall state its version number in the response payload. 
This endpoint can be used as a health check to ensure that specific component is up and running.

The health of the [**Agentless (ssh) Manager**](#7-agentless-ssh-manager) can be checked with a try to execute some basic shell command like 
**echo**.

How the components shall be built, configured and deployed is described in 
[Deployment and Packaging](#deployment-and-packaging).

### Inter-component communication

The components shall communicate as follows:

- The [**Web Frontend Console**](#4-web-frontend-console), the [**Net Spy**](#12-net-spy), the [**Small Benchmarking Client**](#9-small-benchmarking-client) 
  and the [**Local Resource Fetcher**](#11-local-resource-fetcher) shall open a WebSocket connection to the [**API**](#websocket-console) 
  (**/console/ws**). The first message on every such connection shall be a [**Hello**](#hello-message) json message 
  introducing the connecting component.
- The [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent), the 
  [**Network Event Manager Agent**](#6-network-event-manager-agent) and the other agents exposing http endpoints shall 
  register themselves by periodically sending their [**Hello**](#hello-message) message to the 
  **POST /config/ScenarioConfig.json** endpoint of the [**API**](#8-api). The [**API**](#8-api) shall add or update the 
  device entry in the [**Scenario Configuration File**](#scenario-configuration-file) accordingly.
- The [**API**](#8-api) shall deliver events to the agents with http requests towards the agent urls resolved from the 
  [**Scenario Configuration File**](#scenario-configuration-file). If the device entry declares a *proxy_url* with the 
  **seqam://***fetcher-name* scheme, the request shall be relayed through the WebSocket connection of the 
  [**Local Resource Fetcher**](#11-local-resource-fetcher) named *fetcher-name*; any other *proxy_url* shall be used as an http proxy.
- Several [**API**](#8-api) instances can run side by side. They shall share state through a **RabbitMQ** broker 
  (url from the **RABBITMQ_URL** environment variable), using fanout exchanges:

  | Exchange | Purpose |
  |---|---|
  | **chat** (or the value of **RABBITMQ_CHAT_EXCHANGE**) | [Console messages](#console-message) that shall reach every open [**Web Frontend Console**](#4-web-frontend-console) session on every API instance. |
  | **experiment_events** | [Stop module](#stop-module-command) events that shall cancel a running experiment on every API instance. |
  | **fetcher_***instance-id* | Requests to and responses from a [**Local Resource Fetcher**](#11-local-resource-fetcher) connected to another API instance. |

#### Hello message

A component shall introduce itself with the following json message:

```json
{
  "component_type": "*component-type*",
  "component_name": "*component-name*",
  "component_host": "*host*",
  "component_port": *port*,
  "device_type": "*device-type*",
  "device_name": "*device-name*",
  "co2_rank": *co2-rank*,
  "proxy_url": "*proxy-url*",
  "k8s_cluster_id": "*cluster-id*"
}
```

where *component-type* is one of **chat**, **distributed_event_manager**, **network_event_manager**, **net_spy**, 
**benchmark_agent**, **benchmark_client** or **local_resource_fetcher**; only *component-type* and *component-name* 
are required; when *host* is omitted, the [**API**](#8-api) shall use the source address of the request.

#### Console message

Status and error messages shown on the [**Web Frontend Console**](#4-web-frontend-console) shall be json objects:

```json
{
  "sender": "*sender*",
  "text": "*text*",
  "error": *error-code*
}
```

where *error-code* is **0** for informational messages and a non-zero http-like status code otherwise.


## Synopsis

We use the following conventions, similar to [gnu man pages](https://gitlab.com/man-db/man-db/-/blob/main/man/man1/man.man1#L150):

**bold text**     ---     type exactly as shown.

*italic text*     ---   replace with appropriate argument.

\[**abc**\]      ---       any or all arguments within \[ \] are optional.

*argument* ...    ---   argument is repeatable.

\[*expression*\] ... ---  entire expression within \[ \] is repeatable.


## 1. Command Translator

### Command Translator functional requirements

The **Command Translator** shall convert a [plain text input](#command-translator-input-payload) into the 
[output json payload](#command-translator-output-payload) and hand it over to the 
[**Event Orchestrator**](#2-event-orchestrator) inside the same [**API**](#8-api) process.

The plain text input shall arrive as a text frame on the [**WebSocket Console**](#websocket-console) connection of a 
[**Web Frontend Console**](#4-web-frontend-console) session, or as an **eventList** *command* of the 
[**Experiment Configuration file**](#experiment-configuration-file).

If the input cannot be converted or handled, the **Command Translator** shall send a [console message](#console-message) 
with a non-zero *error* code back to the [**Web Frontend Console**](#4-web-frontend-console) session that sent the input.
The session shall stay open.


### Command Translator input payload

A command consist of an *action* followed by a list of argument *name:value* pairs:

*action* \[ *arg-name*:*arg-value* \] ...

where any or all *arg-values* can be optionally quoted with single **'** or double **"** quotes; these optional quotes 
become mandatory if a value contains whitespace(s).

**ssh** and **help** commands support a shorten form of the above format:

**ssh** *src_device_type* *src_device_name* \[*command*\] ...

where *command* can readily contain any number of whitespaces without the requirement to be quoted,

that is equivalent to

**ssh** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **command**:**"**\[*command*\] ...**"**

where \[*command*\] is quoted with either double or single quotes if it contains whitespaces.

**help** \[*command*\]

is equivalent to

**help** \[**command**:*command*\]


### Command Translator output payload

The Command Translator shall convert the plain text input into json as follows:

```json
{
  "action": "*action*",
  "arg1-name": "arg1-value",
  "arg2-name": "arg2-value",
  ...,
  "argN-name": "argN-value"
}
```

where *action* is the first term in the plain text input, *argX-name*, *argX-value* are the colon(**:**)-separated 
name-value pairs. Quotes around an *arg-value* shall be removed.

This very json shall be handed over to the [**Event Orchestrator**](#2-event-orchestrator).

The same json can also be posted directly to the [**POST /event**](#post-event) endpoint of the [**API**](#8-api).


### Configuration Files

The **Configuration Files** shall be kept in one directory, given by the **SEQAM_CONFIG_PATH** environment variable 
of the [**API**](#8-api). This directory shall hold:

- an `env` file (see [below](#env));
- the [**Scenario Configuration File**](#scenario-configuration-file) `ScenarioConfig.json`;
- the [**Experiment Configuration file**](#experiment-configuration-file) `ExperimentConfig.json`;
- the `RouterConfig.json` file with vendor-specific router settings;
- an auto-generated ssh key pair `ecdsa` / `ecdsa.pub` used by the [**Ssh command**](#ssh-command).

No separate per-module host/port configuration file shall be required: the agents can either be declared statically in 
the [**Scenario Configuration File**](#scenario-configuration-file) or [register](#inter-component-communication) 
themselves at the [**API**](#8-api), and the [**Command Translator**](#1-command-translator), the 
[**Event Orchestrator**](#2-event-orchestrator) and the [**Experiment Dispatcher**](#3-experiment-dispatcher) run inside it.

#### env

The format of the `env` file is as follows:

```shell
ENVIRONMENT_VARIABLE1_NAME=ENVIRONMENT_VARIABLE1_VALUE
ENVIRONMENT_VARIABLE2_NAME=ENVIRONMENT_VARIABLE2_VALUE
...
ENVIRONMENT_VARIABLEN_NAME=ENVIRONMENT_VARIABLEN_VALUE
```

The environment variables declared in the `env` file can be used in any json configuration file as follows:

```json
$ENVIRONMENT_VARIABLE_NAME | *default-value*
```
where **\$ENVIRONMENT\_VARIABLE\_NAME** is the environment variable name prefixed with the **\$** sign;
*default-value* is the default value that shall be used in case when the environment variable is not declared or is empty.

An example `env` file is as follows:

```shell
SEQAM_CENTRAL_HOST=10.20.230.44
DATABASE_ENDPOINT="$SEQAM_CENTRAL_HOST"
OTLP_URL="$DATABASE_ENDPOINT":4317
API_HOST="$SEQAM_CENTRAL_HOST"
API_PORT=8000
MECS_WARE_5G_URL="https://PLEASE_CHANGE_ME:6327"
MECS_WARE_5G_LOGIN=SECRET
MECS_WARE_5G_PASSWORD=SECRET
CEA_MANAGER_URL="$SEQAM_CENTRAL_HOST":5001
FIVE_G_MODEM_RPC_USER=root
FIVE_G_MODEM_RPC_PASS=admin

TELTONIKA_5G_MODEM_API=https://10.20.175.205/api
TELTONIKA_5G_MODEM_USER=admin
TELTONIKA_5G_MODEM_PASS=admin

GUDE_EXPERT_POWER_CONTROL_URL=10.20.230.42  # 10.20.229.48
```

## 2. Event Orchestrator

### Event Orchestrator functional requirements

The **Event Orchestrator** shall accept the [json payloads](#command-translator-output-payload) produced by the 
[**Command Translator**](#1-command-translator) or posted to the [**POST /event**](#post-event) endpoint of the 
[**API**](#8-api). It shall handle the [start module](#start-module-command) and [stop module](#stop-module-command) 
commands of the [**Experiment Dispatcher**](#3-experiment-dispatcher) and the commands that need no agent 
(e.g. [hello](#hello-command), [help](#help-command), [nop](#nop-command), [ssh](#ssh-command)) itself.
It shall forward all other payloads to either [**Distributed Event Manager**](#5-distributed-event-manager-agent),
[**Network Event Manager**](#6-network-event-manager-agent), [**Agentless ssh Manager**](#7-agentless-ssh-manager),
[**Small Benchmarking Client**](#9-small-benchmarking-client), or [**Small Benchmarking Pod**](#10-small-benchmarking-pod)
according to the current state of its **GET /config/ScenarioConfig.json** endpoint (see [here](#scenario-configuration-file)).

It shall support json payload equivalents to the following plain-text commands (see [input](#command-translator-input-payload) 
and [output](#command-translator-output-payload)). Every command shall accept an optional 
**comment**:"*any optional human-readable comment*" argument, which has no effect on its execution.

The commands shall be handled as follows:

| Command | Handled by |
|---|---|
| [hello](#hello-command), [help](#help-command), [nop](#nop-command), [exit](#exit-command), [ssh](#ssh-command), [start_module](#start-module-command), [stop_module](#stop-module-command) | the **Event Orchestrator** itself |
| [start_cea](#start-cea-command) | the external **CEA manager** (**CEA_MANAGER_URL**) |
| [gpu_load](#gpu-load-command) | the external **GPU stressor service** (**SEQAM_GPU_STRESSOR_SERVICE**) |
| [watch_device](#watch-device-command), [stop_watch](#stop-watch-command) with a *src_device_type* of **router**, **5g_ue**, **wifi_ue**, **energy_meter**, **benchmark_client** or **mqtt_broker** (*passive devices*) | the [**API**](#8-api) itself |
| [cpu_load](#cpu-load-command), [memory_load](#memory-load-command), [stop_cpu_load](#stop-cpu-load-command), [watch_device](#watch-device-command) and [stop_watch](#stop-watch-command) for **ue** and **server** devices | the [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) |
| [network_load](#network-load-command), [stop_network_load](#stop-network-load-command), [network_bandwidth](#network-bandwidth-command) | the [**Network Event Manager Agent**](#6-network-event-manager-agent) |
| [set_bs_power](#set-bs-power-command), [migrate, connect, disconnect](#migrate-connect-and-disconnect-commands) | the agent whose *paths* in the [**Scenario Configuration File**](#scenario-configuration-file) declare an endpoint for the action |

A command forwarded to an agent shall be sent with http POST to the endpoint that the 
[**Scenario Configuration File**](#scenario-configuration-file) declares for the *action* on the device given by 
*src_device_type* and *src_device_name*. The response of the agent, or the error, shall be published as a 
[console message](#console-message).

*duration* arguments (**time**) are a number followed by a unit: **s** (seconds), **m** (minutes), **h** (hours) or 
**d** (days), e.g. **30s**.

### Hello command

[Synopsis](#synopsis):

**hello**

is a health-check command that shall propagate from [**Command Translator**](#1-command-translator) to [**Event Orchestrator**](#2-event-orchestrator) and broadcast all open [**Web Frontend Console**](#4-web-frontend-console) sessions with any greeting message meaning that the **Event Orchestrator** of the [**API**](#8-api) is reachable.

### Help command

[Synopsis](#synopsis):

**help** \[*command*\]

or alternatively

**help** \[**command**:*command*\]

where *command* is any command name described in the current specification, like **hello**, **cpu_load**, **network_load** or even **help** itself.

This command broadcasts all open [**Web Frontend Console**](#4-web-frontend-console) sessions with a short documentation about the *command*, if the *command* is specified, or, otherwise, if *command* is not specified, with the list of all commands(actions) that the platform currently supports. 

The short documentation shall list the arguments of the *command* as *name*:*type*, with optional arguments in 
square brackets, e.g. `nop time:str`.

### Cpu load command

[Synopsis](#synopsis):

**cpu_load** **time**:*duration* **load**:*load-value* **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **cores**:*number-of-cores* \[
**comment**:"*any optional human-readable comment*"
**pods**:*number-of-pods*
**mode**:*stress-mode*
**random_seed**:*random-seed*
**load_min**:*load-min*
**load_max**:*load-max*
**load_step**:*load-step*
**time_step**:*time-step*
\]

where *src_device_type* --- type of the device that shall be stressed;
*src_device_name* --- name of the device that shall be stressed; *number-of-pods* (default **1**) --- the number of 
processes, each loading *number-of-cores* cores, that shall stress the device: when greater than 1 and the 
[**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) runs in Kubernetes, it shall start 
*number-of-pods* − 1 additional stressing pods on the same node, all starting at the same time; all other parameters shall have actual [implementation](#cpu-load-implementation) and meaning only in the [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent).

The [**Event Orchestrator**](#2-event-orchestrator) shall not take any action while receiving the cpu load command, except of just forwarding it using http POST to the proper [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) instance resolved using the [**Scenario Configuration File**](#scenario-configuration-file) by specified *src_device_type* and *src_device_name* arguments.

### Memory load command

[Synopsis](#synopsis):

**memory_load** **time**:*duration* **load**:*load-value* **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **workers**:*number-of-workers* \[
**comment**:"*any optional human-readable comment*"
**mode**:*stress-mode*
**random_seed**:*random-seed*
**load_min**:*load-min*
**load_max**:*load-max*
**load_step**:*load-step*
**time_step**:*time-step*
\]

This command is similar to the `cpu_load` command, but it stresses the memory of the target device. The `load` argument specifies the amount of memory to be allocated, and it shall be a number followed by a unit (b, k, m, g).

### Watch Device command

[Synopsis](#synopsis):

**watch_device** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **interval**:*interval* \[
**metrics**:*metrics-list*
**vendor**:*vendor*
**emulate**:*emulate*
**token**:*token*
**benchmarking_service_name**:*service-name*
**benchmarking_network_weight**:*weight*
**benchmarking_compute_weight**:*weight*
**benchmarking_energy_weight**:*weight*
**benchmarking_co2_weight**:*weight*
**benchmarking_cpu_load_weight**:*weight*
**benchmarking_cpu_pressure_weight**:*weight*
**benchmarking_cpu_ops**:*cpu-ops*
**benchmarking_data_size**:*data-size*
\]

This command starts a watcher on a device to collect metrics every *interval* milliseconds. A new 
**watch_device** for the same device shall replace the previous watcher.

For **ue** and **server** devices, the command shall be forwarded to the 
[**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) of the device. *metrics-list* is a 
comma-separated list of the metrics to collect, for example cpu_state.cpu, cpu_state.core_times, 
cpu_state.core_temperatures, memory_state, memory_state.temperature, net_state, io_state, gpu_state, processes, pods.

For passive devices, the [**API**](#8-api) shall sample the device itself:

| *src_device_type* | What is sampled |
|---|---|
| **router** | router interface metrics over SNMP, or from the [**Router Emulator**](#16-router-emulator) if the device has `emulate` set |
| **5g_ue** | the 5G modem status and RTT ([**5G Spy**](#13-5g-spy); *metrics-list*: **status**, **rtt**); *vendor* is one of **teltonika**, **GL**, **quectel** or **direct** (default); *emulate* (**True**/**False**, default **False**) emulates the modem instead of querying it; *token* is an optional session token for the modem API |
| **wifi_ue** | the WiFi link status ([**WiFi Spy**](#14-wifi-spy); *metrics-list*: **wifi**) |
| **mqtt_broker** | every message published on the broker ([**MQTT Spy**](#15-mqtt-spy); *metrics-list* is the topic filter, default **#**) |
| **energy_meter** | the energy consumption values |
| **benchmark_client** | one benchmark run of the [**Small Benchmarking Client**](#9-small-benchmarking-client)(s) named in *src_device_name* (comma-separated) |

For **benchmark_client**, the **benchmarking_*** arguments shall be passed to the benchmark run: 
*service-name* (default **x**) --- the service whose worker nodes are benchmarked; the six *weight*s --- the weights of 
the [cost function](#cost-function), with the same defaults as in [**GET /optimal-worker-node**](#get-optimal-worker-node); 
*cpu-ops* (default **100**) --- the number of CPU operations the [**Small Benchmarking Pod**](#10-small-benchmarking-pod) 
performs per request; *data-size* (default **1000**) --- the expected length of its response. Before the first run, the [**API**](#8-api) shall make sure that the 
[**Distributed Event Manager Agents**](#5-distributed-event-manager-agent) of the benchmarked worker nodes watch at 
least the cpu_state.cpu, cpu_state.core_times and pods metrics.

### Stop Watch command

[Synopsis](#synopsis):

**stop_watch** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name*

This command stops the watcher started by the [watch_device](#watch-device-command) command on the same device.

### Set BS Power command

[Synopsis](#synopsis):

**set_bs_power** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **power**:*power*

This command sets the power of a base station.

No agent shipped with SeQaM declares an endpoint for this action; it shall be forwarded only to a device whose *paths* 
in the [**Scenario Configuration File**](#scenario-configuration-file) declare one.

### Nop command

[Synopsis](#synopsis):

**nop** **time**:*duration*

This command does nothing for the specified `duration`. It is useful for creating delays in experiments.

### Exit command

[Synopsis](#synopsis):

**exit** \[**module**:*module*\]

where *module* is the same as in the [Start module command](#start-module-command) and is ignored.

This command shall take no action. In an [**Experiment Configuration file**](#experiment-configuration-file) it marks 
the end of the experiment: the *experiment* span shall not end before the **executionTime** of the last command handled 
by the **Event Orchestrator**.

### Stop Cpu Load command

[Synopsis](#synopsis):

**stop_cpu_load** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name*

This command shall stop all stress processes ([cpu](#cpu-load-command) and [memory](#memory-load-command) loads) 
started by the [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) of the device.

### Gpu Load command

[Synopsis](#synopsis):

**gpu_load** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **rps**:*requests-per-second* \[
**duration**:*seconds*
**warmup**:*warmup*
**max_concurrent**:*max-concurrent*
\]

This command shall ask the GPU stressor service, whose url is given by the **SEQAM_GPU_STRESSOR_SERVICE** environment 
variable of the [**API**](#8-api), to load the GPU of node *src_device_name* with *requests-per-second* 
requests for *seconds* (default **30**), with at most *max-concurrent* (default **32**) requests in flight, after a 
warm-up when *warmup* is **True** (default). It shall be sent as http POST to **/load** of that service with the json 
body `{"node_id", "rps", "duration", "warmup", "max_concurrent"}`. If **SEQAM_GPU_STRESSOR_SERVICE** is not set, 
the command shall fail with an error [console message](#console-message).

### Start CEA command

[Synopsis](#synopsis):

**start_cea** **client_count**:*n* **client_cores**:*n* **client_cpu_ops**:*n* **request_size**:*bytes* **wait_time**:*ms* **server_cores**:*n* **server_cpu_ops**:*n* **response_size**:*bytes* **protocol**:**tcp**|**udp** \[
**client_dm_id**:*id*
**client_instruction_type**:*n*
**client_profile**:*n*
**server_dm_id**:*id*
**server_instruction_type**:*n*
**server_profile**:*n*
\]

This command shall start a client-server emulation run on the external **CEA manager**, whose host and port are given 
by the **CEA_MANAGER_URL** environment variable of the [**API**](#8-api), by sending an http POST to 
**/api/Main/StartAction** with the arguments translated to the CEA manager's camel-case json fields 
(e.g. *client_count* → `numberOfClients`, *protocol* → `networkProtocol` **1** for tcp, **2** for udp).

### Network Bandwidth command

[Synopsis](#synopsis):

**network_bandwidth** **time**:*duration* **bandwidth**:*bandwidth* **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* \[**interface**:*interface*\]

This command changes the bandwidth of a network interface on a device for *duration*. It shall be forwarded to the 
[**Network Event Manager Agent**](#6-network-event-manager-agent) of the device (**/event/network/bandwidth**).

### Migrate, Connect, and Disconnect commands

[Synopsis](#synopsis):

**migrate** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **time**:*duration* \[**dst_device_type**:*dst_device_type* **dst_device_name**:*dst_device_name* **interface**:*interface*\]

**connect** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **time**:*duration* \[**dst_device_type**:*dst_device_type* **dst_device_name**:*dst_device_name* **interface**:*interface*\]

**disconnect** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **time**:*duration* \[**dst_device_type**:*dst_device_type* **dst_device_name**:*dst_device_name* **interface**:*interface*\]

These commands are used to manage network connections between devices.

No agent shipped with SeQaM declares an endpoint for these actions; they shall be forwarded only to a device whose 
*paths* in the [**Scenario Configuration File**](#scenario-configuration-file) declare one.


### Scenario Configuration File

The **Scenario Configuration File** (`ScenarioConfig.json`) defines the devices and their components in the test 
environment. It is read from the [**Configuration Files**](#configuration-files) at start-up and then kept up to date 
by the agents [registering](#inter-component-communication) themselves; its current state is served by 
**GET /config/ScenarioConfig.json** of the [**API**](#8-api).

```json
{
  "distributed": {
    "*device_type*": [
      {
        "name": "*device_name*",
        "component_type": "*component_type*" | ["*component_type_1*", "*component_type_2*"],
        "host": "*host*",
        "port": *port* | [*port1*, *port2*],
        "paths": [
          { "*action*": { "endpoint": "/*path*" }, ... },
          ...
        ],
        "description": "*description*",
        "vendor": "*vendor*",
        "co2_rank": *co2_rank*,
        "proxy_url": "*proxy_url*",
        "k8s_cluster_id": "*cluster_id*",
        "ssh_port": *ssh_port*,
        "ssh_user": "*ssh_user*",
        "emulate": *emulate*
      }
    ]
  }
}
```

- ***device_type***: one of **ue**, **server**, **router**, **5g_ue**, **wifi_ue**, **energy_meter**, 
  **benchmark_client** or **mqtt_broker**.
- **`name`** (required): the device name used as *src_device_name* / *dst_device_name* in commands.
- **`component_type`**: a component type, or a list of them, of the agents running on the device 
  (**distributed_event_manager**, **network_event_manager**, **benchmark_agent**, **net_spy**, **benchmark_client**, 
  **local_resource_fetcher**).
- **`port`**: a port, or a list of ports corresponding to each `component_type`.
- **`paths`**: a list, corresponding to each `component_type`, of maps from *action* to the url path that handles it. 
  When an agent registers itself, the default paths of its component type shall be used.
- **`host`**: hostname, IPv4 or IPv6 literal of the device.
- **`description`**, **`vendor`**: free text; for routers, *vendor* selects the vendor section of `RouterConfig.json`, 
  which supplies the SNMP OID fields (`extends`, `base_oids`, `interface_oids`, `memory_oids`, `cpus_oid`).
- **`co2_rank`**: a floating-point value representing the CO2 emission rank of the device's location.
- **`proxy_url`**: how the [**API**](#8-api) reaches the device's agents (see [here](#inter-component-communication)).
- **`k8s_cluster_id`**: the Kubernetes cluster the device belongs to.
- **`ssh_port`**, **`ssh_user`**: used by the [ssh command](#ssh-command).
- **`emulate`**: emulate the device instead of querying it (passive devices).

This structure allows a single device to host multiple components, each with its own dedicated port and API endpoints. For example, a server might have a `distributed_event_manager` on one port and a `benchmark_agent` on another. 

### Network load command

[Synopsis](#synopsis):

**network_load** **time**:*duration* **load**:*load-value* **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **dst_device_type**:*dst_device_type* **dst_device_name**:*dst_device_name* \[
**comment**:"*any optional human-readable comment*"
**udp**:*udp*
**interface**:*interface*
**mode**:*stress-mode*
**random_seed**:*random-seed*
**load_min**:*load-min*
**load_max**:*load-max*
**load_step**:*load-step*
**time_step**:*time-step*
\]

The command payload shall be enriched with the destination device IP address from the [**Scenario Configuration File**](#scenario-configuration-file) by specified *dst_device_type*, *dst_device_name* and forwarded using http POST to the [**Network Event Manager Agent**](#6-network-event-manager-agent) endpoint, whose url is resolved from the same [**Scenario Configuration File**](#scenario-configuration-file) by specified *src_device_type* and *src_device_name*.

*udp* (**True**/**False**, default **False**) selects UDP instead of TCP traffic; *interface* optionally names the 
network interface of the source device.

### Stop Network Load command

[Synopsis](#synopsis):

**stop_network_load** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name*

This command shall stop all [network loads](#network-load-command) started by the 
[**Network Event Manager Agent**](#6-network-event-manager-agent) of the device.


### Start module command

[Synopsis](#synopsis):

**start_module** **module**:*module*

where *module* is either **experiment_dispatcher** or **sap**.

For **module:experiment_dispatcher** the command shall start the [**Experiment Dispatcher** start action](#experiment-dispatcher-start-action) 
in the background. It accepts an optional **source**:*source* argument, where *source* is **file** (default) to read the 
[**Experiment Configuration file**](#experiment-configuration-file) from the [**Configuration Files**](#configuration-files), 
or **cache** to use the one last posted to the **POST /config/ExperimentConfig.json** endpoint of the [**API**](#8-api).


### Stop module command

[Synopsis](#synopsis):

**stop_module** **module**:*module*

where *module* is the same as in the [Start module command](#start-module-command).

For **module:experiment_dispatcher** the command shall start the [**Experiment Dispatcher** stop action](#experiment-dispatcher-stop-action).


### Ssh command

[Synopsis](#synopsis):

**ssh** *src_device_type* *src_device_name* \[*command*\] ...

or, equivalently,

**ssh** **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **command**:"*command*"

where *src_device_type* --- type of the device that shall execute the *command*;
*src_device_name* --- name of the device that shall execute the *command*.

The command shall execute the given bash *command* on the device specified by *src_device_type* and *src_device_name* using an [ssh daemon](#7-agentless-ssh-manager). The host, port and username, that shall be used to connect to the ssh daemon on the device, are resolved from the *host*, *ssh_port* (default **22**) and *ssh_user* (required) fields of the device in the [**Scenario Configuration File**](#scenario-configuration-file). The output of the *command* shall be published as a [console message](#console-message).

The ssh private key shall be taken from the `ecdsa` file of the [**Configuration Files**](#configuration-files).

The ssh public key shall be accessible using an arbitrary [url on the **API**](#get-ssh-public-key-api).


## 3. Experiment Dispatcher

### Experiment Dispatcher functional requirements

The **Experiment Dispatcher** shall be triggered by the [start module](#start-module-command) and 
[stop module](#stop-module-command) commands with **module:experiment_dispatcher**, and by posting an 
[**Experiment Configuration file**](#experiment-configuration-file) with **"execute_immediately": true** to the 
**POST /config/ExperimentConfig.json** endpoint of the [**API**](#8-api).

#### Experiment Dispatcher start action

On *start*, the **Experiment Dispatcher** shall:

1. read the [**Experiment Configuration file**](#experiment-configuration-file) and order its **eventList** by 
   **executionTime**;
2. split the commands into the ones that shall be executed by an agent (resolved from the 
   [**Scenario Configuration File**](#scenario-configuration-file) by *src_device_type* and *src_device_name*) and the 
   ones handled by the [**Event Orchestrator**](#2-event-orchestrator) itself;
3. check the [**/health**](#health-api) endpoint of every agent involved; if any agent is unhealthy, it shall abort the 
   experiment and report this to the [**Web Frontend Console**](#4-web-frontend-console);
4. otherwise, open the parent *experiment* span (see below), set a common *start_timestamp* a few seconds in the future, 
   and post the whole [**Experiment Configuration file**](#experiment-configuration-file), extended with *start_timestamp* 
   and *experiment_context*, to the **POST /experiment** endpoint of every agent involved. Every agent shall schedule 
   the commands addressed to its own device at *start_timestamp* + **executionTime**;
5. pass the remaining commands to the [**Event Orchestrator**](#2-event-orchestrator) at *start_timestamp* + **executionTime**.

The *experiment-name* from the [**Experiment Configuration File**](#experiment-configuration-file) shall be sent towards **OTLP Collector** as a name of the parent span of the experiment trace (*experiment* span).

The host running the **OTLP Collector** shall be resolved from the [**env**](#env) file like the following:

```shell
OTLP_URL=10.20.229.149:4317
```

The *experiment_context* shall carry the parent *experiment* span context (W3C trace context), so that the spans of all 
commands of the experiment become children of the *experiment* span.

#### Experiment Configuration file

The **Experiment Configuration file** should specify the *experiment-name* and list a sequence of **command** -- **executionTime** pairs. Where **executionTime** is the *time* (in milliseconds since the start of the experiment) when the **command** shall be executed; the **command** shall be specified in the form of plain text as described in the [**Command Translator** input payload](#command-translator-input-payload).

The **Experiment Configuration file** follows the below format:

```json
{
  "experiment_name": "*experiment-name*",
  "execute_immediately": *execute-immediately*,
  "eventList": [
    {
      "command": "*action* [ *arg-name*:*arg-value* ] ...",
      "executionTime": *time*
    },
    ...
  ]
}
```

where *execute-immediately* (**true**/**false**, default **false**) --- when the file is posted to 
**POST /config/ExperimentConfig.json**, start the experiment right away. The fields *start_timestamp* (seconds since 
the epoch) and *experiment_context* shall be set by the [**Experiment Dispatcher**](#3-experiment-dispatcher) when it 
sends the file to the agents and shall not be written by the user.

The **commands** in the **eventList** can have **executionTimes** and *durations* (see [cpu load](#cpu-load-command) and [network load](#network-load-command)) that overlap each other. So several commands can be running simultaneously.

An example **Experiment Configuration file** is as follows:

```json
{
  "experiment_name": "Gradually increasing CPU and static network loads",
  "eventList": [
    {
      "command": "cpu_load src_device_type:ue src_device_name:ue001 cores:5 load:0 load_min:10 load_max:99 load_step:10 time_step:6 time:60s mode:inc",
      "executionTime": 0
    },
    {
      "command": "memory_load src_device_type:ue src_device_name:ue001 workers:5 load:20m time:10s",
      "executionTime": 5000
    },
    {
      "command": "network_load src_device_type:ue src_device_name:load-client dst_device_type:server dst_device_name:load-server load:5 time:29s",
      "executionTime": 0
    },
    {
      "command": "network_load src_device_type:server src_device_name:load-server dst_device_type:ue dst_device_name:load-client load:5 time:29s",
      "executionTime": 30005
    },
    {
      "command": "exit",
      "executionTime": 61000
    }
  ]
}
```

#### Experiment Dispatcher stop action

On *stop*, the **Experiment Dispatcher** shall stop executing the commands listed in the [**Experiment Configuration file**](#experiment-configuration-file) on every [**API**](#8-api) instance (through the **experiment_events** [RabbitMQ exchange](#inter-component-communication)), and send an http DELETE request to the **/experiment** endpoint of every agent involved; the agents shall cancel their scheduled commands and stop the running loads.


## 4. Web Frontend Console

### Web Frontend Console functional requirements

The **Web Frontend Console** shall provide user with a GUI where one shall be able to type the [plain-text commands](#command-translator-input-payload), send them to the [**Command Translator**](#1-command-translator), and read the status and error messages from the components.

It shall be served by the [**API**](#8-api) and shall open a WebSocket connection to the [**WebSocket Console**](#websocket-console) 
endpoint of the same host and port it was loaded from. It shall introduce itself with a [**Hello**](#hello-message) 
message with **"component_type": "chat"**, then send every command as a text frame and show every received 
[console message](#console-message).


## 5. Distributed Event Manager Agent

### Distributed Event Manager Agent functional requirements

The **Distributed Event Manager Agent** shall run on every **ue** and **server** device whose load it shall generate 
or whose metrics it shall collect. It shall listen on the port given by the **DISTRIBUTED_EVENT_MANAGER_PORT** 
environment variable (default **9001**) and [register itself](#inter-component-communication) with 
**"component_type": "distributed_event_manager"**, the device type and name taken from **SEQAM_DEVICE_TYPE** and 
**SEQAM_DEVICE_NAME**.

It shall expose the following http endpoints:

| Method | Path | Body | Action |
|---|---|---|---|
| POST | /event/stress/cpu_load | [cpu_load](#cpu-load-command) payload | stress the CPU as described [below](#cpu-load-implementation) |
| POST | /event/stress/memory_load | [memory_load](#memory-load-command) payload | allocate and keep *load* bytes of memory for *duration* |
| POST | /event/stop_cpu_load | [stop_cpu_load](#stop-cpu-load-command) payload | stop every load the agent has started |
| POST | /event/watch | [watch_device](#watch-device-command) payload | start (or reconfigure) posting metrics, see below |
| GET | /event/watch | — | return the current watch_device payload, or *null* |
| POST | /event/stop_watch | [stop_watch](#stop-watch-command) payload | stop posting metrics |
| POST | /experiment | [Experiment Configuration file](#experiment-configuration-file) | schedule the commands addressed to this device, see [Experiment Dispatcher](#experiment-dispatcher-start-action) |
| DELETE | /experiment | — | cancel the scheduled commands and stop every running load |
| GET | /health | — | return `{"version": ...}` like the [API](#health-api) |

The stress shall be generated with [stress-ng](https://github.com/ColinIanKing/stress-ng):

- **cpu_load**: `stress-ng --cpu <cores> --cpu-load <load> --timeout <time>`, one command per interval of the 
  [dynamic load modes](#dynamic-load-options);
- **memory_load**: `stress-ng --vm 1 --vm-bytes <load> --vm-keep --timeout <time>`.

Every process the agent starts shall run in its own process group, so that **stop_cpu_load** and **DELETE /experiment** 
can stop it together with its children.

When the **pods** field of a **cpu_load** payload is greater than **1** and the agent runs in a Kubernetes pod, the agent 
shall start **pods**−1 additional pods with the same image (**SEQAM_IMAGE_NAME**) on the same node, in the namespace 
**SEQAM_POD_NAMESPACE** (default **default**). Each additional pod shall run the same command once, with **pods** set 
to 1, at the same start time as the agent itself, and then exit. Outside Kubernetes the field shall be ignored.

The **Distributed Event Manager Agent** shall also, with configurable regularity, **POST** the equipment state of the 
current computer to the [/metrics API](#submit-host-metrics). It shall start posting at start-up, every 
**CPU_METRIC_INTERVAL** seconds (default **1**) and without optional metrics. A 
[watch_device](#watch-device-command) payload shall change the period to its **interval** (milliseconds) and the set 
of metrics to its `metrics` parameter. For example, `metrics:cpu_state.cpu,net_state` will only collect CPU load and 
network state. A [stop_watch](#stop-watch-command) payload shall stop posting until the next 
[watch_device](#watch-device-command) payload.

Let's document how the CPU load command shall be implemented.

#### Cpu load implementation

**cpu_load** **time**:*duration* **load**:*load-value* **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **cores**:*number-of-cores* \[
**comment**:"*any optional human-readable comment*"
**mode**:*stress-mode*
**random_seed**:*random-seed*
**load_min**:*load-min*
**load_max**:*load-max*
**load_step**:*load-step*
**time_step**:*time-step*
\]

where *duration* expected to be suffixed with time-unit: **s** for seconds, **m** for minutes, **h** for hours, or **d** for days;
*load-value* --- stress degree in percents;
*src_device_type* --- type of the device that shall be stressed;
*src_device_name* --- name of the device that shall be stressed;
*number-of-cores* --- number of CPU cores that shall be used in the stress;
**comment** can be useful to attach some descriptive text to the experiment action;

#### Dynamic-load options

*stress-mode* is an optional string that can be either **stat** for static (default), **rand** for random, **inc** for increasing or **dec** for decreasing stress mode;

*random-seed* is an optional integer value that can be used only in **rand** **mode** and shall allow reproducing the same random load from one experiment to another;

*load-min* is an optional integer minimal value of the load (defaults to zero), so that **inc** **mode** shall start from that value, **rand** **mode** shall not go below that value, **dec** **mode** shall decrease load until that value;

*load-max* is an optional integer maximal value of the load (defaults to one hundred), so that **dec** **mode** shall start from that value, **rand** **mode** shall not go above that value, **inc** **mode** shall increase load until that value;

*load-step* is an optional integer value (defaults to 1) that shall be added in the **inc** **mode** or subtracted in the **dec** **mode** on every iteration;

*time-step* is an optional integer value (defaults to 1) that represents the duration of every iteration; the time-unit is equal to that used in the *duration* argument.

The mapping between this plain text representation to json shall be done as described [here](#command-translator-output-payload).

#### Behavior

The load modes behavior shall be implemented as declared [here](#dynamic-load-options) and documented below.

##### Static load mode

In the default, **mode**:**stat**, the specified number of CPU **cores** shall be stressed the given *duration* of **time** with the specified in percents, **load** intensity. If the number of **cores** equals zero (**0**), it means that all CPU cores shall be stressed. 

The stress shall be executed as a single uninterruptible operation. Every stressed core shall be kept busy for the 
**load** percentage of the time (`stress-ng --cpu-load`). The stressor does not take the load already present on the core 
into account: other load on the core comes on top of the requested **load**.

The stress action shall extract the parent *experiment* span context from the **experiment_context** field and if it is there, then it shall submit the action span to the **OTLP Collector** as a child span.
The host running the **OTLP Collector** shall be resolved from the [**env**](#env) file like [here](#experiment-dispatcher-start-action).
When the **SPAN_SERVICE_TYPE** environment variable is **kafka**, the span shall also be posted to the 
[Save Span](#save-span) endpoint of the **API**.

##### Random load mode

In the **mode**:**rand**, the stress shall be divided into $N$ intervals of **time_step** time units long each. The time unit shall be the same as it was specified in the **time** parameter:

$N = \Big\lfloor{\frac {\bold{time}} {\bold{time\_step}}}\Big\rfloor$.

The CPU **cores** shall be stressed, on every interval $t$, with intensity, computed using the following formula:

$\Lambda(t)=load(t-1) + randint[-\bold{load\_step}, +\bold{load\_step}]$,

$load(t)=
 \begin{cases} 
    \Lambda(t), & \text{if }\bold{load\_min} \le \Lambda(t) \le \bold{load\_max}, \\
    \bold{load\_min}, & \text{if } \Lambda(t) < \bold{load\_min}, \\
    \bold{load\_max}, & \text{if } \Lambda(t) > \bold{load\_max}, \\
 \end{cases}$

$1 <= t <= N$,

where $load(t)$ is the load intensity in percents that shall be applied in the $t$-th interval; the initial intensity of $load(0)$ is specified in the **load** parameter; $randint[a, b]$ is a uniformly distributed random integer in range $[a, b]$, including both end points. 

The random number generator shall be optionally initialized with **random_seed** value before generating the numbers. It shall facilitate reproducing the same experiment in future.

The stress action in the **rand** mode shall submit the action span to the **OTLP Collector** as a child span of the parent *experiment* span context carried by the **experiment_context** field the same way as the [**stat** mode](#static-load-mode) shall do.


##### Increasing load mode

In the **mode**:**inc**, the stress shall also be divided into $N$ intervals of **time_step** time units long each, in the same way as in the [random mode](#random-load-mode).

The CPU **cores** shall be stressed with intensity starting from **load_min** and shall be increased on every next interval by **load_step**, but shall not exceed the **load_max**:

$\Lambda(t)=\bold{load\_min}+\bold{load\_step}\cdot(t-1)$,

$load(t)=
 \begin{cases} 
    \Lambda(t), & \text{if }\bold{load\_min} \le \Lambda(t) \le \bold{load\_max}, \\
    \bold{load\_max}, & \text{if } \Lambda(t) > \bold{load\_max}, \\
 \end{cases}$

$1 <= t <= N$,

where $load(t)$ is the load intensity in percents that shall be applied in the $t$-th interval.

The value of **load** parameter is ignored in this mode, because **load_min** and **load_max** fully determine the applied load.

Every interval of the **inc** mode shall be submitted to the **OTLP Collector** as a child span of the parent *experiment* span individually.


##### Decreasing load mode

In the **mode**:**dec**, the stress shall also be divided into $N$ intervals of **time_step** time units long each, in the same way as in the [random mode](#random-load-mode).

The CPU **cores** shall be stressed with intensity starting from **load_max** and shall be decreased on every next interval by **load_step**, but shall not go below the **load_min**
(currently, when **load_max** is not given, the load starts at 50 instead of 100: #130):

$\Lambda(t)=\bold{load\_max}-\bold{load\_step}\cdot(t-1)$,

$load(t)=
 \begin{cases} 
    \Lambda(t), & \text{if }\bold{load\_min} \le \Lambda(t) \le \bold{load\_max}, \\
    \bold{load\_min}, & \text{if } \Lambda(t) < \bold{load\_min}, \\
 \end{cases}$

$1 <= t <= N$,

where $load(t)$ is the load intensity in percents that shall be applied in the $t$-th interval.

The value of **load** parameter is ignored in this mode, because only **load_min** and **load_max** play role in the applied load calculation.

Every interval of the **dec** mode shall be submitted to the **OTLP Collector** as a child span of the parent *experiment* span individually.


## 6. Network Event Manager Agent

### Network Event Manager Agent functional requirements

The **Network Event Manager Agent** shall expose an endpoint accepting a json payload equivalent to [Network load command](#network-load-command) 
and a separate TCP port for incoming traffic from the peer **Network Event Manager Agent** instances. 

It shall listen on the port given by the **NETWORK_EVENT_MANAGER_PORT** environment variable (default **8887**) and 
[register itself](#inter-component-communication) with **"component_type": "network_event_manager"**. For incoming 
traffic it shall run an [iperf3](https://iperf.fr/) server on port **5201** (TCP and UDP).

It shall expose the following http endpoints:

| Method | Path | Body | Action |
|---|---|---|---|
| POST | /event/network/load | [network_load](#network-load-command) payload | send traffic to the destination, see below |
| POST | /event/stop_network_load | [stop_network_load](#stop-network-load-command) payload | stop every load the agent has started |
| POST | /event/network/bandwidth | [network_bandwidth](#network-bandwidth-command) payload | limit the bandwidth of an interface, see below |
| POST | /experiment | [Experiment Configuration file](#experiment-configuration-file) | schedule the commands addressed to this device, see [Experiment Dispatcher](#experiment-dispatcher-start-action) |
| DELETE | /experiment | — | cancel the scheduled commands and stop every running load |
| GET | /health | — | return `{"version": ...}` like the [API](#health-api) |

[Synopsis](#synopsis):

**network_load** **time**:*duration* **load**:*load-value* **src_device_type**:*src_device_type* **src_device_name**:*src_device_name* **dst_device_type**:*dst_device_type* **dst_device_name**:*dst_device_name* \[
**comment**:"*any optional human-readable comment*"
**mode**:*stress-mode*
**random_seed**:*random-seed*
**load_min**:*load-min*
**load_max**:*load-max*
**load_step**:*load-step*
**time_step**:*time-step*
\]

where *duration* means the same as in the [**Cpu load command**](#cpu-load-implementation).

*load-value* --- stress bitrate in megabits per second; if the *load-value* equals zero, it means that there is no limit and the stress shall use all available interface bandwidth;

*src_device_type*, *src_device_name* and *dst_device_type*, *dst_device_name* mean the sender (source) and receiver (destination) devices, respectively, and the specified amount of network traffic shall flow from the *source* to the *destination* during the *duration* specified by the **time** parameter; the IP addresses of these source and destination devices shall be resolved from the [**Scenario Configuration File**](#scenario-configuration-file).

The mapping between this plain text representation to json shall be done as described [here](#command-translator-output-payload).

The **Network Event Manager Agent** instance shall be able to generate the requested bitrate of traffic towards any other peer instance of **Network Event Manager Agent**. So that, obviously, it shall simultaneously be able to receive that traffic from any other peer instance.  

Parameters **comment**, **mode**, **random_seed**, **load_min**, **load_max**, **load_step** and **time_step** have the same meaning and purpose as in [Cpu load command](#cpu-load-implementation).

The dynamic load behavior shall be implemented as described in the [Cpu load command](#cpu-load-implementation).

The traffic shall be generated with `iperf3 -c <destination host> [-u] -b <load>M -t <duration in seconds>`, one 
command per interval of the [dynamic load modes](#dynamic-load-options); **-u** is added when **udp** is **True**. 
The destination host is the one the **API** has added to the payload (see the 
[Network load command](#network-load-command)). The *duration* shall be converted to seconds with all the time units 
of the [Cpu load command](#cpu-load-implementation) (currently **d** is converted to 0 seconds: #131). A **network_load** 
without a destination shall be rejected (currently the agent tries to run a script that no longer exists: #139).

The stress action shall extract the parent *experiment* span context from the **experiment_context** field and submit the action span to the **OTLP Collector** as a child span.
The host running the **OTLP Collector** shall be resolved from the [**env**](#env) file like [here](#experiment-dispatcher-start-action).
When the **SPAN_SERVICE_TYPE** environment variable is **kafka**, the span shall also be posted to the 
[Save Span](#save-span) endpoint of the **API**.

The [network_bandwidth](#network-bandwidth-command) command is meant for routers emulated with 
[containerlab](https://containerlab.dev/), so the agent that receives it shall run on the containerlab host. It 
shall limit the *interface* of the containerlab node **clab-testnetwork-**\<*src_device_name*\> to *bandwidth* 
megabits per second with `containerlab tools netem set ... --rate <bandwidth·1024>` (kilobits per second), wait 
*duration* and then remove the limit. The *interface* is required for this command; without it the command shall be 
rejected (currently the text `None` is passed to containerlab: #139). The API can only route this command when the agent's paths in the 
[**Scenario Configuration File**](#scenario-configuration-file) contain it (currently the default paths of a 
registering agent do not: #133).


## 7. Agentless (ssh) Manager

### Agentless (ssh) Manager functional requirements

The **Agentless (ssh) Manager** shall run an ssh daemon. This daemon shall listen on the configurable port and allow executing *ssh* commands under a configurable user using a secret private ssh key coupled to the public ssh key exposed by the [**API**](#get-ssh-public-key-api). The ssh daemon port and username shall match the ones declared in the [**Scenario Configuration file**](#scenario-configuration-file). The secret private key shall be stored among the [**Configuration Files**](#configuration-files).

The reference deployment, `src/main/agent-less/docker-compose.yaml` (started by `src/main/agent-less/deploy.sh`), runs 
the `lscr.io/linuxserver/openssh-server` image. It fixes the port to **2222** and the user to **user** (with sudo 
rights), and downloads the public key from **http://API_HOST:API_PORT/static/ecdsa.pub** when the container starts. A 
device that uses it shall therefore declare **"ssh_port": 2222** and **"ssh_user": "user"** in the 
[**Scenario Configuration file**](#scenario-configuration-file); to use another port or user, change the compose file.


## 8. API

The API is the central component for interacting with the SeQaM platform. It provides endpoints for managing experiments, collecting metrics, and controlling devices. It also includes a WebSocket interface for real-time communication with components like the Web Frontend Console and the Small Benchmarking Client.

The API is a FastAPI application (`api/src/edpapi_fh_dortmund_project_emulate/app.py`). All JSON responses are 
serialized with `orjson`. Timestamps called `start_time` / `end_time` in query parameters are Unix timestamps in 
**milliseconds** unless stated otherwise; `from_time` / `to_time` are ISO 8601 date-times.

### API Functional Requirements

---

#### Errors

Request validation errors (a missing required parameter, a value of the wrong type, a body that does not match its 
model) shall be answered with http **422** and FastAPI's standard `{"detail": [...]}` body.

An unhandled error in an endpoint (including an explicit http 500) shall also be answered with http **422**, with the 
body

```json
{"code": 422, "msg": "<exception message>", "detail": ["<traceback line>", "..."]}
```

Endpoints that report other failure codes say so in their own section.

---

#### Health API

| Method | URL     |
|--------|---------|
| GET    | /health |

This API shall respond on http **GET** requests with http **200 OK** and a `HealthStatus` JSON object carrying the 
component's version, e.g. `{"version": "v1.21.15-20261211-uat"}`. It shall be useful for health-checks.

---

#### Web Pages and API Documentation

| Method | URL             | Description |
|--------|-----------------|-------------|
| GET    | /               | The [**Web Frontend Console**](#4-web-frontend-console) page (`static/index.html`). |
| GET    | /specifications | An HTML page describing the command vocabulary for end users (`static/specifications.html`). |
| GET    | /docs           | Swagger UI for the API's OpenAPI schema (`/openapi.json`). Not listed in the schema itself. |

Both HTML pages are Jinja2 templates rendered with the API's environment variables as context. Every file below the 
static root (`SEQAM_HTTP_STATIC_ROOT`, default: the package's `static` directory) is served under `/static/`.

---

#### WebSocket Console

| Method    | URL          |
|-----------|--------------|
| WebSocket | /console/ws  |

This endpoint manages persistent WebSocket connections for real-time, bidirectional communication. It is used by the **Web Frontend Console** to receive status updates and by components like the **Small Benchmarking Client** to register and exchange data with the API.

The first message of every connection shall be a [**Hello**](#hello-message) message. A connection with 
**"component_type": "chat"** is a [**Web Frontend Console**](#4-web-frontend-console) session: every text frame it 
sends shall be handled by the [**Command Translator**](#1-command-translator), and it shall receive every 
[console message](#console-message) published on any [**API**](#8-api) instance.

---

#### Broadcast to all Web Frontend Console sessions API

| Method | URL      |
|--------|----------|
| POST   | /console |

Accepts a [console message](#console-message) json body and shall deliver it to all open 
[**Web Frontend Console**](#4-web-frontend-console) sessions of all [**API**](#8-api) instances. The response body 
is `null`.

---

#### Get SSH Public Key API

| Method | URL               |
|--------|-------------------|
| GET    | /static/ecdsa.pub |

Returns the public part of the ssh key pair of the [**Configuration Files**](#configuration-files). The 
[**Agentless (ssh) Manager**](#7-agentless-ssh-manager) shall authorize this key.

---

### Application and Span Endpoints

These endpoints interact with the underlying trace data storage (e.g., Signoz) to retrieve information about instrumented applications and their execution spans.

---

#### Get Applications

| Method | URL   |
|--------|-------|
| GET    | /apps |

Shall return a list of application (service) names that are instrumented and have sent trace data.

##### Response (200)
```json
[
  "customer",
  "driver",
  "frontend",
  "mysql",
  "redis",
  "route",
  "experiment_dispatcher_fh_dortmund_project_emulate"
]
```

---

#### Get Span Names for an Application

| Method | URL                      |
|--------|--------------------------|
| GET    | /apps/{app_name}/spans   |

Shall return a list of unique span names for a given application.

##### Parameters
| Name       | In    | Description                               | Required |
|------------|-------|-------------------------------------------|----------|
| app_name   | path  | The name of the application.              | Required |
| length     | query | Optional: Maximum number of names to return. | Optional |
| start_time | query | Optional: Unix timestamp (ms) to start search from. | Optional |
| duration   | query | Optional: Duration (ms) to search within. | Optional |

##### Response (200)
A JSON array of strings, where each string is a span name.

---

#### Save Span

| Method | URL    |
|--------|--------|
| POST   | /spans |

Shall store one `Span` object (the request body) in the span storage and return it unchanged. It lets components 
that are not instrumented with OpenTelemetry record spans, e.g. the spans of executed commands.

---

#### Get Spans by Name

| Method | URL                             |
|--------|---------------------------------|
| GET    | /apps/{app_name}/spans/{span_name} |

Shall return a list of span objects for a given application and span name, with optional time-based filtering.

##### Parameters
| Name       | In    | Description                               | Required |
|------------|-------|-------------------------------------------|----------|
| app_name   | path  | The name of the application.              | Required |
| span_name  | path  | The name of the spans to retrieve.        | Required |
| length     | query | Optional: Maximum number of spans to return. | Optional |
| start_time | query | Optional: Unix timestamp (ms) to start search from. | Optional |
| duration   | query | Optional: Duration (ms) to search within. | Optional |

##### Response (200)
A JSON array of `Span` objects.

---

#### Get Child Spans

| Method | URL                                          |
|--------|----------------------------------------------|
| GET    | /apps/{app_name}/spans/{trace_id}/{span_id}/children |

Shall return the direct child spans of a given parent span, identified by its trace and span ID.

##### Parameters
| Name      | In   | Description                     | Required |
|-----------|------|---------------------------------|----------|
| app_name  | path | The name of the application.    | Required |
| trace_id  | path | The trace ID of the parent span. | Required |
| span_id   | path | The span ID of the parent span.  | Required |

##### Response (200)
A JSON array of `Span` objects.

---

### Experiment and Observation Endpoints

These endpoints provide data and visualizations related to experiments defined in the `ExperimentConfig.json` and general time-based observations.

---

#### Get Experiments

| Method | URL          |
|--------|--------------|
| GET    | /experiments |

Shall return a list of all experiment names that have been executed.

##### Response (200)
A JSON array of strings, where each string is an experiment name.
```json
[
  "Gradually increasing CPU and static network loads-20.11.2024T11:00:00",
  "Gradually increasing CPU and static network loads-20.11.2024T09:02:38"
]
```

---

#### Get Experiment Details by Name

| Method | URL                 |
|--------|---------------------|
| GET    | /experiments/{name} |

Shall return the list of command spans (actions) that were executed as part of a specific experiment.

##### Parameters
| Name | In   | Description                               | Required |
|------|------|-------------------------------------------|----------|
| name | path | The name of the experiment to retrieve.   | Required |

##### Response (200)
A JSON array of `Span` objects, where each span represents an executed command from the experiment plan.

---

#### Get Experiment Statistics

| Method | URL                               |
|--------|-----------------------------------|
| GET    | /experiments/{exp_name}/apps/{app_name} |

This is a powerful endpoint that analyzes the performance of a specific `app_name` during a given experiment `exp_name`. It identifies overlapping time intervals of the experiment commands and computes statistics for the application's spans within each interval.

##### Parameters
| Name             | In    | Description                               | Required |
|------------------|-------|-------------------------------------------|----------|
| exp_name         | path  | The name of the experiment.               | Required |
| app_name         | path  | The name of the application to analyze.   | Required |
| extra_statistics | query | If true, computes advanced statistics (median, percentiles). Default **false**. | Optional |
| raw_data         | query | If true, includes the raw span data in the response. Default **false**. | Optional |
| all              | query | If true, returns statistics for the entire experiment duration as a single interval, ignoring individual commands. Default **false**. | Optional |
| nanos            | query | If true, all time durations are returned in nanoseconds instead of milliseconds. Default **false**. | Optional |
| include          | query | Comma-separated list of additional data to include; see below. Default: empty, which includes everything. | Optional |
| minimal_segment_duration | query | Intervals shorter than this many milliseconds are dropped. Default **1000.0**. Ignored with `all`. | Optional |

`include` accepts any of `metrics`, `router_metrics`, `net_spy_metrics`, `energy_consumption`, `clock_drifts`, 
`five_g_ue_status`, `five_g_ue_rtt`, `wifi_metrics` and `mqtt_messages`. If it is empty, all of them are included.

##### Response (200)
A JSON array of `ExperimentStatistics` objects, each representing a unique time interval with a specific combination 
of active commands. With `all=true`, a JSON array of `SpanStatistics` objects (one per span name) instead.

---

#### Export Experiment as CSV

| Method | URL                                         |
|--------|---------------------------------------------|
| GET    | /experiments/{exp_name}/apps/{app_name}/csv |

Shall export one row per span named `span_name` of `app_name` during the experiment, joined with the nearest 5G UE 
status and the nearest GPS-carrying host metrics sample. The response is `text/csv` with the header

```
provider,	Time,	Size,	RTT,	RSRP,	RSRQ,	SINR,	Latitude,	Longitude,	Speed
```

A span for which no UE status lies within `minimal_segment_duration` is skipped.

##### Parameters
| Name                     | In    | Description                                                         | Required |
|--------------------------|-------|---------------------------------------------------------------------|----------|
| exp_name                 | path  | The name of the experiment.                                         | Required |
| app_name                 | path  | The name of the application.                                        | Required |
| span_name                | query | The span to export. Default **e2e-latency**.                        | Optional |
| minimal_segment_duration | query | Maximal distance in ms between a span and the UE status / metrics sample it is joined with; also the minimal experiment interval length. Default **1000.0**. | Optional |

---

#### Get Observation Statistics

| Method | URL                          |
|--------|------------------------------|
| GET    | /observations/apps/{app_name} |

Similar to the experiment statistics endpoint, but analyzes application performance over an arbitrary time range instead of a structured experiment.

##### Parameters
| Name             | In    | Description                               | Required |
|------------------|-------|-------------------------------------------|----------|
| app_name         | path  | The name of the application to analyze.   | Required |
| from_time        | query | Optional: Start of the time range (ISO 8601 format). Defaults to 15 minutes before `to_time`. | Optional |
| to_time          | query | Optional: End of the time range (ISO 8601 format). Defaults to now. | Optional |
| extra_statistics | query | If true, computes advanced statistics. Default **false**. | Optional |
| raw_data         | query | If true, includes the raw span data. Default **false**. | Optional |
| nanos            | query | If true, all time durations are returned in nanoseconds. Default **false**. | Optional |
| include          | query | Comma-separated list of additional data to include, as for [Get Experiment Statistics](#get-experiment-statistics). | Optional |

##### Response (200)
A JSON array containing a single `ExperimentStatistics` object representing the specified time range.

---

### Plotting Endpoints

These endpoints generate and return PNG images visualizing experiment and observation data.

---

#### Plot Experiment Statistics

| Method | URL                                       |
|--------|-------------------------------------------|
| GET    | /experiment-plots/{exp_name}/apps/{app_name} |

Shall generate and return a PNG plot visualizing the performance of an application during an experiment. The plot 
correlates the latency/jitter of the span `span_name` with the CPU load of `cpu_device` and the network load of 
`net_device`. The statistics are computed with `extra_statistics`, `raw_data` and `include=metrics`.

##### Parameters
| Name               | In    | Description                                                                 | Required |
|--------------------|-------|-----------------------------------------------------------------------------|----------|
| exp_name           | path  | The name of the experiment.                                                 | Required |
| app_name           | path  | The name of the application.                                                | Required |
| cpu_device         | query | Device (`<name>.<type>`) whose CPU load is plotted. Default **app-server.server**. | Optional |
| net_device         | query | Device whose network load is plotted. Default **app-server.server**.        | Optional |
| nic                | query | Network interface of `net_device`. Default **ens18**.                       | Optional |
| net_direction      | query | `sent` or `received`. Default **sent**.                                     | Optional |
| span_name          | query | The span whose latency is plotted. Default **e2e-latency**.                 | Optional |
| latency_log        | query | If true, the latency axis is logarithmic. Default **false**.                | Optional |
| jitter_window      | query | Number of consecutive spans the jitter is computed over. Default **5**.     | Optional |
| statistics_measure | query | Which statistic of each interval is plotted: `mean`, `std`, `min`, `25%`, `50%`, `75%` or `max`. Default **mean**. | Optional |

##### Response (200)
A PNG image (`image/png`).

---

#### Plot Observation Statistics

| Method | URL                              |
|--------|----------------------------------|
| GET    | /observation-plots/apps/{app_name} |

Shall generate and return a PNG plot for an arbitrary observation time window, similar to the experiment plot.

##### Parameters
| Name               | In    | Description                                                         | Required |
|--------------------|-------|---------------------------------------------------------------------|----------|
| app_name           | path  | The name of the application.                                        | Required |
| from_time          | query | Start of the time range (ISO 8601). Defaults to 15 minutes before `to_time`. | Optional |
| to_time            | query | End of the time range (ISO 8601). Defaults to now.                  | Optional |
| cpu_device         | query | As for [Plot Experiment Statistics](#plot-experiment-statistics).   | Optional |
| net_device         | query | As above.                                                           | Optional |
| nic                | query | As above.                                                           | Optional |
| net_direction      | query | As above.                                                           | Optional |
| span_name          | query | As above.                                                           | Optional |
| latency_log        | query | As above.                                                           | Optional |
| jitter_window      | query | As above.                                                           | Optional |
| statistics_measure | query | As above.                                                           | Optional |

##### Response (200)
A PNG image (`image/png`).

---

#### Plot Experiment Energy Consumption

| Method | URL                                           |
|--------|-----------------------------------------------|
| GET    | /experiment-energy-plots/{exp_name}/apps/{app_name} |

Shall generate and return a PNG plot correlating application activity during an experiment with CPU usage and energy consumption metrics.

##### Parameters
| Name       | In    | Description                                                              | Required |
|------------|-------|--------------------------------------------------------------------------|----------|
| exp_name   | path  | The name of the experiment.                                              | Required |
| app_name   | path  | The name of the application.                                             | Required |
| cpu_device | query | Device whose CPU usage is plotted. Default **energy_consumer.server**.   | Optional |

##### Response (200)
A PNG image (`image/png`).

---

### Device, Metric, and Watcher Endpoints

These endpoints are for submitting and retrieving device metrics and managing metric collection tasks (watchers).

---

#### Get All Devices

| Method | URL                       | Description |
|--------|---------------------------|-------------|
| GET    | /devices                  | All device names. |
| GET    | /servers                  | **Deprecated**: same as `/devices`. |
| GET    | /apps/{app_name}/servers  | **Deprecated**: device names for one application. |

Shall return a list of all device names registered in the system.

##### Parameters
| Name     | In   | Description                                          | Required |
|----------|------|------------------------------------------------------|----------|
| app_name | path | The application (only `/apps/{app_name}/servers`).   | Required |

##### Response (200)
A JSON array of strings.

---

#### Submit Host Metrics

| Method | URL       |
|--------|-----------|
| POST   | /metrics  |

Endpoint for agents (like the **Distributed Event Manager Agent**) to submit system state metrics.

##### Request Body
A `SystemState` JSON object containing metrics for CPU, RAM, network, etc. If the `host` field is not provided, the API uses the client's IP address to resolve the device name.

##### Response (200)
The `SystemState` object as it was stored.

---

#### Get Host Metrics

| Method | URL       |
|--------|-----------|
| GET    | /metrics  |

Retrieves the last recorded metrics for one or all hosts.

##### Parameters
| Name  | In    | Description                               | Required |
|-------|-------|-------------------------------------------|----------|
| host  | query | Optional: The name of the host to query. If omitted, returns metrics for all hosts. | Optional |
| limit | query | The maximum number of records to return per host. Defaults to 1. | Optional |

##### Response (200)
A JSON array of `SystemState` objects.

---

#### Get System Metrics Scores

| Method | URL                              |
|--------|----------------------------------|
| GET    | /overall-system-metrics-benchmark |

Shall take the latest `SystemState` of every host and compute the node and cluster scores described in 
[Score calculation](#score-calculation-for-selecting-server-using-benchmark-latency-and-system-metrics).

##### Response (200)
An `OverallSystemMetricsBenchmark` object:

| Field          | Description                                                                          |
|----------------|--------------------------------------------------------------------------------------|
| raw            | Per node: `node_name`, `cluster_id` and the raw `util`, `pressure`, `steal`, `cores`, `pods`. |
| normalized     | The same per node, normalized.                                                       |
| node_scores    | Per node: `node_name`, `cluster_id`, `score`.                                        |
| cluster_scores | Per cluster: `cluster_id`, `score`.                                                  |

---

#### Get CPU/RAM Usage

| Method | URL                                |
|--------|------------------------------------|
| GET    | /servers/{server_name}/metrics/cpu |
| GET    | /servers/{server_name}/metrics/ram |

Shall return the CPU usage (a `Cpu` object) or the RAM usage (a `Ram` object) of a server, computed from its two 
`SystemState` samples that lie `duration` milliseconds apart, ending with the latest one.

##### Parameters
| Name        | In    | Description                                    | Required |
|-------------|-------|------------------------------------------------|----------|
| server_name | path  | The name of the server device.                 | Required |
| duration    | query | The window in milliseconds. Default **500**.   | Optional |

---

#### Get CPU/RAM Time Series

| Method | URL                                      |
|--------|------------------------------------------|
| GET    | /servers/{server_name}/metrics/cpu/series |
| GET    | /servers/{server_name}/metrics/ram/series |

Shall return a time series of CPU or RAM metrics for a given server within a specified time window.

##### Parameters
| Name        | In   | Description                     | Required |
|-------------|------|---------------------------------|----------|
| server_name | path | The name of the server device.  | Required |
| start_time  | query| The start of the time range (Unix timestamp, ms). | Required |
| end_time    | query| The end of the time range (Unix timestamp, ms). | Required |

##### Response (200)
A JSON array of `Cpu` or `Ram` metric objects.

---

#### Manage Watchers

| Method  | URL                             | Description                     |
|---------|---------------------------------|---------------------------------|
| POST    | /watch                          | Creates a new metric watcher on a device. |
| GET     | /{device_type}s/watch/{name}    | Retrieves the configuration of an active watcher. |
| DELETE  | /{device_type}s/watch/{name}    | Stops and deletes a watcher.    |

Watchers are tasks that periodically collect metrics from a passive device (see 
[watch_device](#2-event-orchestrator)). The `POST` request takes a `WatchDeviceEvent` payload specifying the target 
device, collection interval, and which metrics to collect; an existing watcher on the same device is cancelled first. 
It returns the payload.

`GET` returns the stored `WatchDeviceEvent` of the device's watcher, `DELETE` stops the watcher (as 
[stop_watch](#2-event-orchestrator) does) and returns its `WatchDeviceEvent`. Both return `null` if the device has 
no watcher.

##### Parameters
| Name        | In   | Description                                                                          | Required |
|-------------|------|--------------------------------------------------------------------------------------|----------|
| device_type | path | A device type: `ue`, `server`, `router`, `5g_ue`, `wifi_ue`, `energy_meter`, `benchmark_client` or `mqtt_broker`. The URL appends an `s`, e.g. `/routers/watch/r1`. | Required |
| name        | path | The device name.                                                                     | Required |

---

### Router and Network Endpoints

Endpoints for interacting with network devices, including routers and network spies.

---

#### Get Router Metrics

| Method | URL                     |
|--------|-------------------------|
| GET    | /routers/{host}/metrics |

Shall retrieve a snapshot of metrics from a router device via SNMP.

##### Parameters
| Name       | In    | Description                               | Required |
|------------|-------|-------------------------------------------|----------|
| host       | path  | The hostname or IP of the router.         | Required |
| save_to_db | query | If true, the retrieved metrics are stored in the database. Default **false**. | Optional |
| from_cache | query | If true, returns the last cached value instead of querying the device. Default **false**. | Optional |

##### Response (200)
A `RouterMetrics` JSON object, or `null` if no metrics are available.

---

#### Get Router Load

| Method | URL                       |
|--------|---------------------------|
| GET    | /routers/{router_name}/load |

Shall retrieve a time series of load data (bytes) for a specific router and network interface (NIC).

##### Parameters
| Name        | In    | Description                                      | Required |
|-------------|-------|--------------------------------------------------|----------|
| router_name | path  | The router's device name.                        | Required |
| nic         | query | Only this network interface.                     | Optional |
| limit       | query | The maximum number of records. Default **10**.   | Optional |
| start_time  | query | Start of the time range (Unix timestamp, ms).    | Optional |
| end_time    | query | End of the time range (Unix timestamp, ms).      | Optional |

##### Response (200)
A JSON array of `RouterLoad` objects (`host`, `time`, `nic`, `bytes_sent`, `bytes_recv`, `cum_bytes_sent`, 
`cum_bytes_recv`, `time_diff`).

---

#### Manage Router Emulator Config

| Method | URL                                 |
|--------|-------------------------------------|
| GET    | /routers/{router_name}/emulator-config |
| PUT    | /routers/{router_name}/emulator-config |

Shall get or replace the configuration of the SNMP router emulator, which answers SNMP queries for a router with 
synthetic traffic counters. The `PUT` request body is a dictionary where keys are interface names (e.g. `eth0`) and 
values are `EmulatedInterfaceConfig` objects; both methods return that dictionary, or `null` if the router is not 
known to the API.

| Field                 | Description                                                         | Default        |
|-----------------------|---------------------------------------------------------------------|----------------|
| bytes_sent_per_second | Rate at which the emulated sent-bytes counter grows.               | **100**        |
| bytes_recv_per_second | Rate at which the emulated received-bytes counter grows.           | **10**         |
| bandwidth             | Reported interface speed (`ifSpeed`) in bit/s.                      | **1000000000** |

##### Parameters
| Name        | In   | Description                | Required |
|-------------|------|----------------------------|----------|
| router_name | path | The router's device name.  | Required |

---

#### Get Net Spy Data

| Method | URL              |
|--------|------------------|
| GET    | /net-spy         |
| GET    | /net-spy/{name}  |

The `GET /net-spy` endpoint shall return a list of all registered network spy names. The `GET /net-spy/{name}` 
endpoint shall retrieve a time series of `NetSpyMetrics` from a specific spy.

##### Parameters
| Name       | In    | Description                                                                 | Required |
|------------|-------|-----------------------------------------------------------------------------|----------|
| name       | path  | The spy's name.                                                             | Required |
| start_time | query | Start of the time range (Unix timestamp, ms).                               | Optional |
| end_time   | query | End of the time range (Unix timestamp, ms).                                 | Optional |
| limit      | query | The maximum number of records. Default **10**.                              | Optional |
| cached     | query | If true, returns only the latest sample from the cache (a list of zero or one). Default **false**. | Optional |

---

#### Get Network Metrics

| Method | URL              |
|--------|------------------|
| GET    | /network-metrics |

Shall combine the latest WiFi signal strength, 5G signal quality and benchmark network latency into one 
`NetworkMetricsResponse`:

```json
{
  "metadata": {"window_samples": 1, "benchmark_data_sent_b": 1000},
  "payload": {
    "nic_metrics": [
      {"nic_id": "wlan0", "values": [{"ts": 1733900000000, "rssi": -52}]},
      {"nic_id": "5G", "values": [{"ts": 1733900000000, "rsrp": -95.0, "rsrq": -11.0, "snr": 12.0}]}
    ],
    "network_latency": [
      {"ts": 1733900000000, "network_time_sec": 0.012, "worker_node_host": "10.0.0.5",
       "client_host": "10.0.0.20", "client_name": "client1"}
    ]
  }
}
```

`ts` values are Unix timestamps in ms. `rssi` is `null` when the WiFi interface is not connected or reports an error. 
The `5G` entry is present only when `five_g_device_name` is given and has samples. `network_latency` holds every 
stored benchmark, sorted by `ts`; `benchmark_data_sent_b` is the data size requested by the first of them.

##### Parameters
| Name               | In    | Description                                                         | Required |
|--------------------|-------|---------------------------------------------------------------------|----------|
| wifi_device_name   | query | The WiFi UE. Default: empty, which means all WiFi UEs.              | Optional |
| five_g_device_name | query | The 5G UE. If omitted, no 5G entry is returned.                     | Optional |
| window_size        | query | The number of latest samples per WiFi and 5G device. Default **1**. | Optional |

---

### Energy Endpoints

Endpoints for retrieving energy consumption data.

---

#### Get Energy Data

| Method | URL      |
|--------|----------|
| GET    | /energy  |

Shall retrieve the latest snapshot of energy data from the power measurement device (e.g., GUDE Expert Power Control). Can use mocked data for testing.

##### Parameters
| Name | In    | Description                               | Required |
|------|-------|-------------------------------------------|----------|
| mock | query | If true, returns mock data instead of querying the real device. Default **false**. | Optional |

##### Response (200)
An `EnergyData` JSON object.

##### Response (503)
The power measurement device could not be read.

---

#### Get Key Energy Consumption Values

| Method | URL                            |
|--------|--------------------------------|
| GET    | /key-energy-consumption-values |

Shall retrieve the latest energy data and parse it into a `KeyEnergyConsumptionValues` object, which provides a more structured view of the power consumption of key components.

##### Parameters
| Name | In    | Description                                   | Required |
|------|-------|-----------------------------------------------|----------|
| mock | query | As for `/energy`. Default **false**.          | Optional |

If the device cannot be read, the response is http **503** as for `/energy`. If the key values cannot be extracted 
from the sensor values, the error is reported as described in [Errors](#errors).

---

#### Get Energy Records

| Method | URL               |
|--------|-------------------|
| GET    | /energy/records   |

Shall retrieve a time series of stored energy consumption records (`KeyEnergyConsumptionValues`) from the database.

##### Parameters
| Name        | In    | Description                                      | Required |
|-------------|-------|--------------------------------------------------|----------|
| device_name | query | Only records of this energy meter.               | Optional |
| start_time  | query | Start of the time range (Unix timestamp, ms).    | Optional |
| end_time    | query | End of the time range (Unix timestamp, ms).      | Optional |
| limit       | query | The maximum number of records. Default **100**.  | Optional |

---

### 5G Modem Endpoints

Endpoints for monitoring 5G modems and associated User Equipment (UE).

---

#### Get 5G Modem Status

| Method | URL              |
|--------|------------------|
| GET    | /5g-modems       |
| GET    | /5g-modems/teltonika |

Shall retrieve the current status from connected 5G modems.

`GET /5g-modems` takes a `WatchDeviceEvent` as its JSON **request body** and fetches the status of the 5G UE it 
names once, with the same fetcher a [watch_device](#2-event-orchestrator) watcher would use. It returns a 
`ParsedUeStatus` object. Note that many HTTP clients (browsers among them) cannot send a body with a GET request.

`GET /5g-modems/teltonika` queries a Teltonika-brand modem via its specific API and returns a 
`TeltonikaModemResponse` object.

---

#### Get UE Status and RTT

| Method | URL                   |
|--------|-----------------------|
| GET    | /ue_status/{ue_name}  |
| GET    | /ue_rtt/{ue_name}     |

Shall retrieve time series data for the status (`ParsedUeStatus`) or Round-Trip Time (`ParsedUeRtt`) of a specific 
UE, as collected by the **5G Spy**.

##### Parameters
| Name       | In    | Description                                    | Required |
|------------|-------|------------------------------------------------|----------|
| ue_name    | path  | The 5G UE's device name.                       | Required |
| start_time | query | Start of the time range (Unix timestamp, ms).  | Optional |
| end_time   | query | End of the time range (Unix timestamp, ms).    | Optional |
| limit      | query | The maximum number of records.                 | Optional |

---

### Configuration and Event Endpoints

Endpoints for managing system configuration and handling events.

---

#### Get Scenario Configuration

| Method | URL                       |
|--------|---------------------------|
| GET    | /config/ScenarioConfig.json |

Shall return the complete, current `ScenarioConfig.json` object, which defines all registered devices and components in the system.

---

#### Register Component

| Method | URL                       |
|--------|---------------------------|
| POST   | /config/ScenarioConfig.json |

This endpoint is used by components upon startup to register themselves with the platform. The component sends a 
`Hello` message as the request body. If `component_host` is missing, the client's IP address is used. The API adds 
or updates the component's entry in the scenario configuration database and returns the resulting `DeviceConfig`. 
A `Hello` without `device_type` or `device_name` is rejected (see [Errors](#errors)).

---

#### Reset Scenario Configuration

| Method | URL                         |
|--------|-----------------------------|
| DELETE | /config/ScenarioConfig.json |

Shall delete every registered component from the scenario configuration database **and every key of the API's Redis 
cache** (watchers, the experiment configuration, cached benchmark scores, …). Components re-appear when they 
register again. Returns `true` if cache keys were deleted or the cache was already empty.

---

#### Manage Experiment Configuration

| Method | URL                                  |
|--------|--------------------------------------|
| GET    | /config/{source}/ExperimentConfig.json |
| POST   | /config/ExperimentConfig.json        |

Shall get or update the `ExperimentConfig.json` file. The POST request stores the provided JSON body in the cache and 
returns it; if its `execute_immediately` is true, the API also starts the experiment from the cache, as 
`start_module module:experiment_dispatcher` would.

##### Parameters
| Name   | In   | Description                                                                         | Required |
|--------|------|-------------------------------------------------------------------------------------|----------|
| source | path | `file` reads the configuration file of the API, `cache` the configuration last POSTed. | Required |

---

#### Post Event

| Method | URL     |
|--------|---------|
| POST   | /event  |

A central endpoint for receiving and routing events. It accepts a [**Command Translator** output payload](#command-translator-output-payload) and hands it over to the [**Event Orchestrator**](#2-event-orchestrator), which uses the `ScenarioConfig` to determine the target component and forwards the event payload to it. It returns the parsed `Event`.

---

### Caching Endpoints

A simple key-value store for general-purpose caching. Values are JSON objects.

---

#### Manage Cache

| Method | URL           | Description                |
|--------|---------------|----------------------------|
| GET    | /cache/{key}  | Retrieves a value by key; `null` if there is none.  |
| PUT    | /cache/{key}  | Stores the JSON object in the body at a key and returns it.   |
| DELETE | /cache/{key}  | Deletes a key-value pair; returns whether it existed.  |

##### Parameters
| Name | In   | Description    | Required |
|------|------|----------------|----------|
| key  | path | The cache key. | Required |

---

### Benchmarking Endpoints

These endpoints, used by the **Benchmark Service**, manage the collection and analysis of benchmark data.

---

#### Save Benchmarks

| Method | URL          |
|--------|--------------|
| POST   | /benchmarks  |

Endpoint for the **Small Benchmarking Client** to submit its collected benchmark results.

##### Request Body
A JSON array of `Benchmark` objects. The client's IP address is stored with them. The response is the same array.

---

#### Get Benchmarks

| Method | URL                       |
|--------|---------------------------|
| GET    | /benchmarks               |
| GET    | /benchmarks/{client_host} |

`GET /benchmarks` shall retrieve all benchmark data from all clients. `GET /benchmarks/{client_host}` shall retrieve all benchmark data for a specific client host.

##### Parameters
| Name        | In   | Description                         | Required |
|-------------|------|-------------------------------------|----------|
| client_host | path | The client's host (only the second URL). | Required |

---

#### Get Benchmark Clients

| Method | URL                     | Description |
|--------|-------------------------|-------------|
| GET    | /benchmark-clients      | Hostnames of all clients that have submitted benchmark data. |
| GET    | /benchmark-client-names | Component names of the Small Benchmarking Clients currently connected over the [WebSocket](#websocket-console). |

Both return a JSON array of strings.

---

#### Get Optimal Worker Node

| Method | URL                               |
|--------|-----------------------------------|
| GET    | /optimal-worker-node/{client_host} |

Shall calculate and return the name of the optimal worker node for a given client, based on the collected benchmark data and provided weights.

##### Parameters
| Name           | In    | Description                     | Required |
|----------------|-------|---------------------------------|----------|
| client_host    | path  | The host of the client.         | Required |
| network_weight      | query | The weight $w_n$ for network latency, default **1.0**.        | Optional |
| compute_weight      | query | The weight $w_c$ for compute time, default **1.0**.           | Optional |
| energy_weight       | query | The weight $w_e$ for energy rank, default **0.0**.            | Optional |
| co2_weight          | query | The weight $w_{co2}$ for CO2 rank, default **1.0**.           | Optional |
| cpu_load_weight     | query | The weight $w_{load}$ for worker CPU load, default **1.0**.   | Optional |
| cpu_pressure_weight | query | The weight $w_{pressure}$ for worker CPU pressure, default **1.0**. | Optional |

##### Response (200)
A string containing the name of the optimal worker node.

---

#### Get Service Probabilities

| Method | URL                     |
|--------|-------------------------|
| GET    | /service-probabilities  |
| GET    | /score                  |

Triggers a new benchmark run and returns the resulting selection probability of each worker node, as calculated by 
the [**Benchmark Service**](#benchmark-service). The run shall proceed as follows:

1. The API publishes a `BenchmarkRequest` (the connected benchmark clients' names, `benchmarking_cpu_ops`, 
   `benchmarking_data_size`) on the RabbitMQ `benchmark` exchange (`RABBIT_BENCHMARK_EXCHANGE`); every 
   [**Small Benchmarking Client**](#9-small-benchmarking-client) named in it runs a benchmark.
2. The API waits until every client has reported, but at most 5 seconds (50 × 100 ms), then computes the 
   [selection probabilities](#worker-node-selection-probabilities) with the given weights over the requested clients' 
   benchmarks.
3. The scores are stored in the `scores` table and cached.

Only one run happens at a time. A request that arrives during a run waits up to 5 seconds for it and returns the 
cached scores of the last run; if there are none, it fails (see [Errors](#errors)).

`service_name` does not select what is benchmarked: it is copied into every returned `Score`.

##### Parameters
| Name                   | In    | Description                                                          | Required |
|------------------------|-------|----------------------------------------------------------------------|----------|
| service_name           | query | Name of the service the scores are for; copied into each `Score`.     | Required |
| network_weight         | query | $w_n$, default **1.0**.                                               | Optional |
| compute_weight         | query | $w_c$, default **1.0**.                                               | Optional |
| energy_weight          | query | $w_e$, default **0.0**.                                               | Optional |
| co2_weight             | query | $w_{co2}$, default **1.0**.                                           | Optional |
| cpu_load_weight        | query | $w_{load}$, default **1.0**.                                          | Optional |
| cpu_pressure_weight    | query | $w_{pressure}$, default **1.0**.                                      | Optional |
| benchmarking_cpu_ops   | query | CPU operations each benchmark pod performs, default **100**.          | Optional |
| benchmarking_data_size | query | Size in bytes of the response each benchmark pod sends back, default **1000**. | Optional |

##### Response (200)
`GET /service-probabilities` returns a `BenchmarkScores` object:

| Field                          | Description                                                              |
|--------------------------------|--------------------------------------------------------------------------|
| request_init_time              | When the run started.                                                    |
| request_end_time               | When the run finished.                                                   |
| request_duration               | Whole seconds between the two.                                           |
| scores                         | A dictionary from worker node (`<device_name>.<device_type>`) to `Score`. |
| BENCHMARKING_IN_PROGRESS       | Always **false** in a response.                                          |
| ACTUAL_CLIENT_BENCHMARK_COUNT  | How many clients reported in time.                                       |
| DESIRED_CLIENT_BENCHMARK_COUNT | How many clients were asked.                                             |

A `Score` has `ip` (the worker node's host), `port` (always **5001**), `score` (its selection probability $p_i$, 
between 0 and 1), `service_name`, `co2_rank` and `cluster_id` (the node's `k8s_cluster_id`, or empty).

`GET /score` takes the same parameters and returns only the `scores` dictionary.

---

#### Workload Placement

| Method | URL               |
|--------|-------------------|
| POST   | /api/v1/placement |

Shall rank candidate platforms (Kubernetes clusters, identified by `k8s_cluster_id`) for a workload.

##### Request Body
A `PlacementRequest`:

```json
{
  "workload_id": "wl-42",
  "workload_requirements": {"cpu_cores": 2, "memory_gb": 4},
  "optimization_criteria": "latency",
  "platform_data": {
    "available_platforms": [
      {
        "platform_id": "cluster-a", "name": "Cluster A", "provider": "fh", "location": "Dortmund",
        "country": "DE", "region": "NRW", "coordinates": {"lat": 51.5, "lon": 7.4},
        "hardware_reference": {"cpu_cores": 16, "ram_gb": 64, "gpu_available": false}
      }
    ]
  },
  "method": "weighted"
}
```

`method` selects the ranking:

- **`weighted`** (default): runs a benchmark as [Get Service Probabilities](#get-service-probabilities) does, with 
  the default weights and benchmark sizes. A platform's raw score is the sum of the scores of its worker nodes; only 
  platforms listed in `available_platforms` are ranked, and their scores are divided by their total so that they sum 
  to 1.
- **`latency`**: ranks by the `cluster_scores` of 
  [Get System Metrics Scores](#get-system-metrics-scores). Every cluster known from the system metrics is returned, 
  whether or not it is listed in `available_platforms`.

`workload_requirements` and the platform details other than `platform_id` are accepted but not used for ranking. 
`optimization_criteria` is echoed in the response.

##### Response (200)
A `PlacementResponse`:

```json
{
  "success": true,
  "request_id": "req_20261211_101500_a1b2c3",
  "timestamp": "2026-12-11T10:15:00",
  "workload_id": "wl-42",
  "ranked_platforms": [{"platform_id": "cluster-a", "confidence_score": 1.0}],
  "metadata": {"processing_time_ms": 5012, "optimization_criteria": "latency", "returned_platforms": 1},
  "error": null
}
```

With `weighted`, `ranked_platforms` is sorted by `confidence_score`, best first.

### Benchmark Service

The `BenchmarkService` is responsible for determining the optimal worker node for a given client based on network and compute performance, as well as energy consumption and CO2 emissions. It uses a multi-stage process of normalization, cost calculation, and probability distribution to make a selection.

#### Normalization

Before calculating costs, all benchmark results within a given set are normalized to ensure that different metrics are comparable. The end-to-end (`e2e`) time, the `compute_time` and the worker CPU pressure for each benchmark are scaled to a value between 0 and 1.

This is achieved by finding the maximum value for each metric across all benchmarks in the set and then dividing each individual benchmark's value by that maximum.

$t'_{e2e} = \frac{t_{e2e}}{\max(T_{e2e})}$

$t'_{compute} = \frac{t_{compute}}{\max(T_{compute})}$

Where $T_{e2e}$ and $T_{compute}$ are the sets of all end-to-end and compute times in the collection, respectively. This normalization is performed by the `normalize()` function.
(Currently the cost uses the raw network time in seconds instead of the normalized times: #129.)

#### Cost Function

After normalization, a cost $C$ is calculated for each individual benchmark result. The cost function for a given worker node is calculated as follows:

$C = w_n \cdot (t'_{e2e} - t'_{compute}) + w_c \cdot t'_{compute} + w_e \cdot r_{energy} + w_{co2} \cdot r_{co2} + w_{load} \cdot l_{cpu} + w_{pressure} \cdot p'_{cpu}$

where:
- $C$ is the total cost.
- $w_n, w_c, w_e, w_{co2}, w_{load}, w_{pressure}$ are the weights for network, compute, energy, CO2, CPU load and CPU pressure, respectively.
- $t'_{e2e}$ is the *normalized* end-to-end time.
- $t'_{compute}$ is the *normalized* compute time.
- $r_{energy}$ is the energy rank.
- $r_{co2}$ is the CO2 rank.
- $l_{cpu}$ is the CPU load of the worker node when the benchmark result was saved: the mean of its per-core load 
  percentages divided by 100, a value between 0 and 1.
- $p'_{cpu}$ is the *normalized* CPU pressure of the worker node: its CPU pressure-stall value (`/proc/pressure/cpu` 
  *some* `avg10`) divided by the maximum CPU pressure across the set, $p'_{cpu} = \frac{p_{cpu}}{\max(P_{cpu})}$.

If $l_{cpu}$, $p'_{cpu}$ or $r_{co2}$ is not available for a worker node, the value **1** (the worst value) shall be used 
in its place; a measured value of **0** shall be used as is (currently a measured 0 is treated as missing: #129). If $r_{energy}$ is not available, the value **0** shall be used.

The network time is derived from the normalized values: $t'_{network} = t'_{e2e} - t'_{compute}$.

#### Worker Node Selection Probabilities

To decide which worker node to use, the service calculates a selection probability for each available worker. This is not based on a single benchmark but on the *mean cost* for each worker across multiple benchmarks.

1.  **Calculate Mean Cost**: The service first calculates the mean cost $\bar{C}_i$ for each worker node $i$ from all its associated benchmark costs.

2.  **Calculate Initial Probability ($p̂_i$)**: An intermediate probability $p̂_i$ is calculated for each worker node. This value is inversely proportional to the node's mean cost relative to the sum of all mean costs. A lower cost results in a higher initial probability.

    $p̂_i = 1 - \frac{\bar{C}_i}{\sum_{j=1}^{N} \bar{C}_j}$

    where $N$ is the total number of worker nodes.

3.  **Calculate Correction Term**: Because the initial probabilities $p̂_i$ do not necessarily sum to 1, a correction term is calculated to distribute the remainder evenly among all nodes.

    $\text{correction} = \frac{1 - \sum_{i=1}^{N} p̂_i}{N}$

4.  **Calculate Final Probability ($p_i$)**: The final selection probability $p_i$ for each worker node is the sum of its initial probability and the correction term. This ensures the final probabilities are normalized and sum to 1.

    $p_i = p̂_i + \text{correction}$

The set of final probabilities $\{p_1, p_2, ..., p_N\}$ is then used to select a worker node, giving preference to nodes with lower overall costs.


## 9. Small Benchmarking Client

The **Small Benchmarking Client** is a lightweight application that runs on client devices (e.g., UEs) and participates in benchmarking scenarios. It is responsible for discovering available worker nodes, running tests against them, and reporting the results back to the central API.

The interaction and operational flow shall be as follows:

1.  **Startup and Registration**:
    *   On startup, the client establishes a persistent WebSocket connection to the central API.
    *   It immediately sends a `Hello` message over the WebSocket to register itself, identifying its `component_type` as `benchmark_client`, along with its unique `component_name` and the `device_name` it is running on.

2.  **Awaiting Commands**:
    *   After registration, the client enters an idle loop, listening for commands sent from the API over the WebSocket.

3.  **Initiating a Benchmark**:
    *   The benchmarking process is triggered when the client receives a `WatchDeviceEvent` from the API. This event acts as a signal to start a full benchmark cycle.

4.  **Discovering Benchmark Pods**:
    *   Upon receiving the trigger, the client first needs to discover all available **Small Benchmarking Pods**.
    *   It performs an HTTP GET request to the API's `/config/ScenarioConfig.json` endpoint to retrieve the entire system's scenario configuration.
    *   It parses this configuration, specifically looking for devices of type `server` that have a `benchmark` component type defined in their `paths`. From this, it constructs a list of full HTTP URLs to the `/benchmark` endpoint of each pod (e.g., `http://<pod_host>:<pod_port>/benchmark`).

5.  **Executing the Benchmark**:
    *   The client initiates concurrent benchmark tests against all discovered pods. For each pod, it performs the following steps asynchronously:
    *   It records a local `start_time`.
    *   It sends an HTTP POST request to the pod's `/benchmark` endpoint.
    *   The body of the request is a `BenchmarkPayload` JSON object, which specifies the parameters for the test, such as the number of CPU operations (`cpu_ops`).
    *   It awaits a response from the pod. The pod will execute the requested computation, measure the time it took, and return a `BenchmarkPayload` with the `compute_time` field populated.
    *   Upon receiving the response, the client records a local `end_time`.

6.  **Collecting and Reporting Results**:
    *   The client calculates the end-to-end (`e2e`) latency for each test: `e2e = end_time - start_time`.
    *   It compiles the results into a list of `Benchmark` objects. Each object contains the `e2e` time, the `compute_time` reported by the pod, the `worker_node_host`, and the client's own identifying information.
    *   Finally, the client sends this list of `Benchmark` results back to the central API through the open WebSocket connection for storage and analysis by the **Benchmark Service**.

## 10. Small Benchmarking Pod

The **Small Benchmarking Pod** is a containerized FastAPI application that runs on worker nodes (servers) and serves as the target for benchmarking requests from the **Small Benchmarking Client**. Its role is to perform a standardized, measurable workload upon request.

The pod's functionality shall be as follows:

1.  **Startup and Registration**:
    *   When the pod starts, it automatically sends a registration request to the central API. This allows the API and, by extension, the **Small Benchmarking Clients** to discover it as an available worker node via the `ScenarioConfig.json`.

2.  **Exposing the Benchmark Endpoint**:
    *   The pod's primary function is to expose an HTTP endpoint at `/benchmark`.
    *   This endpoint accepts POST requests containing a `BenchmarkPayload` JSON object. This payload includes parameters sent by the client, such as `cpu_ops`, which dictates the amount of work to be done.

3.  **Processing Benchmark Requests**:
    *   When a request is received at the `/benchmark` endpoint, the pod's `BenchmarkService` executes a CPU-intensive computation based on the provided payload (e.g., `cpu_ops`).
    *   Crucially, it measures the exact time taken to complete this computation.
    *   It then returns a `BenchmarkPayload` object back to the requesting client. This response is a copy of the incoming payload, but with the `compute_time` field populated with the measured duration of the workload.

This interaction allows the SeQaM platform to distinguish between network latency (`e2e_time - compute_time`) and actual processing time on the worker node, providing granular insights into system performance.


## 11. Local Resource Fetcher

The **Local Resource Fetcher** lets the [**API**](#8-api) reach http endpoints that it cannot reach directly, for 
example the web interface of a 5G modem in a private network behind NAT. It runs inside that network and keeps an 
outgoing WebSocket connection to the API, over which the API sends http requests for it to execute.

### Local Resource Fetcher functional requirements

1. **Configuration**: the fetcher shall read the following environment variables:

   | Variable | Meaning | Default |
   |---|---|---|
   | **API_HOST**, **API_PORT** | address of the [**API**](#8-api) | (required), **8000** |
   | **SEQAM_COMPONENT_NAME** | the fetcher's name, used in **seqam://** proxy urls | **fetcher-**\<6 random hex digits\> |
   | **SEQAM_DEVICE_NAME** | the device the fetcher runs on | the component name |

2. **Registration**: on startup the fetcher shall open a WebSocket connection to **/console/ws** and send a 
   [**Hello**](#hello-message) message with *component-type* **local_resource_fetcher**, its name, *device-type* 
   **ue** and its device name. The [**API**](#8-api) shall register it in the 
   [**Scenario Configuration File**](#scenario-configuration-file) and remember which API instance holds the 
   connection (Redis cache `fetcher_to_instance`).

3. **Routing**: a device whose `proxy_url` is **seqam://***fetcher-name* shall be reached through the fetcher 
   *fetcher-name* (see [Inter-component communication](#inter-component-communication)). If another API instance holds 
   the fetcher's connection, the request and its response shall travel over RabbitMQ through the queue 
   **fetcher_***instance-id* of that instance (`DistributedLocalResourceFetchRequest` / `…Response`, which add 
   `initiator_instance_id` and `component_name`).

4. **Request**: the API shall send a json message

   ```json
   {"method": "post", "request_id": "*uuid*", "url": "http://192.168.8.1/rpc", "payload": {"jsonrpc": "2.0"}}
   ```

   where *method* is **get**, **post** or **delete** and *payload* is the json body (or **null**). The fetcher shall 
   execute the http request and answer with

   ```json
   {"request_id": "*uuid*", "response": {"…": "the json body of the http response"}}
   ```

   The API shall wait at most **10 seconds** for the answer and fail the request otherwise. If the http request fails, 
   or *method* is not supported, the fetcher shall answer with an error response at once (currently it does not 
   answer at all, and an unsupported *method* drops the connection: #137).

5. **Reconnection**: if no message arrives for **60 seconds**, or the connection fails, the fetcher shall reconnect 
   (after **5 seconds** on errors) and register again, indefinitely (currently each reconnect nests a call, and the 
   fetcher dies after about 990 reconnects: #137).

The fetcher has no http server and no [**/health**](#health-api) endpoint. Its packaging is 
`local_resource_fetcher_fh_dortmund_project_emulate/Dockerfile` (`python:3.12-slim-bookworm`).

## 12. Net Spy

The **Net Spy** measures the traffic on a network interface of the host it runs on, and streams uplink and downlink 
statistics to the [**API**](#8-api) about once per second.

### Net Spy functional requirements

1. **Configuration**: the Net Spy shall read the following environment variables:

   | Variable | Meaning | Default |
   |---|---|---|
   | **API_HOST**, **API_PORT** | address of the [**API**](#8-api); if either is empty, the Net Spy measures without sending | **10.20.232.36**, **8000** |
   | **SEQAM_NET_SPY_NAME** | the spy's name | **venv_lab** |
   | **SEQAM_NET_SPY_NIC** | the interface to capture on | (required) |
   | **SEQAM_NET_SPY_IP_DST** | uplink traffic: packets whose destination is this address or subnet | **10.20.232.33/28** |
   | **SEQAM_NET_SPY_IP_SRC** | downlink traffic: packets whose source is this address or subnet | **10.20.232.33/28** |
   | **SEQAM_NET_SPY_MOCK** | report random values instead of measured ones | off |
   | **SEQAM_NET_SPY_AS_SERVICE** | also expose the values as Prometheus gauges (`up_*`, `dn_*`) on port **8000** | off |

   The two switches shall be off when unset, empty, **false** or **0** (currently any non-empty value turns them on: 
   #138).

2. **Registration**: the Net Spy shall open a WebSocket connection to **/console/ws** and send a 
   [**Hello**](#hello-message) message with *component-type* **net_spy** and its name. It shall reconnect when the 
   connection is lost (currently it exits: #138).

3. **Measurement**, repeated in a loop: capture all packets on the interface for **1 second** with `tcpdump`, split 
   the capture with `tshark` into uplink (`ip.dst == ` **SEQAM_NET_SPY_IP_DST**) and downlink 
   (`ip.src == ` **SEQAM_NET_SPY_IP_SRC**) traffic, read each part's statistics with `capinfos`, then delete the 
   capture files. Each step shall finish before the next one starts (currently they are not synchronised: #138).

4. **Report**: after each measurement the Net Spy shall send a `NetSpyMetrics` json message:

   ```json
   {
     "time": "2026-12-11T10:15:00+01:00",
     "name": null,
     "up": {"data_size_mb": 0.12, "avg_packet_size": 512.0, "avg_packet_rate": 240.0,
            "packet_count": 240.0, "throughput": 0.96, "utilization": 0.0},
     "dn": {"…": "same fields"}
   }
   ```

   | Field | Meaning |
   |---|---|
   | **data_size_mb** | captured data in MiB |
   | **avg_packet_size** | bytes per packet |
   | **avg_packet_rate** | packets per second |
   | **packet_count** | packets in the capture |
   | **throughput** | $8 \cdot$ *data_size_mb* / capture duration, in Mbit/s |
   | **utilization** | *throughput* as an integer percentage of a **1000 Mbit/s** link |

   A value that cannot be parsed shall be reported as **NaN**. A capture without packets shall be reported as zeros.

5. The [**API**](#8-api) shall set *name* to the spy's component name, store the message, and cache it as the spy's 
   latest sample. Both are served by [**GET /net-spy/{name}**](#get-net-spy-data), and experiment statistics include 
   them as `net_spy_metrics`.

The Net Spy needs packet-capture rights (it runs as root in its container, 
`src/main/Network/seqam-net-spy/Dockerfile`). For a local install, `deploy-locally.sh` installs `tcpdump`, `tshark` and 
`wireshark-common`, creates a virtualenv, and starts the Net Spy with the variables above read from `config.sh` (see 
`config.example.sh`). 
The Net Spy has no [**/health**](#health-api) endpoint.

## 13. 5G Spy

The **5G Spy** is a function of the [**API**](#8-api) (`api/src/seqam_5g_spy_fh_dortmund_project_emulate`) that 
samples the radio status and round-trip time of **5g_ue** devices. It runs on every 
[watch_device](#watch-device-command) tick of a **5g_ue** watcher.

### 5G Spy functional requirements

1. On each tick, the 5G Spy shall select a fetcher from the watcher's arguments:

   | Condition | Fetcher | Status source | RTT source |
   |---|---|---|---|
   | *emulate* is **True** | emulated | random RSRP, RSRQ, SNR in \[0, 1) | random values |
   | *vendor* **GL** | GL | JSON-RPC `modem.get_signals` and the serving cell at `http://`*host*`:`*port*`/rpc` of the device, through its `proxy_url`; login with **FIVE_G_MODEM_RPC_USER** / **FIVE_G_MODEM_RPC_PASS** unless a *token* is given | none |
   | *vendor* **teltonika** | Teltonika | `TELTONIKA_5G_MODEM_API` `/modems/status` (login with **TELTONIKA_5G_MODEM_USER** / **…_PASS**), first modem, first cell | none |
   | *vendor* **quectel** | Quectel | `GET http://`*host*`:`*port*`/metrics` of the device (`qrsrp_dbm`, `qrsrq_db`, `qsinr_db`, `rat`, `ts`) | none |
   | otherwise (**direct**) | direct | `GET` **MECS_WARE_5G_URL**`/5g/ue/status/`*ue-name* (basic auth **MECS_WARE_5G_LOGIN** / **…_PASSWORD**, TLS verification if **MECS_WARE_5G_SSL** is **true**) | `GET` **MECS_WARE_5G_URL**`/5g/ue/rtt/`*ue-name* |

   Host, port and proxy are taken from the device's entry in the 
   [**Scenario Configuration File**](#scenario-configuration-file).

2. *metrics-list* selects what is sampled: **status**, **rtt**, or both if it is empty. A status sample shall be 
   stored as `ParsedUeStatus` (`time`, `status`, `ip`, `PCI`, `RSRP`, `RSRQ`, `SNR` with their units, `strength`, 
   `LATITUDE`, `LONGITUDE`, `Timestamp`), with the times the request started and ended (`request_started_at`, 
   `request_ended_at`, Unix seconds). An RTT sample shall be stored as `ParsedUeRtt` (`min`, `avg`, `max` with units).
3. Fetchers without an RTT source shall not store RTT samples (currently GL and Teltonika store random values and 
   Quectel stores zeros: #135).
4. The samples are served by [**GET /ue_status/{ue_name}** and **GET /ue_rtt/{ue_name}**](#get-ue-status-and-rtt), 
   the 5G part of [**GET /network-metrics**](#get-network-metrics), and experiment statistics (`five_g_ue_status`, 
   `five_g_ue_rtt`).

## 14. WiFi Spy

The **WiFi Spy** is a function of the [**API**](#8-api) (`api/src/seqam_wifi_spy_fh_dortmund_project_emulate`) that 
samples the WiFi link status of **wifi_ue** devices on every [watch_device](#watch-device-command) tick.

### WiFi Spy functional requirements

1. If *metrics-list* is empty or contains **wifi**, the WiFi Spy shall `GET` **WIFI_SERVICE_URL**`/wifi`. If 
   **WIFI_SERVICE_URL** is not set, or the request fails, the tick shall be skipped and logged. The same url is used 
   for every **wifi_ue** device.
2. The service shall answer with a `WiFiMetrics` object:

   ```json
   {
     "ts": 1765444500.0,
     "wifi": [
       {"iface": "wlan0", "connected": true, "ssid": "lab", "bssid": "aa:bb:cc:dd:ee:ff", "freq_mhz": 5180,
        "rssi_dbm": -52, "tx_bitrate_mbps": 866.7, "error": null, "detail": null}
     ]
   }
   ```

   where *ts* is a Unix timestamp in seconds, and every field except *iface* may be **null**.
3. Each interface shall be stored as one row of the `wifi_metrics` table, under the watched device's name. The rows 
   are served by the WiFi part of [**GET /network-metrics**](#get-network-metrics) and experiment statistics 
   (`wifi_metrics`).

## 15. MQTT Spy

The **MQTT Spy** is a function of the [**API**](#8-api) (`api/src/seqam_mqtt_spy_fh_dortmund_project_emulate`) that 
records the messages published on an MQTT broker, for **mqtt_broker** devices.

### MQTT Spy functional requirements

1. On a [watch_device](#watch-device-command) of an **mqtt_broker**, the MQTT Spy shall connect to port **1883** of 
   the host named by *src_device_name* (MQTT v3.1.1, keep-alive 60 s, no authentication) and subscribe to the topic 
   filter given as *metrics-list*, or **#** (all topics) if it is empty. Later ticks of the watcher shall reuse the 
   subscription; there is one subscription per broker and topic filter.
2. Every received message shall be stored in the `mqtt_messages` table as `MqttMessage` (`broker_host`, `topic`, 
   `payload` decoded as UTF-8, `ts` = receive time in Unix seconds). Experiment statistics include them as 
   `mqtt_messages`.
3. [stop_watch](#stop-watch-command) on the broker shall end the subscription and disconnect (currently the 
   subscription keeps running: #134).

## 16. Router Emulator

The **Router Emulator** is a function of the [**API**](#8-api) 
(`api/src/edpapi_fh_dortmund_project_emulate/metric/router_emulator.py`) that stands in for a router's SNMP agent, so 
that router metrics, watchers and experiments can be tried without router hardware.

### Router Emulator functional requirements

1. The [**API**](#8-api) shall read router metrics over SNMP v2c (port **161**, community **public**) from the router's 
   *host*, unless the router's entry in the [**Scenario Configuration File**](#scenario-configuration-file) has 
   `emulate` set to **true**. In that case it shall query the Router Emulator instead.
2. The emulator shall present three interfaces, **eth0**, **eth1** and **eth2** (SNMP `ifDescr`), each configured by 
   an `EmulatedInterfaceConfig` (see [Manage Router Emulator Config](#manage-router-emulator-config)):
   - `ifInOctets` / `ifOutOctets` shall be cumulative counters that grow by `bytes_recv_per_second` / 
     `bytes_sent_per_second` per elapsed second and wrap at $2^{32}$;
   - `ifSpeed` shall be `bandwidth`;
   - the CPU-load OIDs shall report four random percentages between 1 and 100, and the total memory **20000**;
   - every other OID shall return a random integer between 1 and 10000.
3. Each emulated router shall keep its own counters, and the configuration set by 
   [**PUT /routers/{router_name}/emulator-config**](#manage-router-emulator-config) shall apply to every API worker 
   and instance (currently the configuration is per worker process and the counters are shared between emulated 
   routers: #136).


# Score calculation for selecting server using benchmark latency and system metrics

## Nodes
Algorithm to compute a single combined "score" for a node(VM) based on:

* System metrics (CPU usage, pressure, steal time, cores, pods)
* Benchmark performance (latency)

Each part is **normalized**, so values fall roughly between 0 and 1, then **weighted and combined** into one final 
score.

The higher the score the better the performance, the healthier the system.

### 1. Metrics score

This method calculates a normalized score from system metrics.

It looks at 5 parameters:

#### 1. CPU utilization

$$util_i = user_i + system_i$$

$$util\_norm_i = 1 - \frac{util_i} {\max_{k=1,...N} util_k}$$

where $N$ is number of nodes in all the clusters, 
$user_i$ and $system_i$ are the number of seconds that all CPU cores of $i^{th}$ node spent during the last 200 ms in the user and system modes, respectively.
A measured value of 0 shall be used as is; only a node that reported no CPU times shall get $util_i = 0$ (currently 
$util_i$ is set to 0 whenever $user_i$ or $system_i$ is 0, so a busy node with $user_i = 0$ looks idle: #128).

![user and system metrics](img/user-system-metrics.png)

* Combines user + system CPU utilization
* Higher utilization $\to$ lower score
* Encourages spare CPU capacity

#### 2. Pressure (latency) growth

$$prsr\_norm_i = 1 - \frac{total\_diff_i} {\max_{k=1,...N} total\_diff_k}$$

where $total\_diff_i$ is the CPU pressure difference during the last 200 ms on the $i^{th}$ node.

![pressure metrics](img/cpu-pressure-metrics.png)

* Uses a time-difference pressure metric (PSI)
* More pressure $\to$ worse score

#### 3. CPU steal time

$$stl\_norm_i = 1 - \frac{steal_i} {\max_{k=1,...N} steal_k}$$

where $steal_i$ is the number of seconds that all cores of CPU on $i^{th}$ node spent in the "steal" mode.

![steal time](img/cpu-steal-metrics.png)

* Measures time stolen by the hypervisor
* High steal = noisy neighbor problem

#### 4. Number of CPU cores

$$core\_norm_i = \frac{cores_i} {\max_{k=1,...N} cores_k}$$

where $cores_i$ is the number of CPU cores on the $i^{th}$ node.

![number of cores](img/cpu-number-of-cores.png)

* More cores $\to$ better score
* This is the only metric where **higher is better directly**

#### 5. Number of pods

$$cont\_norm_i = 1 - \frac{num\_containers_i} {\max_{k=1,...N} num\_containers_k}$$

![number of pods](img/num-pods.png)

* Accounts for containers(pods) that are continuously consuming resources
* Penalizes heavily packed nodes
* Fewer containers per node $\to$ better
* Containers are interchangeable with pods

### How the metrics score is computed

All five normalized values are **averaged equally**:

$$norm\_metrics\_score_i = \frac{ util\_norm_i + prsr\_norm_i + stl\_norm_i + core\_norm_i + cont\_norm_i} {5}$$

This produces a **single metrics health score** between ~0 and 1 for $i^{th}$ worker node.

If the maximum of a metric over all nodes is 0, its normalized value shall be **1** for every node, except 
$core\_norm_i$, which shall be **0**. A metric a node did not report shall count as 0.

Debug output shall return:
* Each normalized metric
* The final metrics score

How to compute the score for a cluster?

Let $M$ is the number of clusters, $W_m$ is the indexes of worker nodes that belong to the $m^{th}$ cluster, $m=1,...M$.

$$cluster\_raw\_score_m = \sum_{i \in W_m} norm\_metrics\_score_i$$

$$cluster\_metrics\_score_m = \frac{cluster\_raw\_score_m}{\sum_{k=1}^{M} cluster\_raw\_score_k}$$

* The more performant and healthy worker nodes the cluster has, the better is the score.
* The cluster scores sum to 1; if every raw score is 0, every cluster score shall be 0.
* A node belongs to the cluster given by the **SEQAM_K8S_CLUSTER_ID** of its 
  [Distributed Event Manager Agent](#5-distributed-event-manager-agent).
* The raw values, the normalized values, the node scores and the cluster scores shall be returned by the 
  [Get System Metrics Scores](#get-system-metrics-scores) endpoint.


# Deployment and Packaging

## One-step installation

`install.sh` in the repository root shall install the whole platform on Ubuntu machines with one command, run on 
the central host; its use is described in `INSTALL.md`. It shall:

1. install Docker and the tools the other scripts need;
2. install SigNoz, which provides ClickHouse and the OTLP collector, the official way, with SigNoz Foundry 
   (`foundryctl cast`, Docker Compose flavor), and connect the **API** to SigNoz's Docker network;
3. install the [**Configuration Files**](#configuration-files) and point the [**env**](#env) file at the central 
   host;
4. pull the images of this version from **PRIVATE_DOCKER_REGISTRY**; if one of them is not published, or with 
   `--build`, build all images locally with `api/bin/fast-build.sh --local` (for the local platform only, kept in 
   the local Docker, no registry needed);
5. generate the compose files and start the central stack, as described [below](#docker-compose-deployment);
6. for every device of the [**Scenario Configuration File**](#scenario-configuration-file) that has a *host*, 
   install Docker on that host over ssh, copy the device's compose folder, let the host pull the SeQaM images it 
   uses (or copy those that are not published), and start it;
7. wait until the [**/health**](#health-api) endpoint of the **API** answers.

It shall be safe to run it again.

## Container images

Every component that runs as its own process shall be shipped as a container image tagged with the platform version. 
The version shall be the output of `git describe --tags` (a tag of the form `v<semver>-<YYYYMMDD>-uat`, plus the 
commit distance and hash for untagged commits) and shall be passed to every image as the **VERSION** build argument, 
so that the [**/health**](#health-api) endpoints can report it. No image tag shall be hardcoded.

`api/bin/fast-build.sh` shall build and push the following images to the registry **PRIVATE_DOCKER_REGISTRY** 
(default **smartedgefhdo**, the [Docker Hub organization](https://hub.docker.com/u/smartedgefhdo) where the images 
of every release are published); `api/bin/push-docker-images.sh` shall push images that were built before:

| Image | Component | Dockerfile |
|---|---|---|
| `seqam` | [**API**](#8-api), with its functions | `api/Dockerfile` |
| `seqam-distributed-event-manager` | [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) | `src/main/Distributed/DistributedModules/EventManager/Dockerfile` |
| `seqam-network-event-manager` | [**Network Event Manager Agent**](#6-network-event-manager-agent) | `src/main/Network/NetworkModules/EventManager/Dockerfile` |
| `seqam-net-spy` | [**Net Spy**](#12-net-spy) | `src/main/Network/seqam-net-spy/Dockerfile` |
| `small_benchmarking_client_fh_dortmund_project_emulate` | [**Small Benchmarking Client**](#9-small-benchmarking-client) | `small_benchmarking_client_fh_dortmund_project_emulate/Dockerfile` |
| `small_benchmarking_pod_fh_dortmund_project_emulate` | [**Small Benchmarking Pod**](#10-small-benchmarking-pod) | `small_benchmarking_pod_fh_dortmund_project_emulate/Dockerfile` |
| `local_resource_fetcher_fh_dortmund_project_emulate` | [**Local Resource Fetcher**](#11-local-resource-fetcher) | `local_resource_fetcher_fh_dortmund_project_emulate/Dockerfile` |
| `seqam-docker-compose-generator` | the compose generator described below | `bare-composes/Dockerfile` |

The [**Agentless (ssh) Manager**](#7-agentless-ssh-manager) uses a third-party image and has no image of its own.

## Configuration

`api/bin/install.sh` shall create the [**Configuration Files**](#configuration-files) directory **SEQAM_CONFIG_PATH** 
(default `~/.seqam_fh_dortmund_project_emulate`). It copies the default files from `src/main/Central/Configuration` 
without overwriting existing ones and generates the `ecdsa` ssh key pair if it does not exist yet. The deployment 
scripts shall read their settings from the [**env**](#env) file of that directory, or from the file given with 
`--env-file`. Besides the variables of the [**env**](#env) example, the deployment uses:

| Variable | Meaning |
|---|---|
| **PRIVATE_DOCKER_REGISTRY** | registry (and namespace) of the images |
| **SPAN_SERVICE_TYPE** | **signoz** (default): spans are read from SigNoz; **kafka**: spans posted to the [Save Span](#save-span) endpoint pass through the Kafka topic **spans** into the ClickHouse table `seqam_fh_dortmund_project_emulate.spans`, and the agents post their spans there too |
| **SEQAM_K8S_CLUSTER_ID** | name of the Kubernetes cluster the components run in, used for the [cluster scores](#how-the-metrics-score-is-computed) |
| **CLUSTER_HOST**, **CLUSTER_PROXY_PORT** | public address and port of the cluster's nginx proxy (Kubernetes only) |

## Docker Compose deployment

`bare-composes/generate-docker-composes.sh` shall:

1. copy the [**Configuration Files**](#configuration-files) to `bare-composes/seqam-central/config`;
2. build and push the images (unless `--skip-build` is given);
3. write the central stack: `seqam-central/docker-compose.yaml` from `seqam-central.template.yaml`, together with the 
   Grafana and nginx configuration, and the Kubernetes manifests described [below](#kubernetes-deployment);
4. write `seqam-net-spy/docker-compose.yaml` from `seqam-net-spy-template.yaml`;
5. with the argument **y**, also save the images as `.tar.gz` files next to the compose files, with `load-image.sh` to 
   load them on a machine without registry access;
6. unless `--no-compose-up` is given, run the **docker_compose_tree_generator** (image 
   `seqam-docker-compose-generator`).

The **docker_compose_tree_generator** shall read the devices of the 
[**Scenario Configuration File**](#scenario-configuration-file) and write one 
`seqam-docker-compose-tree/<device_type>/<device_name>/docker-compose.yaml` per device. For every component type of 
the device it shall add the services of the matching template, with the device type, name, host, proxy url, CO2 rank 
and the component's port filled in:

| Component type | Template |
|---|---|
| distributed_event_manager | `seqam-distributed-event-manager.template.yaml`, and `prometheus-agent.yml` from `prometheus-agent.yml.template` |
| network_event_manager | `seqam-network-event-manager.template.yaml` |
| benchmark_agent | `seqam-benchmark-agent.template.yaml` |
| benchmark_client | `seqam-benchmark-client.template.yaml` |
| net_spy | `seqam-net-spy-template.yaml` |
| local_resource_fetcher | `seqam-local-resource-fetcher.template.yaml` |

The central stack (`seqam-central.template.yaml`) shall run the [**API**](#8-api) (service **edpapi**) with RabbitMQ, 
Redis, Kafka, Grafana (port 8300) and one [**Small Benchmarking Client**](#9-small-benchmarking-client). It mounts the 
[**Configuration Files**](#configuration-files) into the API container. ClickHouse and the OTLP collector are not part 
of it: they come from a separate SigNoz installation, reached through **DATABASE_ENDPOINT** and **OTLP_URL**.

The [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent) template shall run the agent in the host's 
network and PID namespaces, with the host's root file system mounted read-only at `/host`, so that it measures the 
host and not the container. It also runs a Prometheus node exporter and a Prometheus agent, which forwards the node 
exporter's metrics to the Prometheus at **API_HOST**:9090. The 
[**Network Event Manager Agent**](#6-network-event-manager-agent) template shall publish the iperf3 port 5201 (TCP and 
UDP) and the agent's own port.

The [**Agentless (ssh) Manager**](#7-agentless-ssh-manager) is deployed separately, see its chapter.

## Kubernetes deployment

`generate-docker-composes.sh` shall also write two manifests to `bare-composes/seqam-central`:

- `k8s-deployment.yaml` for the **central cluster**: the central stack from `seqam-central.k8s.template.yaml` (as 
  Deployments, plus a Mosquitto MQTT broker and a Prometheus server), the nginx proxy from 
  `nginx-proxy.k8s.template.yaml`, and the DaemonSets of `seqam-benchmark-agent.k8s.template.yaml` and 
  `seqam-distributed-event-manager.k8s.template.yaml`, so that every node runs a 
  [**Small Benchmarking Pod**](#10-small-benchmarking-pod) and a 
  [**Distributed Event Manager Agent**](#5-distributed-event-manager-agent);
- `k8s-only-daemon-sets.yaml` for a **side cluster**: only the nginx proxy and the two DaemonSets, reporting to the 
  **API** of the central cluster.

Both shall be applied to the namespace **seqam**. The Distributed Event Manager Agent's service account shall be 
allowed to create and delete pods in that namespace, for the **pods** field of the 
[Cpu load command](#cpu-load-command). The step-by-step procedures are `k8s/deploy-central-cluster.md` and 
`k8s/deploy-side-cluster.md`. SigNoz is installed into the same namespace with Helm by `k8s/install-signoz.sh`.

## Virtual machine test bed

`autoinstall/kvm/cloud-vms.sh` shall create small Ubuntu 24.04 virtual machines from the official cloud image on a 
libvirt/KVM host, to try out `install.sh` (see `INSTALL.md`).

`autoinstall/kvm` shall create a complete test bed of three libvirt/KVM virtual machines from Ubuntu installation 
images (`autoinstall.sh deploy`). The machines are **seqam-central**, running SigNoz and the central stack, 
**server** and **client**, each running a Distributed Event Manager Agent, a Network Event Manager Agent and a demo 
application. `autoinstall.sh up` and `autoinstall.sh down` shall start and stop the existing machines. Its settings are 
read from `autoinstall/kvm/config.sh`, a copy of `config.example.sh`.
