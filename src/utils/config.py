"""配置管理模块"""
import os
import yaml
from typing import Dict, Any, List, Optional


class Config:
    """配置管理器"""

    def __init__(self, config_path: str = None):
        """
        初始化配置

        Args:
            config_path: 配置文件路径
        """
        if config_path is None:
            # 默认配置文件路径
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(project_root, "config", "config.yaml")

        self.config_path = config_path
        self.data = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if not os.path.exists(self.config_path):
            # 返回默认配置
            return self._get_default_config()

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "models": [],
            "whisper": {
                "model_size": "base",
                "language": "zh"
            },
            "audio": {
                "supported_formats": ["mp3", "wav", "m4a", "mp4"],
                "crossfade": 0.5
            },
            "output": {
                "directory": "./output",
                "clips_directory": "./output/clips",
                "format": "mp3",
                "bitrate": "128k"
            },
            "web": {
                "host": "0.0.0.0",
                "port": 5010,
                "debug": True,
                "max_upload_size": 500
            }
        }

    def save(self) -> bool:
        """保存配置到文件"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.safe_dump(self.data, f, allow_unicode=True, sort_keys=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点号分隔的嵌套键
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.data

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def set(self, key: str, value: Any) -> None:
        """
        设置配置值

        Args:
            key: 配置键
            value: 配置值
        """
        keys = key.split('.')
        data = self.data

        for k in keys[:-1]:
            if k not in data:
                data[k] = {}
            data = data[k]

        data[keys[-1]] = value

    def get_models(self) -> List[Dict[str, str]]:
        """获取模型配置列表"""
        return self.get("models", [])

    def get_available_models(self) -> List[str]:
        """获取有API密钥的模型名称列表"""
        models = self.get_models()
        return [m["name"] for m in models if m.get("api_key")]

    def get_model_config(self, name: str) -> Optional[Dict[str, str]]:
        """
        获取指定模型的配置

        Args:
            name: 模型名称

        Returns:
            模型配置，如果不存在返回None
        """
        models = self.get_models()
        for model in models:
            if model.get("name") == name:
                return model
        return None

    def set_model_api_key(self, name: str, api_key: str) -> bool:
        """
        设置模型API密钥

        Args:
            name: 模型名称
            api_key: API密钥

        Returns:
            是否设置成功
        """
        models = self.get_models()
        for model in models:
            if model.get("name") == name:
                model["api_key"] = api_key
                return True

        # 模型不存在，添加新模型
        models.append({"name": name, "api_key": api_key})
        self.data["models"] = models
        return True

    def get_whisper_config(self) -> Dict[str, Any]:
        """获取Whisper配置"""
        return self.get("whisper", {})

    def get_audio_config(self) -> Dict[str, Any]:
        """获取音频配置"""
        return self.get("audio", {})

    def get_output_config(self) -> Dict[str, Any]:
        """获取输出配置"""
        return self.get("output", {})

    def get_web_config(self) -> Dict[str, Any]:
        """获取Web配置"""
        return self.get("web", {})


# 全局配置实例
_config = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Config()
    return _config


if __name__ == "__main__":
    # 测试代码
    config = Config()

    print("所有模型:", [m["name"] for m in config.get_models()])
    print("可用模型:", config.get_available_models())
    print("Whisper配置:", config.get_whisper_config())
    print("音频配置:", config.get_audio_config())
