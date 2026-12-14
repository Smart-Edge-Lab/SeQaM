import os
import shlex
import subprocess
import sys


ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_PATH)


from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import FileDistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import ComponentType


SEQAM_DOCKER_COMPOSE_TREE_DIR = 'seqam-docker-compose-tree'
BARE_COMPOSES_DIR = os.getenv('BARE_COMPOSES_DIR') or os.path.join(ROOT_PATH, '..')
TEMPLATES = {
    ComponentType.network_event_manager: 'seqam-network-event-manager.template.yaml',
    ComponentType.distributed_event_manager: 'seqam-distributed-event-manager.template.yaml',
    ComponentType.benchmark_agent: 'seqam-benchmark-agent.template.yaml',
    ComponentType.benchmark_client: 'seqam-benchmark-client.template.yaml',
    ComponentType.net_spy: 'seqam-net-spy-template.yaml',
    ComponentType.local_resource_fetcher: 'seqam-local-resource-fetcher.template.yaml',
}


def run_os_process(command_args: list[str] | str, **kwargs):
    return subprocess.Popen(command_args, **kwargs)


def run_os_process_await(command_args: list[str] | str, **kwargs) -> tuple[str, str]:
    return run_os_process(command_args, **kwargs).communicate()


if __name__ == "__main__":
    my_env = os.environ.copy()
    os.chdir(BARE_COMPOSES_DIR)
    distributed_endpoint_generator = FileDistributedEndpointGenerator()
    for device_type, device_list in distributed_endpoint_generator.get_distributed().items():
        for device in device_list:
            print(f'Generating docker compose tree for {device}')
            component_types = (
                device.component_type
                if isinstance(device.component_type, list)
                else [device.component_type]
            )
            device_ports = (
                device.port
                if isinstance(device.port, list)
                else [device.port]
            )
            device_name = device.name
            device_dir = os.path.join(SEQAM_DOCKER_COMPOSE_TREE_DIR, device_type, device_name)
            os.makedirs(device_dir, exist_ok=True)
            with open(os.path.join(device_dir, 'docker-compose.yaml'), 'w') as fd:
                fd.write('services:\n')
            for i, component_type in enumerate(component_types):
                template = TEMPLATES.get(component_type)
                if not template:
                    continue
                my_env['_SEQAM_TEMPLATE'] = template
                my_env['_SEQAM_DEVICE_DIR'] = device_dir
                my_env['SEQAM_DEVICE_TYPE'] = device_type
                my_env['SEQAM_DEVICE_NAME'] = device_name
                my_env['SEQAM_DEVICE_HOST'] = device.host or ''
                my_env['SEQAM_PROXY_URL'] = device.proxy_url or ''
                if device.co2_rank is not None:
                    my_env['SEQAM_DEVICE_CO2_RANK'] = str(device.co2_rank)
                else:
                    my_env.pop('SEQAM_DEVICE_CO2_RANK', None)
                if device_ports:
                    my_env['SEQAM_COMPONENT_PORT'] = str(device_ports[i])
                res = run_os_process_await(
                    shlex.split('./subenv_helper.sh'), env=my_env, shell=True
                )

                if component_type == ComponentType.distributed_event_manager:
                    print(f"Generating prometheus-agent.yml for {device_name}")
                    prometheus_template = "prometheus-agent.yml.template"
                    prometheus_output = os.path.join(device_dir, "prometheus-agent.yml")
                    # Use envsubst to generate the config file from template
                    with open(prometheus_output, "w") as out_f:
                        subprocess.run(
                            ["envsubst"],
                            input=open(os.path.join("templates", prometheus_template), "rb").read(),
                            stdout=out_f,
                            env=my_env
                        )
