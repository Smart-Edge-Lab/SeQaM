import re

from seqam_data_fh_dortmund_project_emulate.config import ScenarioConfig


def resolve_component_urls(scenario_config: ScenarioConfig, action: str, device_name_regexp: str | None = None) -> dict[str, tuple[str, str | None]]:
    component_urls = {}
    for device_type, devices in scenario_config.distributed.items():
        for device in devices:
            if device_name_regexp and not re.match(device_name_regexp, device.name):
                continue
            ports = device.port
            paths = device.paths

            for index, path in enumerate(paths):
                if action in path:
                    if isinstance(ports, list):
                        port = ports[index] if index < len(ports) else ports[0]
                    else:
                        port = ports
                    path_config = path.get(action)
                    if not path_config:
                        continue
                    component_url = f'http://{device.host}:{port}{path_config.endpoint}'
                    component_urls[f'{device.name}.{device_type}'] = (component_url, device.proxy_url)
                    break
    return component_urls
