add a pydantic model `ExperimentConfig` to @common/src/seqam_data_fh_dortmund_project_emulate/config.py reflecting
the structure of @src/main/Central/Configuration/ExperimentConfig.json and use it in 
@api/src/edpapi_fh_dortmund_project_emulate/experiment/experiment_service.py

migrate @src/main/Distributed/Modules/EventManager/DistEventManagerModule.py from `flask==3.0.3` to `fastapi==0.111.1`
and remove the `flask==3.0.3` dependency from @src/main/Distributed/requirements.txt

migrate @src/main/Network/Modules/EventManager/NetworkEventManagerModule.py from `flask` to `fastapi==0.111.1`,
remove the `flask` dependency and add the `fastapi==0.111.1` dependency in @src/main/Network/requirements.txt

add `GET /health` endpoint to the @src/main/Distributed/Modules/EventManager/DistEventManagerModule.py and
@src/main/Network/Modules/EventManager/NetworkEventManagerModule.py
It shall return the `VERSION` environment variable like edpapi_fh_dortmund_project_emulate.app.get_health in
@api/src/edpapi_fh_dortmund_project_emulate/app.py does.

add `POST /experiment` endpoint to the @src/main/Distributed/Modules/EventManager/DistEventManagerModule.py and
@src/main/Network/Modules/EventManager/NetworkEventManagerModule.py
It shall receive an `ExperimentConfig` object as input, parse its `command`s into json
like @src/main/Central/Modules/CommandTranslator does, convert this json into appropriate `ModuleManagement.DataModels.event.Event` 
subclasses using `ModuleManagement.DataModels.event.EventFactory` (@src/main/Central/ModuleManagement/DataModels/event.py) 
and execute functions 
`Modules.EventManager.DistEventManagerModule.handler_cpu_related_events` ,
`Modules.EventManager.DistEventManagerModule.handler_memory_related_events` ,
`Modules.EventManager.DistEventManagerModule.handle_watch_event` ,
`Modules.EventManager.NetworkEventManagerModule.handler_bandwidth_related_events` ,
`Modules.EventManager.NetworkEventManagerModule.handler_network_load_related_events` ,
related to the current device defined by
`DEVICE_NAME` and `DEVICE_TYPE` (@common/src/seqam_component_vocabulary_fh_dortmund_project_emulate/component_registrator_service.py)
at time `start_timestamp + executionTime`.


move functions of @src/main/Central/Modules/CommandTranslator/command_parser.py to 
@common/src/seqam_component_vocabulary_fh_dortmund_project_emulate/utils.py

add `DELETE /experiment` endpoint to the @src/main/Distributed/Modules/EventManager/DistEventManagerModule.py and
@src/main/Network/Modules/EventManager/NetworkEventManagerModule.py .
It shall stop the experiment execution, that was started by `POST /experiment`.

Replace logic of `_handle_chat` method in @api/src/edpapi_fh_dortmund_project_emulate/communication/intercomponent_communication_service.py
so that it converts plain text `data` to json and sends it to `post_event` method of `edpapi_fh_dortmund_project_emulate.event.event_service.EventService` 
(@api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py) like @src/main/Central/Modules/CommandTranslator
does, instead of forwarding it to the `CommandTranslator`. 

When the `_handle_chat` receives a `StartModuleEvent` with `module="experiment_dispatcher"`, it shall read the `ExperimentConfig`
using @api/src/edpapi_fh_dortmund_project_emulate/experiment/experiment_service.py and using a `GET /health` check health
of every component declared there resolving its `host` and `port` based on `src_device_name`.`src_device_type`, 
`dst_device_name`.`dst_device_type` and `action` with
`DbDistributedEndpointGenerator` (@api/src/edpapi_fh_dortmund_project_emulate/event/endpoint_generator.py). 
It shall report the health of every component using 
`edpapi_fh_dortmund_project_emulate.communication.utils.send_message_to_console` (@api/src/edpapi_fh_dortmund_project_emulate/communication/utils.py)
If all components, declared in the `ExperimentConfig`, are healthy, then it shall calculate the `start_timestamp` of five 
seconds in the future,
round the timestamp value to the largest closest integer number of seconds and send `POST /experiment` to every
component declared in the `ExperimentConfig` object with this calculated `start_timestamp`.

### after review

i updated your solution, so please reread the files.

remove `from typing import Set, Tuple` in @api/src/edpapi_fh_dortmund_project_emulate/communication/intercomponent_communication_service.py ,
because we don't need to import these in new python version that we are using.

add a function like

```python
import edpapi_fh_dortmund_project_emulate.communication.chat_listener


async def publish_on_chat(self, sender: str, text: str | Exception, error: int | None = None):
    if self.intercomponent_service:
        await edpapi_fh_dortmund_project_emulate.communication.chat_listener.publish_text_on_chat(
            Message(
                sender=sender,
                text=text,
                error=error,
            )
        )
```
and use it everywhere in @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py

It is not necessary to convert exceptions `err` to strings while calling `Message` constructor in 
@api/src/edpapi_fh_dortmund_project_emulate/communication/intercomponent_communication_service.py , because it
handles exception objects in `text` argument properly.

extract `# 1. Identify all unique components and their endpoints` step in @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py
to a separate function.

replace `(event_obj.src_device_name, str(event_obj.src_device_type), event_obj.action)` with 
`(event_obj.src_device_name, str(event_obj.src_device_type), component_type)`, where `component_type` shall be taken 
from the `DeviceConfig.component_type` in @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py

check if `(device_name, device_type, component_type)` already exists in the `components` dictionary before computing the 
`endpoint` variable in @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py

add a function argument like `raise_exceptions` that, when set to `False`, allows 
`seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator.DistributedEndpointGenerator.get_base_component_url` 
returning `None` instead of raising exceptions and replace exception handler that is doing 
`centralized_events.append((event_config, json_command))` with an `if` statement in @api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py

put `# 2. Health check` and `# 3. Dispatch if all healthy` steps into separate functions in 
@api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py

remove `sys.path.insert(0, os.path.join(ROOT_PATH, "src/main/Central"))` in @src/main/Distributed/Modules/EventManager/DistEventManagerModule.py
as it has no use.

add `/health` and `/experiment` paths to `NETWORK_EVENT_MANAGER_PATH` and `DISTRIBUTED_EVENT_MANAGER_PATH` 
@api/src/seqam_component_vocabulary_fh_dortmund_project_emulate/endpoint_generator.py

Add a logic to `edpapi_fh_dortmund_project_emulate.event.event_service.EventService.post_event` method in 
@api/src/edpapi_fh_dortmund_project_emulate/event/event_service.py
so that when it receives a `StopModuleEvent` with `module="experiment_dispatcher"`, it shall read the `ExperimentConfig`
using @api/src/edpapi_fh_dortmund_project_emulate/experiment/experiment_service.py and send the `DELETE /experiment`
request to all the components stated in the `ExperimentConfig` object.

Remove @src/main/Central/Collector , @src/main/Central/Modules/CommandTranslator , @src/main/Central/Modules/Console ,
@src/main/Central/Modules/DataManager , @src/main/Central/Modules/EventOrchestrator and 
@src/main/Central/Modules/experiment_dispatcher as they are useless after the above changes.

