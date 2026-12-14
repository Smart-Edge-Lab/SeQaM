from datetime import datetime

from pydantic import BaseModel


class RenewableForecast(BaseModel):
    ahead_hour: int
    reliability: int
    renewable_powered: int


class RenewableForecasts(BaseModel):
    determination: datetime
    forecast_list: list[RenewableForecast]
