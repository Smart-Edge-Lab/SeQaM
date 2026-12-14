import os
import re
from threading import Thread

from ModuleManagement.DataModels.event import Event, GenerateNetworkLoadEvent
from ModuleManagement.stress_utils import apply_stress
from ModuleManagement.unit_utils import get_time_in_seconds

ROOT_PATH = os.path.abspath(os.path.dirname(__file__))


def extract_number_from_name(input_string):
    match = re.search(r'\d+$', input_string)
    if match:
        return int(match.group())
    else:
        return None


def network_stress_command(data: Event) -> str:
    if not isinstance(data, GenerateNetworkLoadEvent):
        return ''
    load = int(data.load)
    time = data.time
    router_name = data.src_device_name
    interface = data.interface
    load_client_name = extract_number_from_name(router_name)
    time_in_seconds = get_time_in_seconds(time)

    if load_client_name is not None:
        print(
            f"LOAD INVOKER: Load is:  {load} Mbps Time is: {time_in_seconds} seconds in Router {router_name} {interface}")
        psath = os.path.join(ROOT_PATH, 'Modules', 'EventManager', 'Networking', 'Implementer', 'manageLoad.sh')
        print(psath)
        return f'{psath} {load} {time_in_seconds} {load_client_name}'
    else:
        print(
            f"LOAD INVOKER: Load client for Router {router_name} {interface} cannot be determined. Numbers must match"
        )
        return ''


def network_stress_command_for_custom_destination(data: Event) -> str:
    if not isinstance(data, GenerateNetworkLoadEvent):
        return ''
    load = int(data.load)
    time = data.time
    time_in_seconds = get_time_in_seconds(time)

    return (
        f'iperf3 -c {data.hidden_destination_host} {"-u" if data.udp else ""} -b{load}M -t {time_in_seconds} --timestamps '
        f'--logfile iperfLog-{data.hidden_destination_host}.txt'
    )


def invoke_network_load(event: GenerateNetworkLoadEvent) -> list[str]:
    if event.hidden_destination_host:
        return apply_stress(event, network_stress_command_for_custom_destination, do_shlex=True)
    else:
        return apply_stress(event, network_stress_command, do_shlex=False, shell=True)
