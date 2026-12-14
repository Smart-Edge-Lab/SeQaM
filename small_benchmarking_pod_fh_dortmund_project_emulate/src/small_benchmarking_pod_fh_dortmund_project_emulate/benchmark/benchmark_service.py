import asyncio
import shlex
import string
import subprocess
import time
import random

from benchmark_common_fh_dortmund_project_emulate.data import BenchmarkPayload


def run_os_process(command_args: list[str] | str, **kwargs):
    return subprocess.Popen(command_args, **kwargs)


def run_os_process_await(command_args: list[str] | str, **kwargs):
    return run_os_process(command_args, **kwargs).communicate()


def generate_response(response_length: int) -> str:
    return ''.join([
        random.choice(string.ascii_letters)
        for _ in range(response_length)
    ])


class BenchmarkService:
    async def compute(self, payload: BenchmarkPayload) -> BenchmarkPayload:
        start = time.time()
        bash_command = f'stress-ng --cpu 0 --cpu-ops {payload.cpu_ops} --cpu-method ackermann'
        command_args = shlex.split(bash_command)
        aresponse = asyncio.to_thread(generate_response, payload.expected_response_length)
        await asyncio.to_thread(run_os_process_await, command_args=command_args)

        end = time.time()
        return payload.model_copy(
            update=dict(
                compute_time=end - start,
                body=await aresponse,
            )
        )
