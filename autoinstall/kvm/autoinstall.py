from enum import Enum
import os
import shlex
import subprocess
import sys
import time


UBUNTU_SERVER_ISO = os.getenv('UBUNTU_SERVER_ISO')
UBUNTU_DESKTOP_ISO = os.getenv('UBUNTU_DESKTOP_ISO')
PLATFORM_BIN_DISTRIB = os.getenv('PLATFORM_BIN_DISTRIB')
PLATFORM_BIN_DISTRIB_PATH = os.getenv('PLATFORM_BIN_DISTRIB_PATH')
PLATFROM_FOLDER = os.getenv('PLATFROM_FOLDER')
SSH_USER = os.getenv('SSH_USER')
ROME_DEMO_DISTRIB = os.getenv('ROME_DEMO_DISTRIB')
ROME_DEMO_DISTRIB_PATH = os.getenv('ROME_DEMO_DISTRIB_PATH')
ROME_DEMO_FOLDER = os.getenv('ROME_DEMO_FOLDER')
ROME_DEMO_SERVER_IMAGE = os.getenv('ROME_DEMO_SERVER_IMAGE')


def deploy_central_component(central_ip: str):
    if Properties.run_type == RunType.deploy:
        run_ssh(central_ip, f'mkdir -p {PLATFROM_FOLDER}')
        run_scp(PLATFORM_BIN_DISTRIB_PATH, central_ip, PLATFROM_FOLDER)
        run_scp('deploy/deploy-central-component-0.sh', central_ip)
        run_ssh(central_ip, f'./deploy-central-component-0.sh "{PLATFORM_BIN_DISTRIB}" "{PLATFROM_FOLDER}"')
        run_scp('deploy/deploy-central-component-1.sh', central_ip)
        run_ssh(central_ip, f'./deploy-central-component-1.sh "{central_ip}" "{PLATFROM_FOLDER}"')
    if Properties.run_type in (RunType.deploy, RunType.up):
        run_ssh(central_ip, 'cd signoz/deploy/docker && docker compose up -d')
        run_ssh(central_ip, f'cd {PLATFROM_FOLDER}/bare-composes/seqam-central && docker compose up -d')


def deploy_app_client(vm_ip: str):
    if Properties.run_type == RunType.deploy:
        central_ip = install_docker_on_vm(vm_ip)
        install_distributed_manager_on_vm(central_ip, vm_ip)
        deploy_component_docker_compose(central_ip, vm_ip, 'ue', 'app-client')
        run_ssh(vm_ip, f'mkdir -p {ROME_DEMO_FOLDER}')
        run_scp(ROME_DEMO_DISTRIB_PATH, vm_ip, ROME_DEMO_FOLDER)
        run_ssh(vm_ip, f'cd {ROME_DEMO_FOLDER} && tar zxvf {ROME_DEMO_DISTRIB}')
        server_ip = VM_IPs['server']
        with open('rome-demo.config.sh', 'w') as file:
            for y in map(lambda x: x.strip(),
                f'''
                GUI=TRUE
                OTLP_HOST="{central_ip}:4317"
                SEQAM_API_URL="{central_ip}:8000"
                SERVER_URL="http://{server_ip}:5001"
                '''.split('\n')):
                file.write(f'{y}\n')
        run_scp('rome-demo.config.sh', vm_ip, f'{ROME_DEMO_FOLDER}/client_app/config.sh')
    if Properties.run_type in (RunType.deploy, RunType.up):
        start_component(vm_ip, 'app-client')
        # run_ssh(vm_ip, f'nohup ./{ROME_DEMO_FOLDER}/client_app/run-client.sh')


def deploy_app_server(vm_ip: str):
    if Properties.run_type == RunType.deploy:
        central_ip = install_docker_on_vm(vm_ip)
        install_distributed_manager_on_vm(central_ip, vm_ip)
        deploy_component_docker_compose(central_ip, vm_ip, 'server', 'app-server')
        run_scp(
            f'{SSH_USER}@{central_ip}:{PLATFROM_FOLDER}/bare-composes/rome-demo/',
            vm_ip
        )
        run_scp(
            ROME_DEMO_SERVER_IMAGE,
            vm_ip,
            'rome-demo'
        )
        run_ssh(vm_ip, './load-image.sh rome-demo/rome-demo.tar.gz && rm rome-demo/rome-demo.tar.gz')
    if Properties.run_type in (RunType.deploy, RunType.up):
        start_component(vm_ip, 'app-server')
        run_ssh(vm_ip, 'cd rome-demo; docker compose up -d')


def deploy_load_client(vm_ip: str):
    if Properties.run_type == RunType.deploy:
        central_ip = install_docker_on_vm(vm_ip)
        install_network_manager_on_vm(central_ip, vm_ip)
        deploy_component_docker_compose(central_ip, vm_ip, 'ue', 'load-client')
    if Properties.run_type in (RunType.deploy, RunType.up):
        start_component(vm_ip, 'load-client')


def deploy_load_server(vm_ip: str):
    if Properties.run_type == RunType.deploy:
        central_ip = install_docker_on_vm(vm_ip)
        install_network_manager_on_vm(central_ip, vm_ip)
        deploy_component_docker_compose(central_ip, vm_ip, 'server', 'load-server')
    if Properties.run_type in (RunType.deploy, RunType.up):
        start_component(vm_ip, 'load-server')


