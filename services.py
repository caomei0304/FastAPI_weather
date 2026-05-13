import httpx  #发送http请求，接收响应
from fastapi import HTTPException  #在FastAPI路由中抛出HTTP错误响应

from models import WeatherResponse

API_KEY = "PASTE_YOUR_AMAP_KEY_HERE"
WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"
DISTRICT_URL = "https://restapi.amap.com/v3/config/district"
#高德地图返回的行政区名称常见后缀，在处理城市名称或行政区数据时，去掉后缀，提取标准城市名。
#eg：南京市玄武区 -> 去掉区 -> 南京市玄武
ADMIN_SUFFIXES = (
    "\u7279\u522b\u884c\u653f\u533a",
    "\u81ea\u6cbb\u533a",
    "\u81ea\u6cbb\u5dde",
    "\u5730\u533a",
    "\u57ce\u533a",
    "\u7701",
    "\u5e02",
    "\u533a",
    "\u53bf",
    "\u76df",
)

#检查高德地图API Key是否正确设置。
def get_api_key() -> str:
    if not API_KEY or API_KEY == "PASTE_YOUR_AMAP_KEY_HERE":
        raise RuntimeError("Please set API_KEY in services.py")
    return API_KEY.strip()

#_表示内部函数，不打算被外部直接调用
#去掉城市或区县名称，空格，特殊符号和行政区后缀，返回标准化字符串以便统一管理。
def _normalize_name(name: str) -> str:
    normalized = (
        name.strip()  #去掉首尾空格
        .replace(" ", "")  #去掉普通空格
        .replace("\u3000", "")  #去掉中文全角空格，\u3000是Unicode编码表示的字符
        .replace("/", "")  #去掉斜杠
        .replace("\\", "")  #去掉反斜杠
    )
    for suffix in ADMIN_SUFFIXES:
        if normalized.endswith(suffix):
            normalized = normalized[: -len(suffix)]
            break
    return normalized

#_表示内部函数，不打算被外部直接调用
#region_name: str：输入城市或行政区名称；list[str]：生成的关键词列表。
def _build_keyword_candidates(region_name: str) -> list[str]:
    #清理输入的字符串
    cleaned = region_name.strip().replace(" ", "").replace("\u3000", "")
    if not cleaned:
        return []
    #分割行政区后缀
    segments: list[str] = []
    remaining = cleaned
    for suffix in ADMIN_SUFFIXES:
        remaining = remaining.replace(suffix, f"{suffix}|")
    for part in remaining.split("|"):
        part = part.strip()
        if part:
            segments.append(part)
    #没有匹配到后缀的情况
    if not segments:
        segments = [cleaned]
    #初始化候选列表
    candidates: list[str] = [cleaned]
    #生成片段组合
    #后缀组合(从index到末尾)
    for index in range(len(segments)):
        candidates.append("".join(segments[index:]))
    #前缀组合(从开头到index)
    for index in range(1, len(segments) + 1):
        candidates.append("".join(segments[:index]))
    #将单独的片段页加入列表
    candidates.extend(segments)

    #去重处理，set去掉重复关键词，depued生成最终的候选列表。
    deduped: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        if candidate and candidate not in seen:
            seen.add(candidate)
            deduped.append(candidate)
    return deduped

#_表示内部函数，不打算被外部函数直接调用
#从行政区列表里选出最合适匹配的城市/区/省
def _pick_best_district_match(districts: list[dict], city_name: str) -> dict | None:
    normalized_name = _normalize_name(city_name)
    preferred_levels = {"district": 0, "city": 1, "province": 2}

    exact_matches = [
        district
        for district in districts
        if _normalize_name(district.get("name", "")) == normalized_name
    ]
    candidates = exact_matches or districts

    if not candidates:
        return None

    return min(candidates, key=lambda item: preferred_levels.get(item.get("level", ""), 99))

#根据城市命调用高德行政区API获得adcode代码。
async def resolve_adcode(city_name: str, client: httpx.AsyncClient) -> dict:
    api_key = get_api_key()
    for keyword in _build_keyword_candidates(city_name):
        params = {
            "key": api_key,
            "keywords": keyword,  #当前尝试的候选城市/区名
            "subdistrict": 0,  #0表示只返回当前行政区，不返回下级区
            "extensions": "base",  #只返回基础信息
            "output": "JSON",  #返回JSON格式
        }
        #异步发GET请求到高德行政区查询API
        #如果返回状态码不是2XX，会抛出异常
        response = await client.get(DISTRICT_URL, params=params)
        response.raise_for_status()
        #将响应内容转换成python字典
        data = response.json()

        #高德API返回的行政区信息列表
        districts = data.get("districts") or []
        #API调用失败 or 为空，尝试下一候选关键字
        if data.get("status") != "1" or not districts:
            continue

        #精确匹配最佳行政区
        match = _pick_best_district_match(districts, keyword)
        if match:
            return match

    raise HTTPException(status_code=404, detail=f"Could not resolve adcode for city: {city_name}")

#
async def fetch_weather(city_name: str) -> WeatherResponse:
    #设置请求超时时间为10s；async with保证请求结束后资源自动释放。
    async with httpx.AsyncClient(timeout=10.0) as client:
        district = await resolve_adcode(city_name, client)
        weather_params = {
            "key": get_api_key(),
            "city": district["adcode"],
            "extensions": "base",
            "output": "JSON",
        }
        response = await client.get(WEATHER_URL, params=weather_params)

    response.raise_for_status()
    data = response.json()
    lives = data.get("lives") or []

    if data.get("status") != "1" or not lives:
        raise HTTPException(
            status_code=502,
            detail=f"AMap weather API error: {data.get('info', 'unknown error')}",
        )

    live = lives[0]
    return WeatherResponse(
        province=live.get("province", district.get("name", city_name)),
        city=live.get("city", city_name),
        adcode=live.get("adcode", district["adcode"]),
        weather=live.get("weather", "Unknown"),
        temperature=float(live.get("temperature", 0)),
        humidity=int(float(live.get("humidity", 0))),
        wind_direction=live.get("winddirection", ""),
        wind_power=live.get("windpower", ""),
        report_time=live.get("reporttime", ""),
    )
