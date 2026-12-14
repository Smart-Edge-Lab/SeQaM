import asyncio
import logging
import os
import time
from asyncio import Task
from typing import Any

import aiohttp
from kubernetes import client, config as k8s_config

from seqam_component_vocabulary_fh_dortmund_project_emulate.component_registrator_service import DEVICE_NAME, \
    DEVICE_TYPE, K8S_CLUSTER_ID
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker
from seqam_data_fh_dortmund_project_emulate import system_state
from seqam_data_fh_dortmund_project_emulate.constants import TERM_SEPERATOR
from seqam_data_fh_dortmund_project_emulate.cpu import CpuState, CpuCoreTime, CpuCoreTemperature, Cpu, CpuLoad
from seqam_data_fh_dortmund_project_emulate.memory import MemoryState
from seqam_data_fh_dortmund_project_emulate.net import NetState
from seqam_data_fh_dortmund_project_emulate.gpu import GpuState, GpuProcess
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState, GpsCoordinates, Pods

from ModuleManagement.DataModels.event import WatchDeviceEvent
from ModuleManagement.rest_utils import get_api_url
from util.psi_parser import parse_pressure

CPU_STATE_CORE_TIMES = 'cpu_state.core_times'

LAST_MEASUREMENT_TIME = 'LAST_MEASUREMENT_TIME'
PERIOD_CPU_PRESSURE_COLLECTOR = 0.2      # Period at which CPU Pressure value is updated in the system metrics unit in "seconds"

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    force=True,
)


import psutil
try:
    from pynvml import (
        nvmlInit,
        nvmlDeviceGetCount,
        nvmlDeviceGetHandleByIndex,
        nvmlDeviceGetName,
        nvmlDeviceGetMemoryInfo,
        nvmlDeviceGetUtilizationRates,
        nvmlDeviceGetComputeRunningProcesses,
        nvmlDeviceGetPowerUsage,
        nvmlDeviceGetTemperature,
        NVML_TEMPERATURE_GPU,
        nvmlShutdown
    )
    nvmlInit()
    GPU_AVAILABLE = True
except Exception as e:
    GPU_AVAILABLE = False
    logger.error(f"Error while importing pynvml: {e}")

psutil.PROCFS_PATH = os.getenv('PROCFS_PATH') or psutil.PROCFS_PATH


TIMES: dict[str, float] = {}


def get_processes() -> list[system_state.Process]:
    def get_cmd(p_info: dict[str, Any]) -> str:
        cmd_line = p_info['cmdline']
        return ' '.join(cmd_line) if cmd_line else (p_info['exe'] or p_info['name'])

    def get_cpu_times(p_info: dict[str, Any]) -> CpuCoreTime:
        cpu_times = p_info['cpu_times']
        return CpuCoreTime(
            user=cpu_times.user,
            system=cpu_times.system,
        ) if cpu_times else CpuCoreTime()

    return [
        system_state.Process(
            pid=p.info['pid'],
            parent_pid=p.info['ppid'],
            cmd=get_cmd(p.info),
            percent=p.info['cpu_percent'],
            cpu_time=get_cpu_times(p.info),
        ) for p
        in psutil.process_iter(['pid', 'ppid', 'name', 'exe', 'cmdline', 'cpu_percent', 'cpu_times'])
    ]


def get_pod_metrics() -> Pods | None:
    try:
        k8s_config.load_incluster_config()
    except Exception:
        # If we are not in K8s, we can't get pod metrics.
        return None

    v1 = client.CoreV1Api()
    node_name = os.getenv('SEQAM_DEVICE_NAME')
    if not node_name:
        return None

    try:
        pods = v1.list_pod_for_all_namespaces(field_selector=f'spec.nodeName={node_name}')
        total = len(pods.items)
        running = len([p for p in pods.items if p.status.phase == 'Running'])
        return Pods(running=running, total=total)
    except Exception as e:
        logger.error(f"Failed to list pods from K8s API: {e}")
        return None


