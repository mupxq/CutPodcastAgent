"""音频剪辑模块 - 使用FFmpeg剪辑音频"""
import os
import subprocess
import ffmpeg
from typing import List, Dict, Any, Optional
from pydub import AudioSegment


class AudioClipper:
    """音频剪辑器 - 基于FFmpeg"""

    def __init__(self, input_path: str):
        """
        初始化剪辑器

        Args:
            input_path: 输入音频文件路径
        """
        self.input_path = input_path
        self.input_path = os.path.abspath(input_path)

        if not os.path.exists(self.input_path):
            raise FileNotFoundError(f"音频文件不存在: {self.input_path}")

    def clip_segments(
        self,
        segments: List[Dict[str, Any]],
        output_path: str,
        crossfade: float = 0.5,
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        剪辑多个片段并合并

        Args:
            segments: 片段列表，每个包含 start 和 end
            output_path: 输出文件路径
            crossfade: 片段之间的交叉淡入淡出时间(秒)
            progress_callback: 进度回调函数

        Returns:
            输出文件绝对路径
        """
        if not segments:
            raise ValueError("片段列表不能为空")

        if progress_callback:
            progress_callback(f"正在加载音频...")

        # 使用pydub加载音频
        audio = AudioSegment.from_file(self.input_path)

        if progress_callback:
            progress_callback(f"正在剪辑 {len(segments)} 个片段...")

        # 提取片段
        clips = []
        for i, seg in enumerate(segments):
            start_ms = int(seg["start"] * 1000)
            end_ms = int(seg["end"] * 1000)

            # 提取片段
            clip = audio[start_ms:end_ms]
            clips.append(clip)

            if progress_callback:
                progress_callback(f"已处理 {i+1}/{len(segments)} 个片段")

        if progress_callback:
            progress_callback("正在合并片段...")

        # 直接拼接片段
        result = clips[0]
        for clip in clips[1:]:
            result = result + clip

        # 确保输出目录存在
        output_path = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 导出
        if progress_callback:
            progress_callback("正在导出音频...")

        result.export(output_path, format="mp3")

        if progress_callback:
            progress_callback(f"剪辑完成! 已保存到: {output_path}")

        return output_path

    def clip_range(
        self,
        start: float,
        end: float,
        output_path: str,
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        剪辑单个时间段

        Args:
            start: 开始时间(秒)
            end: 结束时间(秒)
            output_path: 输出文件路径
            progress_callback: 进度回调

        Returns:
            输出文件绝对路径
        """
        return self.clip_segments(
            [{"start": start, "end": end}],
            output_path,
            progress_callback=progress_callback
        )

    def get_duration(self) -> float:
        """
        获取音频时长

        Returns:
            时长(秒)
        """
        try:
            probe = ffmpeg.probe(self.input_path)
            duration = float(probe['format']['duration'])
            return duration
        except ffmpeg.Error as e:
            raise Exception(f"获取音频时长失败: {e.stderr.decode('utf-8')}")

    def get_info(self) -> Dict[str, Any]:
        """
        获取音频信息

        Returns:
            音频信息字典
        """
        try:
            probe = ffmpeg.probe(self.input_path)
            format_info = probe.get('format', {})
            audio_stream = next(
                (s for s in probe.get('streams', []) if s.get('codec_type') == 'audio'),
                None
            )

            return {
                "duration": float(format_info.get('duration', 0)),
                "size": int(format_info.get('size', 0)),
                "bit_rate": int(format_info.get('bit_rate', 0)),
                "codec": audio_stream.get('codec_name', 'unknown') if audio_stream else 'unknown',
                "sample_rate": int(audio_stream.get('sample_rate', 0)) if audio_stream else 0,
                "channels": int(audio_stream.get('channels', 0)) if audio_stream else 0
            }
        except ffmpeg.Error as e:
            raise Exception(f"获取音频信息失败: {e.stderr.decode('utf-8')}")


class BatchClipper:
    """批量剪辑器"""

    @staticmethod
    def clip_from_json(
        json_path: str,
        prompt: str = "",
        api_key: str = "",
        provider: str = "DeepSeek",
        output_dir: str = "output/clips",
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        从JSON文件分析并剪辑（一站式服务）

        Args:
            json_path: JSON文件路径
            prompt: 用户提示词（用于分析）
            api_key: API密钥
            provider: 模型提供商
            output_dir: 输出目录
            progress_callback: 进度回调

        Returns:
            输出文件路径
        """
        from src.utils.json_handler import JSONHandler
        from src.analysis.analyzer import SegmentExtractor

        # 加载JSON
        if progress_callback:
            progress_callback("正在加载JSON文件...")

        data = JSONHandler.load_transcription(json_path)
        segments = data.get("segments", [])
        audio_path = data.get("audio_path", "")

        if not audio_path or not os.path.exists(audio_path):
            raise FileNotFoundError(f"找不到音频文件: {audio_path}")

        # 分析内容
        if progress_callback:
            progress_callback("正在分析内容...")

        analysis_result = SegmentExtractor.extract_by_prompt(
            api_key=api_key,
            provider=provider,
            segments=segments,
            prompt=prompt,
            progress_callback=progress_callback
        )

        if not analysis_result["selected_segments"]:
            raise ValueError("没有找到符合条件的片段")

        # 剪辑音频
        if progress_callback:
            progress_callback("正在剪辑音频...")

        clipper = AudioClipper(audio_path)

        # 生成输出文件名
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        output_filename = f"{base_name}_clip.mp3"
        output_path = os.path.join(output_dir, output_filename)

        # 执行剪辑
        result_path = clipper.clip_segments(
            analysis_result["selected_segments"],
            output_path,
            progress_callback=progress_callback
        )

        return {
            "output_path": result_path,
            "selected_count": len(analysis_result["selected_segments"]),
            "reason": analysis_result["reason"],
            "summary": analysis_result["summary"]
        }


if __name__ == "__main__":
    # 测试代码
    # clipper = AudioClipper("test.mp3")
    # print("音频信息:", clipper.get_info())
    #
    # # 剪辑片段
    # segments = [
    #     {"start": 10.0, "end": 20.0},
    #     {"start": 30.0, "end": 40.0}
    # ]
    # clipper.clip_segments(segments, "output.mp3")
    pass
