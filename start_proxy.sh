#!/bin/bash
# DeepSeek Harness Mimo Proxy 启动脚本

set -e

echo "=========================================="
echo "   DeepSeek Harness Mimo Proxy"
echo "=========================================="
echo ""

# 默认配置
DEFAULT_PORT=16080
DEFAULT_BIND="127.0.0.1"

# 解析命令行参数
PORT=$DEFAULT_PORT
BIND_ADDRESS=$DEFAULT_BIND
RELOAD=""

while [[ $# -gt 0 ]]; do
  case $1 in
    -p|--port)
      PORT="$2"
      shift 2
      ;;
    -b|--bind)
      BIND_ADDRESS="$2"
      shift 2
      ;;
    --reload)
      RELOAD="--reload"
      shift
      ;;
    --help)
      echo "用法: $0 [选项]"
      echo ""
      echo "选项:"
      echo "  -p, --port <port>      本地监听端口 (默认: $DEFAULT_PORT)"
      echo "  -b, --bind <address>   绑定地址 (默认: $DEFAULT_BIND)"
      echo "  --reload               启用热重载"
      echo "  --help                 显示此帮助信息"
      echo ""
      echo "示例:"
      echo "  $0                     # 使用默认设置启动"
      echo "  $0 -p 3000             # 在端口3000启动"
      echo "  $0 -b 0.0.0.0          # 监听所有网络接口"
      exit 0
      ;;
    *)
      echo "未知选项: $1"
      echo "使用 --help 查看可用选项"
      exit 1
      ;;
  esac
done

# 检查 Python 是否可用
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 Python3，请先安装 Python3"
    exit 1
fi

# 检查依赖
echo "🔍 检查依赖..."
if ! python3 -c "import fastapi, httpx, uvicorn" 2>/dev/null; then
    echo "📦 正在安装依赖..."
    pip3 install --break-system-packages fastapi httpx uvicorn
fi

# 清理占用端口的进程
echo "🧹 清理端口 $PORT..."
EXISTING_PID=$(lsof -ti :$PORT 2>/dev/null)
if [ -n "$EXISTING_PID" ]; then
    echo "   发现占用进程 (PID: $EXISTING_PID)，正在停止..."
    kill -9 $EXISTING_PID 2>/dev/null
    sleep 1
    echo "   ✅ 已清理"
else
    echo "   ✅ 端口空闲"
fi

echo ""
echo "配置信息:"
echo "  监听地址: $BIND_ADDRESS:$PORT"
echo "  小米 Mimo API: https://api.xiaomimimo.com/v1/chat/completions"
echo ""

# 启动代理服务器
echo "🚀 正在启动代理服务器..."
echo "按 Ctrl+C 停止服务器"
echo ""

cd "$(dirname "$0")"
python3 proxy_server.py \
  --port "$PORT" \
  --bind "$BIND_ADDRESS" \
  $RELOAD