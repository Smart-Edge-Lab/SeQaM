import aiohttp

from edpapi_fh_dortmund_project_emulate.co2.models import RenewableForecasts

BASE_URL = 'https://datacenter.api.windcores.cloud/api/forecast/100002'


class Co2RankService:
    @staticmethod
    async def get_co2_rank() -> float:
        async with aiohttp.ClientSession() as session:
            async with session.get(BASE_URL) as response:
                json_ = await response.json()
                forecasts = RenewableForecasts(**json_)
                return 1.0 - (float(forecasts.forecast_list[0].renewable_powered) / 8.0)
