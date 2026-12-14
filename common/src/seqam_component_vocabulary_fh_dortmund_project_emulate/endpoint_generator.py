import abc
import os
import sys
from abc import ABCMeta
from copy import deepcopy
from typing import Any

from ModuleManagement.Constants import DistrInfrastructureEventConstants, DistrNetworkEventConstants
from ModuleManagement.DataModels.event import DeviceType, SshEvent, DeviceEvent
from ModuleManagement.DataModels.ssh import SshCommand
from ModuleManagement.configuration_aware import ConfigurationAware
from Utilities.JsonReader import JsonReader
from Utilities.errors import ComponentNotFoundError
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_data_fh_dortmund_project_emulate.config import PathConfig, DeviceConfig, ScenarioConfig

BENCHMARK_AGENT_PATH = {
    "benchmark": PathConfig(endpoint="/benchmark"),
}
NETWORK_EVENT_MANAGER_PATH = {
    "network_load": PathConfig(endpoint=DistrNetworkEventConstants.NETWORK_LOAD_ROUTE),
    "stop_network_load": PathConfig(endpoint=DistrNetworkEventConstants.STOP_NETWORK_LOAD_ROUTE),
    "health": PathConfig(endpoint=DistrNetworkEventConstants.HEALTH_ROUTE),
    "experiment": PathConfig(endpoint=DistrNetworkEventConstants.EXPERIMENT_ROUTE),
}
DISTRIBUTED_EVENT_MANAGER_PATH = {
    "event": PathConfig(endpoint="/event/"),
    "cpu_load": PathConfig(endpoint=DistrInfrastructureEventConstants.CPU_LOAD_ROUTE),
    "stop_cpu_load": PathConfig(endpoint=DistrInfrastructureEventConstants.STOP_CPU_LOAD_ROUTE),
    "memory_load": PathConfig(endpoint=DistrInfrastructureEventConstants.MEMORY_LOAD_ROUTE),
    "watch_device": PathConfig(endpoint=DistrInfrastructureEventConstants.WATCH_ROUTE),
    "stop_watch": PathConfig(endpoint=DistrInfrastructureEventConstants.STOP_WATCH_ROUTE),
    "health": PathConfig(endpoint=DistrInfrastructureEventConstants.HEALTH_ROUTE),
    "experiment": PathConfig(endpoint=DistrInfrastructureEventConstants.EXPERIMENT_ROUTE),
}


def device_port(device_config: DeviceConfig) -> int:
    """
    Taking the first port if it's a list, or the port itself if it's an int
    """
    return device_config.port[0] if isinstance(device_config.port, list) else device_config.port


