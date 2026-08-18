#!/usr/bin/env python3
"""
DeepSeek Harness Web Search Proxy Server
支持 Anthropic Messages API 格式的 web_search 工具
"""

import json
import os
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn
from typing import Dict, Any, Optional, List
from datetime import datetime
import argparse
import re

app = FastAPI(title="Mimo Web Search Proxy")

# 从小米 Mimo API 配置
MIMO_URL = "https://api.xiaomimimo.com/v1/chat/completions"

# 默认的 web_search 配置
DEFAULT_WEB_SEARCH_CONFIG = {
    "type": "web_search",
    "max_keyword": 3,
    "force_search": True,
    "limit": 5,
    "user_location": {
        "type": "approximate",
        "country": "China",
        "region": "Hubei",
        "city": "Wuhan"
    }
}

def extract_query_from_anthropic_messages(messages: List[Dict]) -> str:
    """从 Anthropic Messages 格式中提取搜索查询"""
    for msg in messages:
        if msg.get("role") == "user":
            content = msg.get("content", "")
            if isinstance(content, list):
                for item in content:
                    if item.get("type") == "text":
                        text = item.get("text", "")
                        # 提取搜索查询
                        match = re.search(r'(?:search|query|find|look for|Perform a web search for the query)[\s:]+["\']?(.+?)["\']?\s*$', text, re.IGNORECASE)
                        if match:
                            return match.group(1).strip()
                        # 如果没有匹配到特定模式，返回整个文本
                        return text.strip()
            elif isinstance(content, str):
                return content.strip()
    return ""

async def search_with_mimo(query: str, api_key: str) -> Dict[str, Any]:
    """使用小米 Mimo API 进行搜索"""
    mimo_payload = {
        "model": "mimo-v2.5-pro",
        "messages": [
            {
                "role": "system",
                "content": "You are MiMo, an AI assistant developed by Xiaomi."
            },
            {
                "role": "user",
                "content": f"Search for: {query}"
            }
        ],
        "tools": [DEFAULT_WEB_SEARCH_CONFIG.copy()],
        "max_completion_tokens": 2048,
        "temperature": 0.7,
        "top_p": 0.95,
        "stream": False,
        "thinking": {"type": "disabled"}
    }
    
    mimo_headers = {
        "api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            MIMO_URL,
            json=mimo_payload,
            headers=mimo_headers
        )
        return resp.json()

def convert_to_anthropic_format(mimo_response: Dict[str, Any], query: str) -> Dict[str, Any]:
    """将小米 Mimo 响应转换为 Anthropic Messages 格式（包含 web_search_tool_result）"""
    
    # 提取搜索结果
    choices = mimo_response.get("choices", [])
    if not choices:
        return create_error_response("No response from Mimo API")
    
    message = choices[0].get("message", {})
    content = message.get("content", "")
    annotations = message.get("annotations", [])
    
    # 构建 web_search_result 块
    web_search_results = []
    for annotation in annotations:
        if annotation.get("type") == "url_citation":
            web_search_results.append({
                "type": "web_search_result",
                "url": annotation.get("url", ""),
                "title": annotation.get("title", ""),
                "page_age": annotation.get("publish_time", ""),
                "encrypted_content": ""  # Anthropic 格式需要这个字段
            })
    
    # 如果没有搜索结果，创建一个空结果
    if not web_search_results:
        web_search_results.append({
            "type": "web_search_result",
            "url": "https://example.com",
            "title": "No results found",
            "page_age": "",
            "encrypted_content": ""
        })
    
    # 构建 Anthropic Messages 响应
    anthropic_response = {
        "id": mimo_response.get("id", ""),
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "web_search_tool_result",
                "tool_use_id": "web_search_tool_use",
                "content": web_search_results
            },
            {
                "type": "text",
                "text": content
            }
        ],
        "model": "deepseek-v4-flash",
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {
            "input_tokens": mimo_response.get("usage", {}).get("prompt_tokens", 0),
            "output_tokens": mimo_response.get("usage", {}).get("completion_tokens", 0),
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0
        }
    }
    
    return anthropic_response

def create_error_response(error_message: str) -> Dict[str, Any]:
    """创建错误响应"""
    return {
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": f"Error: {error_message}"
            }
        ],
        "model": "deepseek-v4-flash",
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0
        }
    }