async def get_system_state(metrics: list[str]) -> SystemState:
    def is_metric_requested(metric: str) -> bool:
        """
        Checks if a metric or any of its sub-metrics are requested.
        e.g. 'cpu_state' is requested if 'cpu_state' or 'cpu_state.core_temperatures' is in metrics.
        """
        if not metrics or (len(metrics) == 1 and not metrics[0]):
            return False  # If no metrics are specified, do not collect them.
        return any(m == metric or m.startswith(metric + '.') for m in metrics)

    def is_exact_metric_requested(metric: str) -> bool:
        if not metrics or (len(metrics) == 1 and not metrics[0]):
            return False
        return metric in metrics

    measurement_time = time.time()
    last_measurement_time = TIMES.get(LAST_MEASUREMENT_TIME, 0.0)

    temperatures = None
    def get_temperatures():
        nonlocal temperatures
        if temperatures is None:
            temperatures = psutil.sensors_temperatures()
        return temperatures

    # --- CPU State ---
    cpu_state = None
    if is_metric_requested('cpu_state'):
        core_times_t0 = scputimes_to_cpu_core_time(
            psutil.cpu_times()
        ) if is_metric_requested(CPU_STATE_CORE_TIMES) else None
        pressure_t0 = parse_pressure('cpu')
        await asyncio.sleep(PERIOD_CPU_PRESSURE_COLLECTOR)
        cpu_state = CpuState()
        if is_exact_metric_requested('cpu_state') or is_metric_requested('cpu_state.cpu'):
            cpu_state.cpu = Cpu(
                cpu_load=[
                    CpuLoad(core=core, percentage=percentage)
                    for core, percentage in enumerate(psutil.cpu_percent(percpu=True))
                ],
                t0=last_measurement_time,
                t1=measurement_time,
                t1_t0=measurement_time - last_measurement_time,
            )
        if is_metric_requested(CPU_STATE_CORE_TIMES):
            cpu_state.core_times = [
                scputimes_to_cpu_core_time(ct) for ct in psutil.cpu_times(percpu=True)
            ]
        if is_metric_requested('cpu_state.core_temperatures'):
            cpu_state.core_temperatures = [
                CpuCoreTemperature(label=ct.label, temperature=ct.current)
                for ct in get_temperatures().get('coretemp', [])
            ]

        pressure_t1 = parse_pressure('cpu')
        pressure_some_t0 = pressure_t0.get('pressure_some')
        pressure_some_t1 = pressure_t1.get('pressure_some')
        if pressure_some_t0 and pressure_some_t1:
            delta_pressure_t1 = pressure_some_t1.total - pressure_some_t0.total
            pressure_some_t1.diff200ms = delta_pressure_t1
            cpu_state.pressure_some = pressure_some_t1
        core_times_t1 = scputimes_to_cpu_core_time(
            psutil.cpu_times()
        ) if is_metric_requested(CPU_STATE_CORE_TIMES) else None
        if core_times_t0 and core_times_t1:
            cpu_state.core_times_diff200ms = CpuCoreTime(
                idle=core_times_t1.idle - core_times_t0.idle if core_times_t1.idle and core_times_t0.idle else None,
                user=core_times_t1.user - core_times_t0.user if core_times_t1.user and core_times_t0.user else None,
                system=core_times_t1.system - core_times_t0.system if core_times_t1.system and core_times_t0.system else None,
                nice=core_times_t1.nice - core_times_t0.nice if core_times_t1.nice and core_times_t0.nice else None,
                iowait=core_times_t1.iowait - core_times_t0.iowait if core_times_t1.iowait and core_times_t0.iowait else None,
                irq=core_times_t1.irq - core_times_t0.irq if core_times_t1.irq and core_times_t0.irq else None,
                softirq=core_times_t1.softirq - core_times_t0.softirq if core_times_t1.softirq and core_times_t0.softirq else None,
                steal=core_times_t1.steal - core_times_t0.steal if core_times_t1.steal and core_times_t0.steal else None,
                guest=core_times_t1.guest - core_times_t0.guest if core_times_t1.guest and core_times_t0.guest else None,
                guest_nice=core_times_t1.guest_nice - core_times_t0.guest_nice if core_times_t1.guest_nice and core_times_t0.guest_nice else None,
            )

    TIMES[LAST_MEASUREMENT_TIME] = measurement_time

    # --- Memory State ---
    memory_state = None
    if is_metric_requested('memory_state'):
        memory_args: dict[str, Any] = {}
        memory_data = psutil.virtual_memory()
        memory_args['total'] = memory_data.total
        memory_args['available'] = memory_data.available
        
        if is_metric_requested('memory_state.temperature'):
            all_sensors = [t for st in get_temperatures().values() for t in st]
            memory_sensor = next((t for t in all_sensors if t.label == 'Memory'), None)
            memory_args['temperature'] = memory_sensor.current if memory_sensor else None
        
        memory_args.update(parse_pressure('memory'))
        memory_state = MemoryState(**memory_args)

    # --- Net State ---
    net_state = None
    if is_metric_requested('net_state'):
        net_state = [
            NetState(
                nic=nic, bytes_sent=ns.bytes_sent, bytes_recv=ns.bytes_recv,
                packets_sent=ns.packets_sent, packets_recv=ns.packets_recv,
            ) for nic, ns in psutil.net_io_counters(pernic=True).items()
        ]

    # --- IO State ---
    io_state = None
    if is_metric_requested('io_state'):
        net_io_counters = psutil.net_io_counters()
        pressure_values = parse_pressure('io')
        io_state = NetState(
            nic='all', bytes_sent=net_io_counters.bytes_sent,
            bytes_recv=net_io_counters.bytes_recv,
            packets_sent=net_io_counters.packets_sent,
            packets_recv=net_io_counters.packets_recv,
            pressure_some=pressure_values.get('pressure_some'),
            pressure_full=pressure_values.get('pressure_full'),
        )

    # --- GPU State ---
    gpu_state = None
    if is_metric_requested('gpu_state') and GPU_AVAILABLE:
        gpu_state = []
        deviceCount = nvmlDeviceGetCount()
        for i in range(deviceCount):
            handle = nvmlDeviceGetHandleByIndex(i)
            name = nvmlDeviceGetName(handle)
            mem_info = nvmlDeviceGetMemoryInfo(handle)

            try:
                util_info = nvmlDeviceGetUtilizationRates(handle)
                gpu_util = util_info.gpu
                mem_util = util_info.memory
            except:
                gpu_util = None
                mem_util = None

            try:
                processes = nvmlDeviceGetComputeRunningProcesses(handle)
                processes = [
                    GpuProcess(
                        pid=p.pid,
                        used_gpu_memory=p.usedGpuMemory if p.usedGpuMemory is not None else None,
                        gpu_instance_id=p.gpuInstanceId,
                        compute_instance_id=p.computeInstanceId
                    )
                    for p in processes
                ]
            except:
                processes = None

            power_usage = (
                nvmlDeviceGetPowerUsage(handle) / 1000
                if nvmlDeviceGetPowerUsage(handle)
                else None
            )
            temperature = (
                nvmlDeviceGetTemperature(handle, NVML_TEMPERATURE_GPU)
                if nvmlDeviceGetTemperature(handle, NVML_TEMPERATURE_GPU)
                else None
            )
            gpu_state.append(GpuState(
                index=i, name=name, total_memory=mem_info.total,
                free_memory=mem_info.free, used_memory=mem_info.used,
                gpu_utilization=gpu_util, memory_utilization=mem_util,
                power_usage=power_usage, temperature=temperature,
                processes=processes,
            ))

    # --- GPS Coordinates ---
    gps_coordinates = None
    if is_metric_requested('gps_coordinates'):
        try:
            gps_endpoint_url = os.getenv("GPS_ENDPOINT")
            if not gps_endpoint_url:
                raise ValueError("GPS_ENDPOINT environment variable not set")
            timeout = aiohttp.ClientTimeout(total=5)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(gps_endpoint_url) as gps_endpoint_response:
                    gps_endpoint_response.raise_for_status()
                    gps_endpoint_response_json = await gps_endpoint_response.json()

            gps_data = gps_endpoint_response_json.get("GPS", {})

            latitude = gps_data.get("latitude")
            longitude = gps_data.get("longitude")
            altitude_m = gps_data.get("altitude_m")
            is_valid_fix = gps_data.get("is_valid_fix")
            speed_kmh_filtered = gps_data.get("speed_kmh_filtered")
            speed_kmh_raw = gps_data.get("speed_kmh_raw")
            pc_time = gps_data.get("pc_time")

            if latitude is None or longitude is None:
                raise ValueError("Missing GPS coordinates")

            gps_coordinates = GpsCoordinates(
                latitude=latitude,
                longitude=longitude,
                altitude_m=altitude_m,
                is_valid_fix=is_valid_fix,
                speed_kmh_filtered=speed_kmh_filtered,
                speed_kmh_raw=speed_kmh_raw,
                pc_time=pc_time
            )

        except asyncio.TimeoutError:
            logger.error("GPS request timed out for endpoint %s", gps_endpoint_url)
        except aiohttp.ClientError as e:
            logger.error("GPS request failed: %s", e)
        except aiohttp.ClientResponseError as e:
            logger.error("GPS HTTP error: %s", e)
        except ValueError as e:
            logger.error("GPS data failed: %s", e)
        except Exception:
            logger.exception("Unexpected GPS Error")


    # --- Processes ---
    processes = get_processes() if is_metric_requested('processes') else None

    # --- Pods ---
    pods = get_pod_metrics() if is_metric_requested('pods') else None

    return SystemState(
        host=f'{DEVICE_NAME}.{DEVICE_TYPE}' if DEVICE_NAME and DEVICE_TYPE else None,
        cluster_id=K8S_CLUSTER_ID,
        time=measurement_time,
        cpu_state=cpu_state,
        memory_state=memory_state,
        net_state=net_state,
        io_state=io_state,
        gpu_state=gpu_state,
        processes=processes,
        gps_coordinates=gps_coordinates,
        pods=pods,
    )


