import asyncio  #用于异步编程和协程调度
import json  #用于序列化/反序列化JSON数据
from pathlib import Path  #处理文件路径，跨平台友好
from typing import Awaitable  #类型标注，可以被await对象(协程对象或异步任务)

#异步文件操作库，支持async异步写入文件；避免阻塞主线程
import aiofiles

#定义日志文件路径
LOG_FILE = Path("logs/weather_log.json")

#异步写日志函数save_log
async def save_log(data: dict) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    async with aiofiles.open(LOG_FILE, "a", encoding="utf-8") as file:
        await file.write(json.dumps(data, ensure_ascii=False) + "\n")

#并发执行函数
async def gather_weather(coros: list[Awaitable]):
    return await asyncio.gather(*coros)