VMs = {
    'seqam-central': {
        'deploy': [deploy_central_component],
        'os': UBUNTU_SERVER_ISO,
        'disk': '80G',
        'mem': 4096,
        'cpus': 4,
    },
    'server': {
        'deploy': [deploy_app_server, deploy_load_server],
        'os': UBUNTU_SERVER_ISO,
        'disk': '80G',
        'mem': 4096,
        'cpus': 4,
    },
    'client': {
        'deploy': [deploy_app_client, deploy_load_client],
        'os': UBUNTU_DESKTOP_ISO,
        'disk': '80G',
        'mem': 4096,
        'cpus': 4,
    },
}


def start_component(vm_ip: str, device_name: str):
    run_ssh(vm_ip, f"cd {device_name}; docker compose up -d")


def deploy_component_docker_compose(central_ip: str, vm_ip: str, device_type: str, device_name: str):
    run_scp(
        f'{SSH_USER}@{central_ip}:{PLATFROM_FOLDER}/bare-composes/seqam-docker-compose-tree/{device_type}/{device_name}',
        vm_ip
    )


def install_distributed_manager_on_vm(central_ip, vm_ip):
    run_scp(
        f'{SSH_USER}@{central_ip}:{PLATFROM_FOLDER}/bare-composes/seqam-distributed-event-manager',
        vm_ip
    )
    run_ssh(vm_ip, './load-image.sh seqam-distributed-event-manager/seqam-distributed-event-manager.tar.gz')


def install_network_manager_on_vm(central_ip: str, vm_ip: str):
    run_scp(
        f'{SSH_USER}@{central_ip}:{PLATFROM_FOLDER}/bare-composes/seqam-network-event-manager',
        vm_ip
    )
    run_ssh(vm_ip, './load-image.sh seqam-network-event-manager/seqam-network-event-manager.tar.gz')


def install_docker_on_vm(vm_ip: str):
    central_ip = get_seqam_central_ip()
    run_scp(
        f'{SSH_USER}@{central_ip}:{PLATFROM_FOLDER}/scripts/install-docker.sh',
        vm_ip
    )
    run_ssh(vm_ip, 'docker || ./install-docker.sh')
    run_scp(
        f'{SSH_USER}@{central_ip}:{PLATFROM_FOLDER}/bare-composes/load-image.sh',
        vm_ip
    )
    return central_ip


def get_seqam_central_ip() -> str:
    return VM_IPs['seqam-central']


VM_IPs = {}


def run_cmd(cmd: str, **kwargs):
    return subprocess.run(
        shlex.split(
            cmd
        ), **kwargs
    )


def run_cmd_with_res(cmd: str):
    return run_cmd(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    )


def get_vm_ip(vm_name: str) -> str | None:
    result = run_cmd_with_res(
        f'virsh domifaddr --domain "{vm_name}" --source agent'
    )
    for line in result.stdout.splitlines():
        if "ipv4" in line and 'lo' not in line:
            parts = line.split()
            ip = parts[-1].split("/")[0]
            return ip
    return None


# Retrieve VM IP address via libvirt guest agent
def get_vm_ip_with_retries(vm_name: str, timeout: int=300):
    start = time.time()
    while time.time() - start < timeout:
        vm_ip = get_vm_ip(vm_name)
        if vm_ip:
            return vm_ip
        time.sleep(5)
    raise TimeoutError("Timed out waiting for VM IP")


def run_ssh(vm_ip: str, command: str):
    run_cmd(
        f"ssh {SSH_USER}@{vm_ip} "
        "-o StrictHostKeyChecking=no "
        f'{command}', check=True
    )


def run_scp(source: str, vm_ip: str, destination: str = ''):
    run_cmd(
        "scp -o StrictHostKeyChecking=no -r "
        f"{source} {SSH_USER}@{vm_ip}:{destination}", 
        check=True
    )


class RunType(str, Enum):
    deploy = 'deploy'
    up = 'up'
    down = 'down'


class Properties:
    run_type: RunType


def advertise_vm(vm_name: str, vm_ip: str):
    print(f'You can ssh to {vm_name} using ssh {SSH_USER}@{vm_ip}')
    with open('machine-ips.txt', 'a') as file:
        file.write(f"{vm_ip}\t{vm_name}\n")


if __name__ == '__main__':
    Properties.run_type = RunType(sys.argv[1])
    ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__)))
    os.chdir(ROOT_PATH)
    for vm_name, details in VMs.items():
        print(f'*** {vm_name} ***')
        vm_ip = get_vm_ip(vm_name)
        if not vm_ip and Properties.run_type == RunType.deploy:
            os_iso = details['os']
            disk_size = details['disk']
            memory_size = details['mem']
            cpus = details['cpus']
            run_cmd(
                f'./gimme-ubuntu.sh "{vm_name}" "{os_iso}" "{disk_size}" "{memory_size}" "{cpus}"'
            )
            vm_ip = get_vm_ip_with_retries(vm_name)
        elif Properties.run_type == RunType.up:
            run_cmd(f'virsh start {vm_name}')
            vm_ip = get_vm_ip_with_retries(vm_name)
        elif vm_ip and Properties.run_type == RunType.down:
            run_ssh(vm_ip, 'sudo poweroff')
            continue
        advertise_vm(vm_name, vm_ip)
        run_cmd(
            f'gnome-terminal -- ssh {SSH_USER}@{vm_ip} -o StrictHostKeyChecking=no'
        )
        VM_IPs[vm_name] = vm_ip
        deploy_funs = details.get('deploy')
        if deploy_funs:
            for deploy_fun in deploy_funs:
                deploy_fun(vm_ip)
    print(VM_IPs)
