"""Whisper语音识别模块"""
import whisper
import os
from typing import Dict, List, Any, Callable, Optional
from datetime import datetime


class WhisperTranscriber:
    """Whisper语音识别器"""

    MODEL_SIZES = ["tiny", "base", "small", "medium", "large"]

    def __init__(self, model_size: str = "base", language: str = "zh"):
        """
        初始化Whisper模型

        Args:
            model_size: 模型大小 (tiny/base/small/medium/large)
            language: 语言代码 (zh/en/ja等)
        """
        if model_size not in self.MODEL_SIZES:
            raise ValueError(f"模型大小必须是以下之一: {self.MODEL_SIZES}")

        self.model_size = model_size
        self.language = language
        self.model = None

    def load_model(self, progress_callback: Optional[Callable[[str], None]] = None):
        """
        加载Whisper模型

        Args:
            progress_callback: 进度回调函数
        """
        if progress_callback:
            progress_callback(f"正在加载 {self.model_size} 模型...")

        self.model = whisper.load_model(self.model_size)

        if progress_callback:
            progress_callback("模型加载完成")

    def transcribe(
        self,
        audio_path: str,
        progress_callback: Optional[Callable[[str], None]] = None
    ) -> Dict[str, Any]:
        """
        转写音频文件

        Args:
            audio_path: 音频文件路径
            progress_callback: 进度回调函数

        Returns:
            包含转写结果的字典
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")

        if self.model is None:
            self.load_model(progress_callback)

        if progress_callback:
            progress_callback("正在识别音频...")

        # 执行转写
        result = self.model.transcribe(
            audio_path,
            language=self.language,
            word_timestamps=True
        )

        # 构建输出结果
        output = {
            "audio_file": os.path.basename(audio_path),
            "audio_path": audio_path,
            "duration": result.get("duration", 0),
            "model": self.model_size,
            "language": result.get("language", self.language),
            "segments": []
        }

        # 处理segments
        for i, seg in enumerate(result.get("segments", [])):
            segment_data = {
                "id": i,
                "start": round(seg["start"], 2),
                "end": round(seg["end"], 2),
                "text": seg["text"].strip()
            }
            output["segments"].append(segment_data)

        if progress_callback:
            progress_callback(f"识别完成! 共 {len(output['segments'])} 个片段")

        return output

    def get_model_info(self) -> Dict[str, str]:
        """获取模型信息"""
        return {
            "model_size": self.model_size,
            "language": self.language,
            "loaded": self.model is not None
        }


if __name__ == "__main__":
    # 测试代码
    def test_progress(msg: str):
        print(f"[进度] {msg}")

    transcriber = WhisperTranscriber(model_size="tiny", language="zh")

    # 打印模型信息
    info = transcriber.get_model_info()
    print("模型信息:", info)

    # 如果有测试音频文件，可以取消下面的注释进行测试
    # result = transcriber.transcribe("test.mp3", test_progress)
    # print("识别结果:", result)
