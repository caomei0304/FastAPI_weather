# FastAPI Weather Query API

一个基于 FastAPI 的异步天气查询服务。项目使用高德地图 Web 服务 API，将用户输入的行政区名称自动解析为 `adcode`，再查询对应地区的实时天气。

## 功能

- 支持单地区天气查询：`GET /weather`
- 支持多地区并发天气查询：`POST /weather/multi`
- 支持输入 `江苏省`、`江苏省南京市`、`江苏省南京市玄武区` 等行政区文本
- 自动调用高德行政区域查询接口解析 `adcode`
- 自动调用高德天气接口获取实时天气
- 使用 FastAPI 自动生成 Swagger 文档
- 查询结果会异步写入 `logs/weather_log.json`

## 项目结构

```text
FastAPI_weather/
├── main.py              # FastAPI 应用入口和路由定义
├── models.py            # Pydantic 请求和响应模型
├── services.py          # 高德 adcode 解析和天气查询逻辑
├── utils.py             # 日志保存和并发查询工具函数
├── logs/                # 查询日志目录
└── README.md
```

## 环境要求

- Python 3.10+
- 高德开放平台 Web 服务 API Key

## 安装依赖

在项目根目录执行：

```powershell
python -m pip install -r requirements.txt
```

如果你使用项目里的虚拟环境，可以执行：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 配置高德 API Key

打开 `services.py`，找到：

```python
API_KEY = "PASTE_YOUR_AMAP_KEY_HERE"
```

将其替换为你自己的高德 Key：

```python
API_KEY = "你的高德Key"
```

高德 Key 可以在高德开放平台创建应用后获取：

```text
https://console.amap.com/dev/key/app
```

## 启动服务

默认使用 `8000` 端口：

```powershell
python -m uvicorn main:app --reload
```

如果 `8000` 端口已被占用，可以换一个端口，例如 `8010`：

```powershell
python -m uvicorn main:app --reload --port 8010
```

启动成功后访问：

```text
http://127.0.0.1:8000/docs
```

如果使用 `8010` 端口，则访问：

```text
http://127.0.0.1:8010/docs
```

## 接口说明

### 根路径

```http
GET /
```

返回服务状态、文档地址和接口示例。

### 查询单个地区天气

```http
GET /weather?city=江苏省南京市玄武区
```

示例：

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/weather?city=江苏省南京市玄武区"
```

返回示例：

```json
{
  "province": "江苏",
  "city": "玄武区",
  "adcode": "320102",
  "weather": "晴",
  "temperature": 25.0,
  "humidity": 60,
  "wind_direction": "东",
  "wind_power": "≤3",
  "report_time": "2026-05-13 10:00:00"
}
```

### 查询多个地区天气

```http
POST /weather/multi
```

请求体示例：

```json
{
  "cities": ["江苏省", "江苏省南京市", "江苏省南京市玄武区"]
}
```

PowerShell 示例：

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/weather/multi" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"cities":["江苏省","江苏省南京市","江苏省南京市玄武区"]}'
```

## Swagger 文档

FastAPI 会自动生成接口调试页面：

```text
http://127.0.0.1:8000/docs
```

你可以在 Swagger UI 中直接点击接口，填写参数并执行请求。

## 日志

每次查询成功后，结果会以 JSON Lines 格式追加写入：

```text
logs/weather_log.json
```
