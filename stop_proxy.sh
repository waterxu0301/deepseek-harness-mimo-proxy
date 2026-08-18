#!/bin/bash
# DeepSeek Harness Mimo Proxy 停止脚本

echo "=========================================="
echo "   停止 DeepSeek Harness Mimo Proxy"
echo "=========================================="
echo ""

# 查找使用端口 16080 的 Python 进程
PORT=16080
PID=$(lsof -ti :$PORT 2>/dev/null)

if [ -z "$PID" ]; then
    echo "ℹ️  代理服务器未运行（端口 $PORT 未被占用）"
else
    echo "🔍 找到代理服务器进程 (PID: $PID)"
    echo "🛑 正在停止..."
    kill -9 $PID 2>/dev/null
    
    if [ $? -eq 0 ]; then
        echo "✅ 代理服务器已停止"
    else
        echo "❌ 停止失败，请手动处理"
    fi
fi

echo ""
echo "=========================================="