class DistributedEndpointGenerator(ConfigurationAware, metaclass=ABCMeta):
    async def get_device_host_port(self, event: DeviceEvent) -> tuple[str | None, int]:
        device_config = await self.get_dist_component_info(
            event.src_device_type, event.src_device_name
        )

        host = device_config.host
        port = device_port(device_config)
        return host, port

    @abc.abstractmethod
    def set_routers(self, routers: list[DeviceConfig]) -> None:
        """
        Set's router configuration
        """

    @abc.abstractmethod
    async def get_config(self) -> ScenarioConfig:
        """
        Retrieves the scenario configuration.
        """

    @abc.abstractmethod
    async def get_dist_component_info(self, device_type: DeviceType, device_name: str) -> DeviceConfig:
        """
        Retrieves component information from the ScenarioConfig.

        Parameters:
            device_type: The type of the device.
            device_name: The name of the device.

        Returns:
            The module information.

        Raises:
            Exception: If the module is not found in the configuration file.
        """

    @abc.abstractmethod
    async def register_component(self, component_hello: Hello) -> DeviceConfig:
        """
        Registers a component in the ScenarioConfig.
        """

    @abc.abstractmethod
    async def get_device_name_by_host(self, host: str) -> str:
        """
        Retrieves the device name from the module information.
        """

    async def generate_endpoint(self, device_type: DeviceType, device_name: str, component_action: str) -> str:
        """
        Generates a component endpoint based on the component name and action.

        Parameters:
            device_type (str): The name of the component.
            device_name (str): The name of the component.
            component_action (str): The action of the component.

        Returns:
            The generated endpoint URL.

        Raises:
            Exception: If the action is not found in the configuration file.
        """
        base_component_info = await self.get_base_component_url(device_type, device_name, component_action, raise_exceptions=True)
        if not base_component_info:
            raise ComponentNotFoundError
        component_base_url, component_info, _ = base_component_info
        url = component_base_url + self._get_endpoint_path(
            component_info.paths, component_action)
        return url

    async def get_base_component_url(
        self,
        device_type: DeviceType,
        device_name: str,
        component_action: str,
        raise_exceptions: bool = True,
    ) -> tuple[
        str, DeviceConfig, int] | None:
        component_action = component_action.lower()
        component_info = await self.get_dist_component_info(device_type, device_name)
        # validate if the action exists in the component
        if not any(component_action in actions for actions in component_info.paths):
            if raise_exceptions:
                raise Exception(f"Action {component_action} not found in configuration file")
            return None
        index = self._get_component_index(component_info, component_action)
        if index is not None:
            port = int(component_info.port[index]) if isinstance(component_info.port, list) else component_info.port
        else:
            if raise_exceptions:
                raise Exception(f"Port not found for action {component_action}")
            else:
                return None
        component_base_url = "http://" + self._get_endpoint_host(component_info) + ":" + str(
            port)
        return component_base_url, component_info, index

    async def generate_ssh(self, ssh_event: SshEvent) -> SshCommand:
        """
        Generates a component ssh command based on the component name

        Parameters:
            component_type (str): The name of the component.
            component_name (str): The name of the component.

        Returns:
            The generated ssh command.
        """
        component_info = await self.get_dist_component_info(ssh_event.src_device_type, ssh_event.src_device_name)
        if not component_info.ssh_user:
            raise ValueError("ssh_user is not set")
        return SshCommand(
            ssh_port=component_info.ssh_port or 22,
            ssh_user=component_info.ssh_user,
            ssh_host=self._get_endpoint_host(component_info),
            command=ssh_event.command,
        )

    async def get_endpoint_host(self, device_type: DeviceType, device_name: str) -> str:
        component_info = await self.get_dist_component_info(device_type, device_name)
        return self._get_endpoint_host(component_info)

    @staticmethod
    def _get_endpoint_host(component_info: DeviceConfig) -> str:
        """
        Retrieves the host from the component information.

        Parameters:
            component_info (str): The component information.

        Returns:
            The component IP.
        """
        return component_info.host or ''

    def _get_endpoint_port(
        self,
        component_info: DeviceConfig,
        component_action: str,
        raise_exceptions: bool = True,
    ) -> int | None:
        """
        Retrieves the port corresponding to a specific action from the component information.

        Parameters:
            component_info (dict[str, int]): The component information containing a list of ports and paths.
            component_action (str): The action for which to retrieve the port.

        Returns:
            int: The port associated with the given component_action.

        Raises:
            Exception: If the component_action is not found in the paths list.
        """
        if isinstance(component_info.port, int):
            return component_info.port
        index = self._get_component_index(component_info, component_action)
        if index is not None:
            return int(component_info.port[index])
        if raise_exceptions:
            raise Exception(f"Port not found for action {component_action}")
        else:
            return None

    @staticmethod
    def _get_component_index(component_info: DeviceConfig, component_action: str) -> int | None:
        for index, path in enumerate(component_info.paths):
            if component_action in path:
                return index
        return None

    def _get_endpoint_path(self, paths: list[dict[str, PathConfig]], component_action: str) -> str:
        """
        Retrieves the endpoint from the module paths based on the action.

        Parameters:
            paths (str): The module paths.
            component_action (str): The action to be performed with the component.

        Returns:
            The endpoint path.
        """
        for path in paths:
            if component_action in path:
                return path[component_action].endpoint
        return "/"

    @abc.abstractmethod
    async def delete_config(self) -> bool:
        """
        Deletes the component configuration.
        """

    @abc.abstractmethod
    def set_five_g_ues(self, five_g_ues: list[DeviceConfig]) -> None:
        """
        sets the five_g_ues component configuration.
        """


def _get_paths_for_components(components: list[ComponentType]) -> list[dict[str, PathConfig]]:
    paths: list[dict[str, PathConfig]] = [
        DISTRIBUTED_EVENT_MANAGER_PATH if c == ComponentType.distributed_event_manager
        else (
            NETWORK_EVENT_MANAGER_PATH if c == ComponentType.network_event_manager
            else (
                BENCHMARK_AGENT_PATH if c == ComponentType.benchmark_agent
                else {}
            )
        ) for c in components
    ]
    return paths


def update_dict(orig: dict[str, Any], data: dict[str, Any]) -> None:
    for key, value in data.items():
        if not isinstance(value, dict):
            orig[key] = value
        else:
            update_dict(orig.setdefault(key, {}), value)


def _process_router_config(config: dict[str, Any]) -> dict[str, Any]:
    processed_config: dict[str, Any] = {}
    for vendor, entry in config.items():
        maybe_extends = entry.get('extends')
        if maybe_extends:
            processed_entry: dict[str, Any] = deepcopy(
                processed_config.get(maybe_extends,
                    config.get(maybe_extends, {})
                )
            )
            update_dict(processed_entry, entry)
        else:
            processed_entry = entry
        processed_config[vendor] = processed_entry
    return processed_config


