import logging
import shlex
import subprocess
import time
import os
import signal
import json
import asyncio
from typing import Callable, Sequence, AnyStr

from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from ModuleManagement.DataModels.event import Event
from ModuleManagement.otlp_utils import OnlyTracer, EXPERIMENT_DISPATCHER_SERVICE_NAME
from ModuleManagement.DataModels.event import StressMode
from ModuleManagement.console import output_to_console
from seqam_data_fh_dortmund_project_emulate.span import Span
from seqam_data_fh_dortmund_project_emulate.api_util import api_post


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


_tracked_processes: list[subprocess.Popen] = []


def run_os_process(command_args: list[str] | str, **kwargs):
    print(command_args)
    # Use start_new_session to create a new process group for the subprocess
    if 'start_new_session' not in kwargs:
        kwargs['start_new_session'] = True
    process = subprocess.Popen(command_args, **kwargs)
    _tracked_processes.append(process)
    return process


def kill_all_processes():
    logger.info(f"Killing {len(_tracked_processes)} tracked processes and their groups.")
    for process in _tracked_processes:
        if process.poll() is None:
            try:
                # Kill the entire process group
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                process.wait(timeout=5)
            except Exception as e:
                logger.error(f"Error killing process group for {process.pid}: {e}")
                try:
                    process.kill()
                except:
                    pass
    _tracked_processes.clear()


def run_os_process_await(command_args: list[str] | str, **kwargs) -> tuple[AnyStr, AnyStr]:
    return run_os_process(command_args, **kwargs).communicate()


def _submit_span_via_http(name: str, start_time_ns: int, trace_id: int, span_id: int, parent_span_id: int | None = None):
    span = Span(
        app_name=EXPERIMENT_DISPATCHER_SERVICE_NAME,
        trace_id=format(trace_id, '032x'),
        parent_span_id=format(parent_span_id, '016x') if parent_span_id else None,
        span_id=format(span_id, '016x'),
        name=name,
        timestamp=start_time_ns // 1000000,
        duration=(time.time_ns() - start_time_ns) // 1000000,
        tags={}
    )
    try:
        async def do_post():
            await api_post("/spans", span.model_dump())
        
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                asyncio.run_coroutine_threadsafe(do_post(), loop)
            else:
                asyncio.run(do_post())
        except RuntimeError:
            asyncio.run(do_post())
    except Exception as e:
        logger.error(f"Failed to submit span via HTTP: {e}")


def run_event_command(sub_events: Sequence[Event], cmd_from_event: Callable[[Event], str], event: Event, do_shlex: bool, **kwargs) -> list[str]:
    from seqam_component_vocabulary_fh_dortmund_project_emulate.component_registrator_service import (
        DEVICE_TYPE,
        DEVICE_NAME
    )

    def _run_without_context() -> list[str]:
        output: list[str] = []
        for se in sub_events:
            cmd = cmd_from_event(se)
            output_to_console(f'{DEVICE_NAME}.{DEVICE_TYPE}', cmd)
            time_before = time.time()
            start_time_ns = time.time_ns()
            stdout, stderr = run_os_process_await(shlex.split(cmd) if do_shlex else cmd, **kwargs)
            output.append(f'{stdout}, {stderr}')
            time_after = time.time()
            if os.getenv("SPAN_SERVICE_TYPE") == "kafka":
                 _submit_span_via_http(cmd, start_time_ns, 0, 0)

            output_to_console(f'{DEVICE_NAME}.{DEVICE_TYPE}', f'{cmd} took {time_after - time_before} seconds')
        return output

    def _run_with_context() -> list[str]:
        output: list[str] = []
        ctx = TraceContextTextMapPropagator().extract(carrier=event.experiment_context)
        if getattr(event, 'mode', None) in [StressMode.increasing, StressMode.decreasing, StressMode.random]:
            for se in sub_events:
                cmd = cmd_from_event(se)
                start_time_ns = time.time_ns()
                with OnlyTracer.get().start_as_current_span(se.get_console_command(), context=ctx) as otel_span:
                    stdout, stderr = run_os_process_await(shlex.split(cmd) if do_shlex else cmd, **kwargs)
                    output.append(f'{stdout}, {stderr}')
                if os.getenv("SPAN_SERVICE_TYPE") == "kafka":
                    span_ctx = otel_span.get_span_context()
                    parent_span_id = otel_span.parent.span_id if hasattr(otel_span, 'parent') and otel_span.parent else None
                    _submit_span_via_http(se.get_console_command(), start_time_ns, span_ctx.trace_id, span_ctx.span_id, parent_span_id)
            return output
        else:
            start_time_ns = time.time_ns()
            with OnlyTracer.get().start_as_current_span(event.get_console_command(), context=ctx) as otel_span:
                res = _run_without_context()
            if os.getenv("SPAN_SERVICE_TYPE") == "kafka":
                span_ctx = otel_span.get_span_context()
                parent_span_id = otel_span.parent.span_id if hasattr(otel_span, 'parent') and otel_span.parent else None
                _submit_span_via_http(event.get_console_command(), start_time_ns, span_ctx.trace_id, span_ctx.span_id, parent_span_id)
            return res

    output = _run_with_context() if event.experiment_context else _run_without_context()
    return output
