#Pydantic是一个python数据校验和设置库
from pydantic import BaseModel


class WeatherResponse(BaseModel):
    province: str
    city: str
    adcode: str
    weather: str
    temperature: float
    humidity: int
    wind_direction: str
    wind_power: str
    report_time: str


class MultiCityRequest(BaseModel):
    cities: list[str]