class FileDistributedEndpointGenerator(DistributedEndpointGenerator):

    def set_five_g_ues(self, five_g_ues: list[DeviceConfig]) -> None:
        self._component_data_.distributed[DeviceType.five_g_ue] = five_g_ues

    async def delete_config(self) -> bool:
        return False

    def set_routers(self, routers: list[DeviceConfig]) -> None:
        self._component_data_.distributed[DeviceType.router] = routers

    def __init__(self) -> None:
        super().__init__()
        self._file_name_ = "ScenarioConfig.json"
        self._file_path_ = os.path.join(self._home_path_, self._file_name_)
        self._reader_ = JsonReader(self._file_path_)
        self._component_data_ = ScenarioConfig(**self._reader_.readFile())

    async def populate_routers(self) -> list[DeviceConfig]:
        try:
            router_config = _process_router_config(JsonReader(
                os.path.join(self._home_path_, 'RouterConfig.json')
            ).readFile())
            routers = (await self.get_config()).distributed.get(DeviceType.router, [])
            for r in routers:
                for k, v in router_config.get(r.vendor or '', {}).items():
                    setattr(r, k, v)
            return routers
        except Exception as err:
            sys.stderr.write(f"{err.__class__} {err}")
            raise err


    async def register_component(self, component_hello: Hello) -> DeviceConfig:
        if not component_hello.device_type or not component_hello.device_name or not component_hello.component_host or not component_hello.component_port:
            raise ValueError("device_type, device_name, component_host, and component_port must be set")
        try:
            existing_component = await self.get_dist_component_info(
                component_hello.device_type, component_hello.device_name
            )
        except ComponentNotFoundError:
            existing_component = None
        maybe_host = existing_component.host if existing_component else None
        new_component: DeviceConfig = DeviceConfig(
            name=component_hello.device_name,
            description=component_hello.component_name,
            host=maybe_host or component_hello.component_host,
            port=[component_hello.component_port],
            component_type=component_hello.component_type,
        )
        if component_hello.component_type == ComponentType.distributed_event_manager:
            new_component.paths = [
                DISTRIBUTED_EVENT_MANAGER_PATH
            ]
        elif component_hello.component_type == ComponentType.network_event_manager:
            new_component.paths = [
                NETWORK_EVENT_MANAGER_PATH
            ]
        elif component_hello.component_type == ComponentType.benchmark_agent:
            new_component.paths = [
                BENCHMARK_AGENT_PATH
            ]
        else:
            raise RuntimeError(f"Unknown component type: {component_hello.component_type}")
        if existing_component:
            ports = existing_component.port
            paths = existing_component.paths

            # if paths are empty but ports exist, reset ports for clean alignment
            if not paths:
                ports = []

            if isinstance(ports, int):
                ports = [ports]
            # if port already exists, only update paths
            if component_hello.component_port in ports:
                for new_path in new_component.paths:
                    if new_path not in paths:
                        paths.append(new_path)
            else:
                # new port ? add both port and paths
                ports.append(component_hello.component_port)
                for new_path in new_component.paths:
                    if new_path not in paths:
                        paths.append(new_path)

            existing_component.port = ports
            existing_component.paths = paths

            # update simple fields
            if new_component.name:
                existing_component.name = new_component.name
            if new_component.description:
                existing_component.description = new_component.description
            if new_component.host:
                existing_component.host = new_component.host
        else:
            self.get_distributed().setdefault(
                component_hello.device_type, []
            ).append(new_component)
        return new_component

    async def get_config(self) -> ScenarioConfig:
        return self._component_data_

    async def get_dist_component_info(self, device_type: DeviceType, device_name: str) -> DeviceConfig:
        """
        Retrieves component information from the ScenarioConfig file.

        Parameters:
            device_type (str): The type of the component.
            device_name (str): The name of the component.

        Returns:
            The module information.

        Raises:
            Exception: If the module is not found in the configuration file.
        """

        if device_type not in self.get_distributed().keys():
            raise ComponentNotFoundError(f"Component type not valid")

        try:
            return [d for d in self.get_distributed()[device_type] if d.name == device_name][0]
        except:
            raise ComponentNotFoundError(f"{device_type} Component with name {device_name} does not exist")

    def get_distributed(self) -> dict[DeviceType, list[DeviceConfig]]:
        return self._component_data_.distributed

    async def get_device_name_by_host(self, host: str) -> str:
        component_name = next(
            iter([
            f"{x.name}.{device_type}"
                for device_type, xs in self.get_distributed().items()
                for x in xs
                if x.host == host
            ]),
            None
        )
        return component_name if component_name else f'ip-{host}'
