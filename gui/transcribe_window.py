"""语音识别GUI窗口"""
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os
import threading

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.asr.whisper import WhisperTranscriber
from src.utils.json_handler import JSONHandler


class TranscribeWindow:
    """语音识别窗口"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CutPodcastAgent - 语音识别")
        self.root.geometry("700x550")

        self.transcriber = None
        self.audio_path = ""
        self.output_path = ""

        self.setup_ui()

    def setup_ui(self):
        """设置UI界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        row = 0

        # 标题
        title_label = ttk.Label(
            main_frame,
            text="语音识别 (Whisper)",
            font=("Arial", 16, "bold")
        )
        title_label.grid(row=row, column=0, columnspan=3, pady=(0, 20))
        row += 1

        # 音频文件选择
        ttk.Label(main_frame, text="音频文件:").grid(row=row, column=0, sticky=tk.W, pady=10)
        row += 1

        audio_frame = ttk.Frame(main_frame)
        audio_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        audio_frame.columnconfigure(0, weight=1)

        self.audio_entry = ttk.Entry(audio_frame, width=50)
        self.audio_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))

        ttk.Button(
            audio_frame,
            text="浏览",
            command=self.select_audio_file
        ).grid(row=0, column=1)
        row += 1

        # 模型大小选择
        ttk.Label(main_frame, text="模型大小:").grid(row=row, column=0, sticky=tk.W, pady=10)
        row += 1

        model_frame = ttk.Frame(main_frame)
        model_frame.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))

        self.model_var = tk.StringVar(value="base")
        for model in WhisperTranscriber.MODEL_SIZES:
            ttk.Radiobutton(
                model_frame,
                text=model.upper(),
                variable=self.model_var,
                value=model
            ).pack(side=tk.LEFT, padx=10)
        row += 1

        # 语言选择
        ttk.Label(main_frame, text="语言:").grid(row=row, column=0, sticky=tk.W, pady=10)
        row += 1

        self.language_var = tk.StringVar(value="zh")
        language_frame = ttk.Frame(main_frame)
        language_frame.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))

        languages = [("中文", "zh"), ("英文", "en"), ("日文", "ja"), ("自动", None)]
        for text, value in languages:
            ttk.Radiobutton(
                language_frame,
                text=text,
                variable=self.language_var,
                value=value if value else ""
            ).pack(side=tk.LEFT, padx=10)
        row += 1

        # 输出路径选择
        ttk.Label(main_frame, text="输出JSON:").grid(row=row, column=0, sticky=tk.W, pady=10)
        row += 1

        output_frame = ttk.Frame(main_frame)
        output_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        output_frame.columnconfigure(0, weight=1)

        self.output_entry = ttk.Entry(output_frame, width=50)
        self.output_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))

        ttk.Button(
            output_frame,
            text="浏览",
            command=self.select_output_file
        ).grid(row=0, column=1)
        row += 1

        # 进度显示
        ttk.Label(main_frame, text="进度:").grid(row=row, column=0, sticky=tk.W, pady=10)
        row += 1

        self.progress_var = tk.StringVar(value="等待开始...")
        progress_label = ttk.Label(main_frame, textvariable=self.progress_var)
        progress_label.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))
        row += 1

        # 进度条
        self.progress_bar = ttk.Progressbar(
            main_frame,
            mode="indeterminate",
            length=400
        )
        self.progress_bar.grid(row=row, column=0, columnspan=3, pady=(0, 20))
        row += 1

        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=3, pady=20)

        self.transcribe_btn = ttk.Button(
            button_frame,
            text="开始识别",
            command=self.start_transcription
        )
        self.transcribe_btn.pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="清空",
            command=self.clear_form
        ).pack(side=tk.LEFT, padx=5)
        row += 1

        # 结果显示
        ttk.Label(main_frame, text="识别结果:").grid(row=row, column=0, sticky=tk.W, pady=(10, 5))
        row += 1

        result_frame = ttk.Frame(main_frame)
        result_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)

        self.result_text = tk.Text(result_frame, height=8, width=70, wrap=tk.WORD)
        self.result_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.result_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.result_text.configure(yscrollcommand=scrollbar.set)
        row += 1

        # 配置主框架的行权重
        main_frame.rowconfigure(row, weight=1)

    def select_audio_file(self):
        """选择音频文件"""
        file_path = filedialog.askopenfilename(
            title="选择音频文件",
            filetypes=[
                ("音频文件", "*.mp3 *.wav *.m4a *.mp4 *.flac *.ogg"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.audio_path = file_path
            self.audio_entry.delete(0, tk.END)
            self.audio_entry.insert(0, file_path)

            # 自动设置输出路径
            if not self.output_path:
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                default_output = os.path.join("output", f"{base_name}_transcription.json")
                self.output_entry.delete(0, tk.END)
                self.output_entry.insert(0, default_output)

    def select_output_file(self):
        """选择输出文件"""
        file_path = filedialog.asksaveasfilename(
            title="保存JSON文件",
            defaultextension=".json",
            filetypes=[
                ("JSON文件", "*.json"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.output_path = file_path
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, file_path)

    def update_progress(self, message: str):
        """更新进度显示"""
        self.progress_var.set(message)
        self.root.update_idletasks()

    def start_transcription(self):
        """开始识别"""
        # 验证输入
        audio_path = self.audio_entry.get().strip()
        if not audio_path:
            messagebox.showerror("错误", "请选择音频文件")
            return

        if not os.path.exists(audio_path):
            messagebox.showerror("错误", f"音频文件不存在: {audio_path}")
            return

        output_path = self.output_entry.get().strip()
        if not output_path:
            messagebox.showerror("错误", "请设置输出JSON文件路径")
            return

        # 禁用按钮
        self.transcribe_btn.config(state="disabled")
        self.progress_bar.start()

        # 在后台线程执行识别
        thread = threading.Thread(
            target=self._transcribe_thread,
            args=(audio_path, output_path),
            daemon=True
        )
        thread.start()

    def _transcribe_thread(self, audio_path: str, output_path: str):
        """识别线程"""
        try:
            model_size = self.model_var.get()
            language = self.language_var.get() or None

            # 创建转写器
            self.transcriber = WhisperTranscriber(
                model_size=model_size,
                language=language
            )

            # 执行转写
            result = self.transcriber.transcribe(
                audio_path,
                progress_callback=lambda msg: self.root.after(0, lambda: self.update_progress(msg))
            )

            # 保存结果
            self.root.after(0, lambda: self.update_progress("正在保存JSON文件..."))
            success = JSONHandler.save_transcription(result, output_path)

            if success:
                # 显示结果摘要
                summary = JSONHandler.get_segments_summary(output_path)

                self.root.after(0, lambda: self._show_success(summary, output_path))
            else:
                self.root.after(0, lambda: self._show_error("保存JSON文件失败"))

        except Exception as e:
            self.root.after(0, lambda: self._show_error(f"识别失败: {str(e)}"))

    def _show_success(self, summary: str, output_path: str):
        """显示成功结果"""
        self.progress_bar.stop()
        self.transcribe_btn.config(state="normal")
        self.update_progress("识别完成!")

        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, summary + "\n\n")
        self.result_text.insert(tk.END, f"JSON文件已保存到:\n{output_path}")

        segments = JSONHandler.get_segments(output_path)
        messagebox.showinfo("成功", f"识别完成!\n共 {len(segments)} 个片段\n已保存到: {output_path}")

    def _show_error(self, message: str):
        """显示错误"""
        self.progress_bar.stop()
        self.transcribe_btn.config(state="normal")
        self.update_progress("识别失败")
        messagebox.showerror("错误", message)

    def clear_form(self):
        """清空表单"""
        self.audio_entry.delete(0, tk.END)
        self.output_entry.delete(0, tk.END)
        self.result_text.delete(1.0, tk.END)
        self.progress_var.set("等待开始...")
        self.audio_path = ""
        self.output_path = ""


def main():
    """主函数"""
    root = tk.Tk()
    app = TranscribeWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
