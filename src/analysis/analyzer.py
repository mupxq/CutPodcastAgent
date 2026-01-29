"""内容分析模块 - 根据提示词提取语音段落"""
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from src.llm.client import LLMClient


class ContentAnalyzer:
    """内容分析器 - 使用大模型分析语音识别结果"""

    def __init__(self, llm_client: LLMClient):
        """
        初始化分析器

        Args:
            llm_client: 大模型客户端
        """
        self.llm_client = llm_client

    def analyze(
        self,
        segments: List[Dict[str, Any]],
        prompt: str,
        progress_callback: Optional[callable] = None,
        save_path: Optional[str] = None,
        audio_file: str = ""
    ) -> Dict[str, Any]:
        """
        根据提示词分析语音片段

        Args:
            segments: 语音片段列表
            prompt: 用户提示词
            progress_callback: 进度回调函数
            save_path: 分析结果保存路径
            audio_file: 原始音频文件名

        Returns:
            分析结果，包含选中的片段ID和原因
        """
        if progress_callback:
            progress_callback("正在分析内容...")

        # 构建分析请求
        system_prompt = self._build_system_prompt()
        user_content = self._build_user_content(segments, prompt)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        # 调用大模型
        response = self.llm_client.chat(messages, temperature=0.3)

        # 解析结果
        result = self._parse_response(response, segments)

        # 获取选中的片段详情
        selected_segments = self.get_selected_segments(segments, result["selected_ids"])

        # 构建完整的结果对象
        full_result = {
            "audio_file": audio_file,
            "prompt": prompt,
            "model": self.llm_client.model,
            "analyzed_at": datetime.now().isoformat(),
            "selected_ids": result["selected_ids"],
            "selected_segments": selected_segments,
            "reason": result["reason"],
            "summary": result["summary"],
            "total_segments": len(segments)
        }

        # 保存分析结果
        if save_path:
            self._save_analysis_result(full_result, save_path)
            if progress_callback:
                progress_callback(f"分析完成! 选中了 {len(result['selected_ids'])} 个片段，已保存到 {save_path}")
        else:
            if progress_callback:
                progress_callback(f"分析完成! 选中了 {len(result['selected_ids'])} 个片段")

        return full_result

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        return """你是一个专业的音频内容分析助手。你的任务是根据用户的需求，从语音识别结果中筛选出符合条件的语音片段。

请仔细分析每个语音片段的内容，并判断是否符合用户的要求。

【重要】你必须只返回JSON格式的结果，不要包含任何其他文字说明。

返回的JSON格式如下（不要包含markdown代码块标记）：
{"selected_ids": [0, 2, 5], "reason": "选择原因", "summary": "内容总结"}

字段说明：
- selected_ids: 符合条件的片段ID数组（整数数组）
- reason: 选择这些片段的原因（字符串）
- summary: 对选中片段的内容总结（字符串）

注意事项：
1. 片段ID必须从0开始，与输入的segments对应
2. 如果没有任何片段符合要求，selected_ids应为空数组[]
3. reason和summary用中文描述
4. 只返回JSON，不要添加任何解释或标记"""

    def _build_user_content(
        self,
        segments: List[Dict[str, Any]],
        user_prompt: str
    ) -> str:
        """构建用户请求内容"""
        # 格式化片段列表
        segments_text = ""
        for seg in segments:
            segments_text += f"[ID:{seg['id']}] 时间:{seg['start']}-{seg['end']}秒\n"
            segments_text += f"内容:{seg['text']}\n\n"

        content = f"""用户需求：{user_prompt}

语音识别结果：
{segments_text}

请根据用户需求，从以上语音片段中筛选出符合要求的内容。"""

        return content

    def _parse_response(
        self,
        response: Dict[str, Any],
        segments: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """解析大模型响应"""
        import re

        try:
            content = response["choices"][0]["message"]["content"].strip()

            # 尝试直接解析JSON
            try:
                result = json.loads(content)
            except json.JSONDecodeError:
                # 尝试提取markdown代码块中的JSON
                json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group(1))
                else:
                    # 尝试提取任何JSON对象
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        result = json.loads(json_match.group(0))
                    else:
                        # 最后尝试：提取所有数字作为ID
                        numbers = re.findall(r'\d+', content)
                        selected_ids = [int(n) for n in numbers if 0 <= int(n) < len(segments)]

                        return {
                            "selected_ids": selected_ids,
                            "reason": "从响应中提取的ID",
                            "summary": content[:500],
                            "raw_response": content
                        }

            # 验证返回的ID是否有效
            valid_ids = set(seg["id"] for seg in segments)
            selected_ids = result.get("selected_ids", [])

            # 确保是整数列表
            selected_ids = [int(id_) if isinstance(id_, str) else id_ for id_ in selected_ids]

            # 过滤无效ID
            selected_ids = [id_ for id_ in selected_ids if id_ in valid_ids]

            return {
                "selected_ids": selected_ids,
                "reason": result.get("reason", ""),
                "summary": result.get("summary", ""),
                "raw_response": content
            }

        except (KeyError, IndexError) as e:
            raise Exception(f"响应解析失败: {str(e)}")

    def _save_analysis_result(self, result: Dict[str, Any], save_path: str) -> None:
        """保存分析结果到JSON文件"""
        os.makedirs(os.path.dirname(save_path) if os.path.dirname(save_path) else ".", exist_ok=True)

        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    def get_selected_segments(
        self,
        segments: List[Dict[str, Any]],
        selected_ids: List[int]
    ) -> List[Dict[str, Any]]:
        """
        根据ID列表获取选中的片段

        Args:
            segments: 所有片段列表
            selected_ids: 选中的ID列表

        Returns:
            选中的片段列表（按时间排序）
        """
        id_to_segment = {seg["id"]: seg for seg in segments}
        selected = [id_to_segment[id_] for id_ in selected_ids if id_ in id_to_segment]

        # 按开始时间排序
        selected.sort(key=lambda x: x["start"])

        return selected


