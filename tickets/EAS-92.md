script @bare-composes/generate-docker-composes.sh generates @bare-composes/seqam-central/docker-compose.yaml
on base of @bare-composes/templates/seqam-central.template.yaml

please update the script so that it also generates an equivalent k8s deployment yaml alongside with this 
@bare-composes/seqam-central/docker-compose.yaml

===

in `edpapi_fh_dortmund_project_emulate.communication.chat_listener.ChatListener.accept` @api/src/edpapi_fh_dortmund_project_emulate/communication/chat_listener.py
remove websocket from the `chat_connections` set when client drops connection.

===

i am not happy with the timing of the events in `Modules.EventManager.NetworkEventManagerModule._run_experiment` 
@src/main/Network/Modules/EventManager/NetworkEventManagerModule.py

they are being executed not in time and processes overlapping with the previous ongoing one.
It should not be the case. The next event should be processed only after the previous one is finished.

but the methods in @src/main/Network/Modules/EventManager/Networking/NetworkEventsRequester.py are not `async`

actually `ModuleManagement.stress_utils.apply_stress` in @src/main/Central/ModuleManagement/stress_utils.py
shall be made async.

but `run_event_command` in @src/main/Central/ModuleManagement/os_utils.py shall also be async.