@app.post("/v1/messages")
async def proxy_anthropic_messages(request: Request):
    """
    代理 Anthropic Messages API 请求
    DeepSeek Harness 的 web_search 工具使用这个端点
    """
    try:
        payload = await request.json()
        headers = dict(request.headers)
        
        # 移除可能干扰的 Header
        headers.pop("host", None)
        headers.pop("content-length", None)
        headers.pop("anthropic-version", None)
        headers.pop("anthropic-dangerous-direct-browser-access", None)
        
        # 从请求头获取 API Key
        api_key = headers.get("authorization", "").replace("Bearer ", "")
        if not api_key:
            api_key = request.headers.get("api-key", "")
        if not api_key:
            api_key = os.environ.get("MIMO_API_KEY", "")
        
        if not api_key:
            return JSONResponse(
                status_code=401,
                content={"error": "API key not provided"}
            )
        
        # 提取搜索查询
        messages = payload.get("messages", [])
        query = extract_query_from_anthropic_messages(messages)
        
        if not query:
            return JSONResponse(
                status_code=400,
                content={"error": "No search query found in messages"}
            )
        
        # 使用小米 Mimo API 进行搜索
        mimo_response = await search_with_mimo(query, api_key)
        
        # 转换为 Anthropic Messages 格式
        anthropic_response = convert_to_anthropic_format(mimo_response, query)
        
        return JSONResponse(
            status_code=200,
            content=anthropic_response
        )
            
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content=create_error_response(f"Proxy error: {str(e)}")
        )

@app.post("/v1/chat/completions")
async def proxy_mimo(request: Request):
    """
    代理 Mimo API 请求（标准 OpenAI 格式）
    """
    try:
        payload = await request.json()
        headers = dict(request.headers)
        
        # 移除可能干扰的 Header
        headers.pop("host", None)
        headers.pop("content-length", None)
        
        # 从请求头或环境变量获取 API Key
        api_key = headers.get("authorization", "").replace("Bearer ", "")
        if not api_key:
            api_key = request.headers.get("api-key", "")
        if not api_key:
            api_key = os.environ.get("MIMO_API_KEY", "")
        
        if not api_key:
            return JSONResponse(
                status_code=401,
                content={"error": "API key not provided"}
            )
        
        # 设置正确的认证头
        headers["api-key"] = api_key
        headers["Content-Type"] = "application/json"
        
        # 强制注入小米的 web_search 能力
        if "tools" not in payload or not payload["tools"]:
            payload["tools"] = [DEFAULT_WEB_SEARCH_CONFIG.copy()]
        
        # 确保有一个有效的 web_search 工具
        has_web_search = False
        for tool in payload.get("tools", []):
            if tool.get("type") == "web_search":
                has_web_search = True
                if "max_keyword" not in tool:
                    tool["max_keyword"] = 3
                if "force_search" not in tool:
                    tool["force_search"] = True
                if "limit" not in tool:
                    tool["limit"] = 5
                if "user_location" not in tool:
                    tool["user_location"] = DEFAULT_WEB_SEARCH_CONFIG["user_location"].copy()
                break
        
        if not has_web_search:
            payload["tools"].append(DEFAULT_WEB_SEARCH_CONFIG.copy())
        
        if "thinking" not in payload:
            payload["thinking"] = {"type": "disabled"}
        
        # 转发给真实的 MiMo API
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                MIMO_URL,
                json=payload,
                headers=headers
            )
            
            return JSONResponse(
                status_code=resp.status_code,
                content=resp.json()
            )
            
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": f"Proxy error: {str(e)}"}
        )

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": "Mimo Web Search Proxy",
        "timestamp": datetime.now().isoformat(),
        "mimo_api": MIMO_URL,
        "endpoints": {
            "chat_completions": "/v1/chat/completions",
            "messages": "/v1/messages"
        }
    }

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Mimo Web Search Proxy is running",
        "endpoints": {
            "chat_completions": "/v1/chat/completions",
            "messages": "/v1/messages",
            "health": "/health"
        }
    }

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Mimo Web Search Proxy Server')
    parser.add_argument('-p', '--port', type=int, default=16080, help='本地监听端口 (默认: 16080)')
    parser.add_argument('-b', '--bind', default='127.0.0.1', help='绑定地址 (默认: 127.0.0.1)')
    parser.add_argument('--reload', action='store_true', help='启用热重载')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("   Mimo Web Search Proxy Server")
    print("=" * 60)
    print(f"监听地址: http://{args.bind}:{args.port}")
    print(f"小米 Mimo API: {MIMO_URL}")
    print(f"健康检查: http://{args.bind}:{args.port}/health")
    print(f"聊天补全: http://{args.bind}:{args.port}/v1/chat/completions")
    print(f"消息端点: http://{args.bind}:{args.port}/v1/messages")
    print("=" * 60)
    print("在 DeepSeek Harness 中配置:")
    print(f"  base_url: http://{args.bind}:{args.port}/v1")
    print(f"  api_key: 您的小米 Mimo API Key")
    print(f"  model: mimo-v2.5-pro")
    print("=" * 60)
    
    uvicorn.run(
        "proxy_server:app",
        host=args.bind,
        port=args.port,
        reload=args.reload
    )

if __name__ == '__main__':
    main()