class SegmentExtractor:
    """片段提取器 - 提供便捷的提取接口"""

    @staticmethod
    def extract_by_prompt(
        api_key: str,
        provider: str = "DeepSeek",
        segments: List[Dict[str, Any]] = None,
        json_path: str = None,
        prompt: str = "",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        根据提示词提取片段（便捷方法）

        Args:
            api_key: API密钥
            provider: 模型提供商
            segments: 片段列表（与json_path二选一）
            json_path: JSON文件路径（与segments二选一）
            prompt: 用户提示词
            progress_callback: 进度回调

        Returns:
            提取结果
        """
        from src.llm.client import LLMManager
        from src.utils.json_handler import JSONHandler

        # 获取片段数据
        if json_path:
            data = JSONHandler.load_transcription(json_path)
            segments = data.get("segments", [])
        elif not segments:
            raise ValueError("必须提供 segments 或 json_path")

        # 创建客户端和分析器
        client = LLMManager.create_client(provider, api_key)
        analyzer = ContentAnalyzer(client)

        # 执行分析
        result = analyzer.analyze(segments, prompt, progress_callback)

        # 获取选中的片段
        selected_segments = analyzer.get_selected_segments(segments, result["selected_ids"])

        return {
            "selected_ids": result["selected_ids"],
            "selected_segments": selected_segments,
            "reason": result["reason"],
            "summary": result["summary"]
        }


if __name__ == "__main__":
    # 测试代码
    test_segments = [
        {"id": 0, "start": 0.0, "end": 3.5, "text": "今天我们聊聊人工智能的发展"},
        {"id": 1, "start": 4.0, "end": 7.2, "text": "AI技术正在改变我们的生活"},
        {"id": 2, "start": 8.0, "end": 11.5, "text": "下面讲讲今天的天气情况"},
    ]

    # 示例：需要API密钥
    # result = SegmentExtractor.extract_by_prompt(
    #     api_key="your_api_key",
    #     segments=test_segments,
    #     prompt="找出所有关于AI的讨论"
    # )
    # print("选中的片段:", result["selected_ids"])
    # print("原因:", result["reason"])
