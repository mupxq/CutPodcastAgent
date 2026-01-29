"""大模型调用客户端 - 支持OpenAI格式的API"""
import requests
import json
from typing import List, Dict, Any, Optional, Callable


class LLMClient:
    """大模型客户端 - 支持OpenAI API格式"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: int = 120
    ):
        """
        初始化LLM客户端

        Args:
            base_url: API基础URL
            api_key: API密钥
            model: 模型名称
            timeout: 请求超时时间(秒)
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        发送聊天请求

        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            stream: 是否流式输出

        Returns:
            API响应结果
        """
        url = f"{self.base_url}/chat/completions"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature
        }

        if max_tokens:
            payload["max_tokens"] = max_tokens

        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"API请求失败: {str(e)}")

    def extract_json_from_response(self, response: Dict[str, Any]) -> Any:
        """
        从API响应中提取内容

        Args:
            response: API响应

        Returns:
            消息内容或解析的JSON
        """
        try:
            content = response["choices"][0]["message"]["content"]

            # 尝试解析为JSON
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return content
        except (KeyError, IndexError) as e:
            raise Exception(f"响应格式错误: {str(e)}")


class LLMManager:
    """大模型管理器 - 管理多个模型配置"""

    # 预设模型配置
    PRESET_MODELS = {
        "GLM-4": {
            "base_url": "https://open.bigmodel.cn/api/paas/v4",
            "model": "glm-4-flash"
        },
        "DeepSeek": {
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat"
        },
        "OpenAI": {
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini"
        }
    }

    @classmethod
    def create_client(
        cls,
        provider: str,
        api_key: str,
        custom_config: Optional[Dict[str, str]] = None
    ) -> LLMClient:
        """
        创建LLM客户端

        Args:
            provider: 提供商名称 (GLM-4/DeepSeek/OpenAI) 或 custom
            api_key: API密钥
            custom_config: 自定义配置 {base_url, model}

        Returns:
            LLMClient实例
        """
        if custom_config:
            config = custom_config
        elif provider in cls.PRESET_MODELS:
            config = cls.PRESET_MODELS[provider]
        else:
            raise ValueError(f"未知的提供商: {provider}")

        return LLMClient(
            base_url=config["base_url"],
            api_key=api_key,
            model=config["model"]
        )

    @classmethod
    def get_available_models(cls) -> List[str]:
        """获取可用的预设模型列表"""
        return list(cls.PRESET_MODELS.keys())


if __name__ == "__main__":
    # 测试代码
    print("可用的模型:", LLMManager.get_available_models())

    # 示例：创建客户端（需要API密钥）
    # client = LLMManager.create_client("DeepSeek", "your_api_key")
    # response = client.chat([
    #     {"role": "user", "content": "你好"}
    # ])
    # print(response)
