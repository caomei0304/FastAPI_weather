import logging  #用于记录日志(异常，调试信息等)
from typing import List  #用于类型标注，告诉FastAPI返回列表

from fastapi import BackgroundTasks, FastAPI  #BackgroundTasks用于异步后台任务(写日志等，不阻塞请求)；FastAPI创建应用实例
from fastapi.middleware.cors import CORSMiddleware  #支持跨域请求(前端浏览器可以访问)
from fastapi.responses import JSONResponse  #自定义返回json响应，方便处理异常

#以下都是自定义的模块的导入
from models import MultiCityRequest, WeatherResponse
from services import fetch_weather
from utils import gather_weather, save_log

#用于记录全局异常或调试信息
logger = logging.getLogger(__name__)
#FastAPI实例
app = FastAPI(title="Async Weather Query API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,  #支持cookie
    allow_methods=["*"],  #支持所有http方法(GET/POST/PUT/DELETE)
    allow_headers=["*"],  #支持自定义header
)

#装饰器注册异常处理
#捕获所有未处理的异常；定义异步处理函数；写异常日志，包含堆栈信息；返回标准JSON响应给客户端。
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.exception("Unhandled exception while processing %s", request.url.path)
    return JSONResponse(status_code=500, content={"error": str(exc)})

#根路由 / 提供服务状态信息和API文档和示例入口，供用户快速查看和测试
@app.get("/")
async def read_root():
    return {
        "message": "FastAPI weather service is running.",
        "docs": "/docs",
        "single_city_example": "/weather?city=南京市玄武区",
        "multi_city_endpoint": "/weather/multi",
    }

#装饰器的功能：实现URL与get_weather函数的连接和此装饰器下的函数功能
#单城市天气查询 /weather (GET)
#注册路由:http get方法，对应路径/weather
@app.get("/weather", response_model=WeatherResponse)
async def get_weather(city: str, background_tasks: BackgroundTasks):
    weather = await fetch_weather(city)
    #background_tasks是对象，add_task是background_tasks对象里面的一分方法。
    #weather.model_dump()将返回结果值转换成字典，存入log日志文件中。
    background_tasks.add_task(save_log, weather.model_dump())
    return weather

#多城市天气查询 /weather/multi (POST)
#注册路由：http post方法，对应路径/weather/multi
@app.post("/weather/multi", response_model=List[WeatherResponse])
async def get_multi_weather(req: MultiCityRequest, background_tasks: BackgroundTasks):
    coros = [fetch_weather(city) for city in req.cities]
    results = await gather_weather(coros)
    for result in results:
        background_tasks.add_task(save_log, result.model_dump())
    return results
