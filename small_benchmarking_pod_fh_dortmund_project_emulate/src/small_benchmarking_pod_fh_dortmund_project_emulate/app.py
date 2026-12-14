import asyncio
import os
import sys

import uvicorn
from fastapi import FastAPI


ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_PATH)


from seqam_component_vocabulary_fh_dortmund_project_emulate.component_registrator_service import RegistratorService
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import ComponentType
from small_benchmarking_pod_fh_dortmund_project_emulate.benchmark.benchmark_service import BenchmarkService
from benchmark_common_fh_dortmund_project_emulate.data import BenchmarkPayload


COMPONENT_PORT = int(os.getenv('SEQAM_COMPONENT_PORT', 8081))
benchmark_service = BenchmarkService()
registrator = RegistratorService(ComponentType.benchmark_agent, COMPONENT_PORT)


app = FastAPI(
    title='small_benchmarking_pod_fh_dortmund_project_emulate',
    version=os.getenv('VERSION', '0.0.0'),
)


@app.post('/benchmark')
async def benchmark(payload: BenchmarkPayload) -> BenchmarkPayload:
    return await benchmark_service.compute(payload)


@app.on_event("startup")
async def startup() -> None:
    await registrator.register_me()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=COMPONENT_PORT)
