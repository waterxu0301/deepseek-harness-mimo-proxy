#!/usr/bin/env python3
"""
DeepSeek Harness Mimo Proxy 测试脚本
测试 Anthropic Messages API 和 OpenAI Chat Completions API
"""

import json
import urllib.request
import sys
import os

def load_api_key():
    """从 .env 文件加载 API Key"""
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                if line.startswith('MIMO_API_KEY='):
                    return line.split('=', 1)[1].strip()
    return os.environ.get('MIMO_API_KEY', '')

def test_health(proxy_url):
    """测试健康检查接口"""
    print("1. 测试健康检查接口...")
    try:
        req = urllib.request.Request(f"{proxy_url}/health")
        with urllib.request.urlopen(req, timeout=5) as response:
            health = json.loads(response.read().decode('utf-8'))
            print(f"   ✅ 健康状态: {health.get('status', 'unknown')}")
            print(f"   服务名称: {health.get('service', 'unknown')}")
            print(f"   端点: {json.dumps(health.get('endpoints', {}), indent=6)}")
            print()
            return True
    except Exception as e:
        print(f"   ❌ 健康检查失败: {str(e)}")
        print("   请确保代理服务器正在运行: ./start_proxy.sh")
        print()
        return False

def test_anthropic_messages(proxy_url, api_key):
    """测试 Anthropic Messages API（DeepSeek Harness web_search 工具使用）"""
    print("2. 测试 Anthropic Messages API...")
    
    test_request = {
        "model": "deepseek-v4-flash",
        "max_tokens": 4096,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Perform a web search for the query: 2026 FIFA World Cup champion"
                    }
                ]
            }
        ],
        "tools": [
            {
                "type": "web_search_20250305",
                "name": "web_search",
                "max_uses": 3
            }
        ]
    }
    
    try:
        json_data = json.dumps(test_request).encode('utf-8')
        req = urllib.request.Request(
            f"{proxy_url}/v1/messages",
            data=json_data,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {api_key}',
                'anthropic-version': '2023-06-01'
            },
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            # 检查是否有 web_search_tool_result
            content = result.get('content', [])
            has_search_result = any(
                block.get('type') == 'web_search_tool_result' 
                for block in content
            )
            
            if has_search_result:
                print("   ✅ Anthropic Messages API 测试通过！")
                print(f"   响应类型: {result.get('type', 'N/A')}")
                print(f"   模型: {result.get('model', 'N/A')}")
                print(f"   停止原因: {result.get('stop_reason', 'N/A')}")
                
                # 显示搜索结果
                for block in content:
                    if block.get('type') == 'web_search_tool_result':
                        search_results = block.get('content', [])
                        print(f"   搜索结果数量: {len(search_results)}")
                        for i, item in enumerate(search_results[:3], 1):
                            print(f"     结果 {i}:")
                            print(f"       标题: {item.get('title', 'N/A')}")
                            print(f"       URL: {item.get('url', 'N/A')}")
                            print()
                
                # 显示使用统计
                usage = result.get('usage', {})
                print(f"   使用统计:")
                print(f"     输入 Token: {usage.get('input_tokens', 0)}")
                print(f"     输出 Token: {usage.get('output_tokens', 0)}")
            else:
                print("   ❌ Anthropic Messages API 测试失败")
                print("   未找到 web_search_tool_result 块")
                print(f"   响应内容: {json.dumps(content[:2], indent=6)}")
            
            return has_search_result
            
    except Exception as e:
        print(f"   ❌ Anthropic Messages API 测试失败: {str(e)}")
        return False

def test_openai_completions(proxy_url, api_key):
    """测试 OpenAI Chat Completions API"""
    print("3. 测试 OpenAI Chat Completions API...")
    
    test_request = {
        "model": "mimo-v2.5-pro",
        "messages": [
            {
                "role": "user",
                "content": "What is 2+2?"
            }
        ],
        "max_tokens": 100
    }
    
    try:
        json_data = json.dumps(test_request).encode('utf-8')
        req = urllib.request.Request(
            f"{proxy_url}/v1/chat/completions",
            data=json_data,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {api_key}'
            },
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            choices = result.get('choices', [])
            if choices:
                content = choices[0].get('message', {}).get('content', '')
                print("   ✅ OpenAI Chat Completions API 测试通过！")
                print(f"   模型: {result.get('model', 'N/A')}")
                print(f"   响应预览: {content[:100]}...")
                return True
            else:
                print("   ❌ OpenAI Chat Completions API 测试失败")
                return False
            
    except Exception as e:
        print(f"   ❌ OpenAI Chat Completions API 测试失败: {str(e)}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("   DeepSeek Harness Mimo Proxy 测试")
    print("=" * 60)
    print()
    
    # 配置
    proxy_url = "http://localhost:16080"
    api_key = load_api_key()
    
    if not api_key:
        print("❌ 错误: 未找到 API Key")
        print("请设置环境变量 MIMO_API_KEY 或在 .env 文件中配置")
        print()
        print("获取 API Key: https://mimo.mi.com")
        sys.exit(1)
    
    print(f"代理服务器: {proxy_url}")
    print(f"API Key: {api_key[:10]}...")
    print()
    
    # 运行测试
    results = []
    
    results.append(("健康检查", test_health(proxy_url)))
    results.append(("Anthropic Messages API", test_anthropic_messages(proxy_url, api_key)))
    results.append(("OpenAI Chat Completions API", test_openai_completions(proxy_url, api_key)))
    
    # 汇总结果
    print()
    print("=" * 60)
    print("   测试结果汇总")
    print("=" * 60)
    print()
    
    all_passed = True
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
    
    print()
    print("=" * 60)
    
    if all_passed:
        print("🎉 所有测试通过！")
        print()
        print("现在可以在 DeepSeek Harness 中使用：")
        print("1. 打开 DeepSeek Harness 设置")
        print("2. 进入 插件 → 网页搜索")
        print("3. 配置接口地址: http://127.0.0.1:16080/v1")
        print("4. 配置 API Key")
        print("5. 保存配置")
        print()
        print("然后在新会话中测试 web_search 功能！")
    else:
        print("⚠️  部分测试失败")
        print()
        print("请检查：")
        print("1. 代理服务器是否运行: ./start_proxy.sh")
        print("2. API Key 是否正确")
        print("3. 网络连接是否正常")
    
    print("=" * 60)

if __name__ == '__main__':
    main()