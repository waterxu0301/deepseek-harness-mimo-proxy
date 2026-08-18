#!/bin/bash
# DeepSeek Harness Mimo Proxy 安装脚本

set -e

echo "=========================================="
echo "   DeepSeek Harness Mimo Proxy 安装程序"
echo "=========================================="
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 Python3，请先安装 Python3"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "✅ Python3 版本: $PYTHON_VERSION"

# 检查 pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ 错误: 未找到 pip3，请先安装 pip3"
    exit 1
fi

echo "✅ pip3 已找到"

# 安装依赖
echo ""
echo "正在安装依赖..."
pip3 install --break-system-packages fastapi httpx uvicorn

if [ $? -eq 0 ]; then
    echo "✅ 依赖安装成功"
else
    echo "❌ 依赖安装失败"
    exit 1
fi

# 创建 .env 文件
if [ ! -f .env ]; then
    echo ""
    echo "正在创建配置文件..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件"
    echo ""
    echo "⚠️  请编辑 .env 文件，填入你的小米 Mimo API Key:"
    echo "   vim .env"
    echo ""
    echo "   获取 API Key: https://mimo.mi.com"
else
    echo "✅ .env 文件已存在"
fi

# 设置执行权限
chmod +x start_proxy.sh
chmod +x stop_proxy.sh
chmod +x test_proxy.py

echo ""
echo "=========================================="
echo "   安装完成！"
echo "=========================================="
echo ""
echo "🎯 快速使用："
echo ""
echo "   ./start_proxy.sh    # 一键启动"
echo "   ./stop_proxy.sh     # 一键停止"
echo ""
echo "📋 在 DeepSeek Harness 中配置："
echo ""
echo "   1. 打开 DeepSeek Harness"
echo "   2. 进入 设置 → 插件 → 网页搜索"
echo "   3. 配置接口地址: http://127.0.0.1:16080/v1"
echo "   4. 配置 API Key（你的小米 Mimo API Key）"
echo "   5. 保存配置"
echo ""
echo "   就这些！不需要其他配置文件。"
echo ""
echo "🔗 获取 API Key: https://mimo.mi.com"
echo ""
echo "=========================================="