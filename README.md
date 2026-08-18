# DeepSeek Harness Mimo Proxy

将小米 Mimo 的联网搜索能力接入 DeepSeek Harness 的本地代理服务器。

## 🎯 功能特性

- ✅ 支持 Anthropic Messages API 格式（DeepSeek Harness web_search 工具使用）
- ✅ 支持标准 OpenAI Chat Completions 格式
- ✅ 自动注入小米 Mimo 的 `web_search` 工具
- ✅ 返回标准的 `web_search_tool_result` 块
- ✅ 本地运行，无需修改 DeepSeek Harness 源码
- ✅ 一键启动 / 一键停止

## 📋 系统要求

- Python 3.8+
- 网络连接（访问小米 Mimo API）
- DeepSeek Harness 已安装

## 🚀 快速开始（3步完成）

### 第1步：安装依赖

```bash
cd /Users/xujingrui/Documents/Dev/release/deepseek-harness-mimo-proxy
./install.sh
```

### 第2步：启动代理

```bash
./start_proxy.sh
```

### 第3步：配置 DeepSeek Harness

打开 DeepSeek Harness → 设置 → 插件 → 网页搜索：

| 配置项 | 值 |
|--------|-----|
| **接口地址** | `http://127.0.0.1:16080/v1` |
| **API Key** | 你的小米 Mimo API Key |

**就这些！不需要其他配置文件。**

## ⚙️ 命令说明

```bash
./start_proxy.sh          # 一键启动
./stop_proxy.sh           # 一键停止
./test_proxy.py           # 测试代理
./install.sh              # 安装依赖
```

### 启动脚本参数

```bash
./start_proxy.sh [选项]

选项:
  -p, --port <port>      本地监听端口 (默认: 16080)
  -b, --bind <address>   绑定地址 (默认: 127.0.0.1)
  --reload               启用热重载
  --help                 显示帮助信息
```

## 🔑 API Key 配置说明

**只需要在 DeepSeek Harness 中填写 API Key 即可，不需要单独的配置文件。**

工作流程：
1. 你在 DeepSeek Harness 界面中配置 API Key
2. DeepSeek Harness 调用代理时会自动传递这个 Key
3. 代理服务器从请求头中提取 Key，调用小米 Mimo API

## 📁 文件结构

```
deepseek-harness-mimo-proxy/
├── proxy_server.py         # 代理服务器主程序
├── start_proxy.sh          # 一键启动
├── stop_proxy.sh           # 一键停止
├── install.sh              # 安装依赖
├── test_proxy.py           # 测试脚本
├── .env.example            # 配置文件模板（可选）
└── README.md               # 本文档
```

## 🔍 测试代理服务器

### 健康检查

```bash
curl http://127.0.0.1:16080/health
```

### 测试搜索功能

```bash
curl -X POST http://127.0.0.1:16080/v1/messages \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -d '{
    "model": "deepseek-v4-flash",
    "max_tokens": 4096,
    "messages": [
      {
        "role": "user",
        "content": [
          {
            "type": "text",
            "text": "Perform a web search for the query: 2026 FIFA World Cup"
          }
        ]
      }
    ],
    "tools": [
      {
        "type": "web_search_20250305",
        "name": "web_search",
        "max_uses": 5
      }
    ]
  }'
```

### 运行测试脚本

```bash
python3 test_proxy.py
```

## 🎯 工作原理

```
DeepSeek Harness → 本地代理 (127.0.0.1:16080) → 小米 Mimo API
                    ↑                              ↓
                    └──── 返回 web_search_tool_result ←──┘
```

### 请求流程

1. DeepSeek Harness 发送 Anthropic Messages 格式请求
2. 代理服务器提取搜索查询
3. 调用小米 Mimo API 进行搜索
4. 将结果转换为 Anthropic Messages 格式
5. 返回包含 `web_search_tool_result` 的响应

## 🔍 故障排除

### 1. 端口被占用

```bash
# 查找占用端口的进程
lsof -i :16080

# 杀死进程
kill -9 <PID>
```

### 2. 依赖未安装

```bash
pip3 install --break-system-packages fastapi httpx uvicorn
```

### 3. API Key 错误

- 检查 `.env` 文件中的 `MIMO_API_KEY` 是否正确
- 确保没有多余的空格或引号

### 4. 网络连接问题

- 检查是否能访问小米 Mimo API：`curl -I https://api.xiaomimimo.com`
- 检查防火墙设置

### 5. web_search 工具不工作

- 确保代理服务器正在运行
- 检查 DeepSeek Harness 的配置是否正确
- 查看代理服务器日志

## 📊 API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/v1/messages` | POST | Anthropic Messages API（web_search 工具使用） |
| `/v1/chat/completions` | POST | OpenAI Chat Completions API |
| `/health` | GET | 健康检查 |
| `/` | GET | 根路径信息 |

## 📝 更新日志

### v1.0.0 (2026-08-18)
- 初始版本
- 支持 Anthropic Messages API 格式
- 支持 OpenAI Chat Completions 格式
- 支持小米 Mimo web_search 工具
- 完整的安装和启动脚本

## 📄 许可证

MIT License

## 🔗 相关链接

- [小米 Mimo API 文档](https://mimo.mi.com/docs/zh-CN/api/chat/openai-api)
- [DeepSeek Harness 文档](https://deepseek-harness.github.io/deepseek-harness/)
- [Anthropic Messages API](https://docs.anthropic.com/claude/reference/messages)