"""LLM 客户端 - 封装 Ollama API 调用"""

import json
import requests
from stock_assistant.config import get_ollama_config


class LLMClient:
    """大模型客户端（Ollama 方案）"""

    def __init__(self):
        cfg = get_ollama_config()
        self.base_url = cfg["base_url"]
        self.model = cfg["model"]
        self.timeout = 120  # 秒（首次加载模型可能较慢）

    def health_check(self) -> bool:
        """检查 Ollama 是否可用"""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                available = [m["name"] for m in models]
                if not any(self.model in m for m in available):
                    print(f"⚠️ Ollama 已连接，但模型 '{self.model}' 未找到")
                    print(f"   可用模型: {', '.join(available) if available else '无'}")
                    return False
                return True
            return False
        except requests.exceptions.ConnectionError:
            return False
        except Exception:
            return False

    def chat(self, messages: list[dict], temperature: float = 0.7,
             max_tokens: int = 4096) -> str | None:
        """调用 Ollama chat API

        Args:
            messages: [{"role": "user", "content": "..."}]
            temperature: 生成温度
            max_tokens: 最大 token 数

        Returns:
            模型回复文本，失败返回 None
        """
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                }
            }
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("message", {}).get("content", "")
            else:
                print(f"  ⚠️ Ollama API 返回 {resp.status_code}: {resp.text[:200]}")
                return None
        except requests.exceptions.Timeout:
            print(f"  ⚠️ Ollama 请求超时（{self.timeout}s）")
            return None
        except requests.exceptions.ConnectionError:
            print(f"  ❌ 无法连接 Ollama（{self.base_url}）")
            print(f"     请确认 Ollama 已启动: ollama start")
            return None
        except Exception as e:
            print(f"  ⚠️ Ollama 调用异常: {e}")
            return None

    def generate_report(self, system_prompt: str, user_prompt: str) -> str | None:
        """生成报告（包含 system message）

        Args:
            system_prompt: 系统提示词（设定角色、规则）
            user_prompt: 用户提示词（具体数据和要求）

        Returns:
            生成的报告文本
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return self.chat(messages)
