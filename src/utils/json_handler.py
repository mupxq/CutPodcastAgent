"""JSON文件读写工具"""
import json
import os
from typing import Dict, Any, List
from datetime import datetime


class JSONHandler:
    """JSON文件处理器"""

    @staticmethod
    def save_transcription(
        data: Dict[str, Any],
        output_path: str,
        pretty: bool = True
    ) -> bool:
        """
        保存转写结果到JSON文件

        Args:
            data: 转写数据字典
            output_path: 输出文件路径
            pretty: 是否格式化输出

        Returns:
            是否保存成功
        """
        try:
            # 添加保存时间戳
            data["saved_at"] = datetime.now().isoformat()

            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

            # 写入文件
            with open(output_path, "w", encoding="utf-8") as f:
                if pretty:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                else:
                    json.dump(data, f, ensure_ascii=False)

            return True
        except Exception as e:
            print(f"保存JSON文件失败: {e}")
            return False

    @staticmethod
    def load_transcription(json_path: str) -> Dict[str, Any]:
        """
        从JSON文件加载转写结果

        Args:
            json_path: JSON文件路径

        Returns:
            转写数据字典
        """
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data
        except FileNotFoundError:
            raise FileNotFoundError(f"JSON文件不存在: {json_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON格式错误: {e}")

    @staticmethod
    def get_segments(json_path: str) -> List[Dict[str, Any]]:
        """
        从JSON文件获取所有segments

        Args:
            json_path: JSON文件路径

        Returns:
            segments列表
        """
        data = JSONHandler.load_transcription(json_path)
        return data.get("segments", [])

    @staticmethod
    def get_segments_summary(json_path: str) -> str:
        """
        获取转写结果的摘要信息

        Args:
            json_path: JSON文件路径

        Returns:
            摘要信息字符串
        """
        data = JSONHandler.load_transcription(json_path)

        lines = [
            f"音频文件: {data.get('audio_file', 'N/A')}",
            f"音频路径: {data.get('audio_path', 'N/A')}",
            f"时长: {data.get('duration', 0):.2f} 秒",
            f"模型: {data.get('model', 'N/A')}",
            f"语言: {data.get('language', 'N/A')}",
            f"片段数量: {len(data.get('segments', []))}",
        ]

        return "\n".join(lines)

    @staticmethod
    def validate_transcription_data(data: Dict[str, Any]) -> tuple[bool, str]:
        """
        验证转写数据格式

        Args:
            data: 转写数据字典

        Returns:
            (是否有效, 错误信息)
        """
        required_fields = ["audio_file", "duration", "model", "language", "segments"]

        for field in required_fields:
            if field not in data:
                return False, f"缺少必需字段: {field}"

        if not isinstance(data["segments"], list):
            return False, "segments必须是列表"

        for i, seg in enumerate(data["segments"]):
            if not isinstance(seg, dict):
                return False, f"segments[{i}]必须是字典"

            required_seg_fields = ["id", "start", "end", "text"]
            for field in required_seg_fields:
                if field not in seg:
                    return False, f"segments[{i}]缺少字段: {field}"

        return True, ""


if __name__ == "__main__":
    # 测试代码
    test_data = {
        "audio_file": "test.mp3",
        "audio_path": "/path/to/test.mp3",
        "duration": 60.5,
        "model": "base",
        "language": "zh",
        "segments": [
            {"id": 0, "start": 0.0, "end": 3.5, "text": "你好"},
            {"id": 1, "start": 4.0, "end": 8.2, "text": "世界"}
        ]
    }

    # 验证数据
    valid, msg = JSONHandler.validate_transcription_data(test_data)
    print(f"验证结果: {valid}, 错误信息: {msg}")

    # 保存文件
    output_file = "output/test_transcription.json"
    if JSONHandler.save_transcription(test_data, output_file):
        print(f"保存成功: {output_file}")

    # 读取文件
    loaded_data = JSONHandler.load_transcription(output_file)
    print("读取数据:", loaded_data)