def scputimes_to_cpu_core_time(ct: tuple) -> CpuCoreTime:
    return CpuCoreTime(
        idle=getattr(ct, "idle", 0.0), user=getattr(ct, "user", 0.0),
        system=getattr(ct, "system", 0.0), nice=getattr(ct, "nice", 0.0),
        iowait=getattr(ct, "iowait", 0.0), irq=getattr(ct, "irq", 0.0),
        softirq=getattr(ct, "softirq", 0.0), steal=getattr(ct, "steal", 0.0),
        guest=getattr(ct, "guest", 0.0), guest_nice=getattr(ct, "guest_nice", 0.0),
    )


class CpuMetricsCollector(BackgroundAsyncWorker):
    _task: Task[None] | None = None

    CPU_METRIC_INTERVAL = float(os.getenv('CPU_METRIC_INTERVAL') or 1)
    metrics: list[str] = []
    running: bool = True
    event: WatchDeviceEvent | None = None

    @classmethod
    async def _collect_metrics(cls) -> None:
        while cls.running:
            system_state = await get_system_state(cls.metrics)
            async with aiohttp.ClientSession() as session:
                await session.post(
                    get_api_url('/metrics'),
                    json=system_state.model_dump_without_time(),
                    ssl=False,
                )
            time_after = time.time()
            await asyncio.sleep(
                max(
                    0.0,
                    cls.CPU_METRIC_INTERVAL - (time_after - system_state.time),
                )
            )

    @classmethod
    def cancel(cls):
        if cls._task:
            cls._task.cancel()
            cls._task = None

    @classmethod
    def stop(cls):
        cls.running = False
        cls.event = None
        cls.cancel()

    @classmethod
    def update_watcher(cls, event: WatchDeviceEvent) -> None:
        cls.event = event
        cls.CPU_METRIC_INTERVAL = event.interval / 1000.0
        cls.metrics = (event.metrics or '').split(TERM_SEPERATOR)
        cls.running = True
        cls.cancel()

    @classmethod
    async def collect_metrics(cls):
        while True:
            cls._task = asyncio.create_task(
                cls._collect_metrics()
            ) if cls.running else asyncio.sleep(1)
            try:
                await cls._task
            except asyncio.CancelledError as e:
                if cls.running:
                    logger.error(
                        'Restart metrics collection with new '
                        f'interval {cls.CPU_METRIC_INTERVAL} and metrics {cls.metrics}: {e}'
                    )
                else:
                    logger.error('Stop metrics collection')
            except Exception as e:
                logger.error(f'Failed to collect metrics: {e}')
            await asyncio.sleep(1)  # We do this sleep only when the
            # task `cls._task` collecting metrics is canceled
            # so better sleep only one second as the configured
            # `CPU_METRIC_INTERVAL` can be several days.
            # Habteg knows what is it about ;)

    @classmethod
    def shutdown(cls) -> None:
        if GPU_AVAILABLE:
            nvmlShutdown()
