"""CutPodcastAgent Flask Web 应用"""
import os
import sys
import json
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.asr.whisper import WhisperTranscriber
from src.utils.json_handler import JSONHandler
from src.utils.config import get_config
from src.llm.client import LLMManager
from src.analysis.analyzer import ContentAnalyzer
from src.audio.clipper import AudioClipper

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB 最大上传

# 全局转写器实例
transcriber = None
transcription_progress = {"status": "idle", "message": "", "progress": 0}

# 剪辑相关全局变量
clipping_progress = {"status": "idle", "message": "", "progress": 0}

# 确保输出目录存在
os.makedirs("output", exist_ok=True)
os.makedirs("output/analysis", exist_ok=True)
os.makedirs("output/clips", exist_ok=True)
os.makedirs("uploads", exist_ok=True)


def init_transcriber(model_size: str, language: str):
    """初始化转写器"""
    global transcriber
    transcriber = WhisperTranscriber(model_size=model_size, language=language)


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/transcribe', methods=['POST'])
def transcribe():
    """处理转写请求"""
    data = request.json
    audio_path = data.get('audio_path')
    model_size = data.get('model_size', 'base')
    language = data.get('language', 'zh')
    output_path = data.get('output_path')

    # 验证输入
    if not audio_path:
        return jsonify({"success": False, "error": "请提供音频文件路径"}), 400

    if not os.path.exists(audio_path):
        return jsonify({"success": False, "error": f"音频文件不存在: {audio_path}"}), 400

    if not output_path:
        # 生成默认输出路径
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        output_path = os.path.join("output", f"{base_name}_transcription.json")

    # 更新进度状态
    transcription_progress["status"] = "loading"
    transcription_progress["message"] = "正在加载模型..."
    transcription_progress["progress"] = 0

    # 在后台线程执行转写
    def transcribe_thread():
        global transcription_progress
        try:
            init_transcriber(model_size, language)

            def progress_callback(msg):
                transcription_progress["message"] = msg

            result = transcriber.transcribe(audio_path, progress_callback)

            transcription_progress["message"] = "正在保存JSON文件..."
            JSONHandler.save_transcription(result, output_path)

            segments_count = len(result.get("segments", []))
            transcription_progress["status"] = "completed"
            transcription_progress["message"] = f"识别完成! 共 {segments_count} 个片段"
            transcription_progress["progress"] = 100
            transcription_progress["output_path"] = output_path
            transcription_progress["segments_count"] = segments_count

        except Exception as e:
            transcription_progress["status"] = "error"
            transcription_progress["message"] = f"识别失败: {str(e)}"
            transcription_progress["error"] = str(e)

    thread = threading.Thread(target=transcribe_thread, daemon=True)
    thread.start()

    return jsonify({"success": True, "message": "转写任务已启动"})


@app.route('/api/progress')
def get_progress():
    """获取转写进度"""
    return jsonify(transcription_progress)


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """上传音频文件"""
    if 'audio' not in request.files:
        return jsonify({"success": False, "error": "没有文件"}), 400

    file = request.files['audio']
    if file.filename == '':
        return jsonify({"success": False, "error": "未选择文件"}), 400

    # 保存上传的文件
    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    save_path = os.path.join(upload_dir, filename)
    file.save(save_path)

    return jsonify({
        "success": True,
        "path": save_path,
        "filename": filename
    })


@app.route('/api/json-files')
def list_json_files():
    """列出所有JSON文件"""
    output_dir = "output"
    if not os.path.exists(output_dir):
        return jsonify({"files": []})

    files = []
    for filename in os.listdir(output_dir):
        if filename.endswith('.json'):
            filepath = os.path.join(output_dir, filename)
            files.append({
                "name": filename,
                "path": filepath,
                "size": os.path.getsize(filepath),
                "modified": os.path.getmtime(filepath)
            })

    files.sort(key=lambda x: x["modified"], reverse=True)
    return jsonify({"files": files})


@app.route('/api/json-file/<path:filename>')
def get_json_file(filename):
    """获取JSON文件内容"""
    filepath = os.path.join("output", filename)
    try:
        data = JSONHandler.load_transcription(filepath)
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 404


@app.route('/output/<path:filename>')
def download_output(filename):
    """下载输出文件"""
    return send_from_directory('output', filename, as_attachment=True)


@app.route('/uploads/<path:filename>')
def get_upload(filename):
    """获取上传的文件"""
    return send_from_directory('uploads', filename)


# ========== 剪辑相关 API ==========

@app.route('/api/models')
def get_models():
    """获取可用的模型列表"""
    config = get_config()
    models = config.get_models()

    # 返回模型信息（不包含API密钥）
    model_info = []
    for m in models:
        model_info.append({
            "name": m["name"],
            "has_key": bool(m.get("api_key"))
        })

    return jsonify({"models": model_info})


@app.route('/api/config', methods=['GET', 'POST'])
def manage_config():
    """获取或更新配置"""
    config = get_config()

    if request.method == 'GET':
        return jsonify({
            "models": config.get_models(),
            "available_models": config.get_available_models()
        })

    if request.method == 'POST':
        data = request.json
        action = data.get('action')

        if action == 'set_api_key':
            model_name = data.get('model_name')
            api_key = data.get('api_key')
            if model_name and api_key:
                config.set_model_api_key(model_name, api_key)
                config.save()
                return jsonify({"success": True})

        return jsonify({"success": False, "error": "无效的操作"}), 400


@app.route('/api/analyze', methods=['POST'])
def analyze_segments():
    """分析语音片段"""
    data = request.json
    json_path = data.get('json_path')
    prompt = data.get('prompt')
    model_name = data.get('model_name')

    # 验证输入
    if not json_path:
        return jsonify({"success": False, "error": "请提供JSON文件路径"}), 400

    if not prompt:
        return jsonify({"success": False, "error": "请提供分析提示词"}), 400

    if not model_name:
        return jsonify({"success": False, "error": "请选择模型"}), 400

    # 获取配置
    config = get_config()
    model_config = config.get_model_config(model_name)
    if not model_config or not model_config.get('api_key'):
        return jsonify({"success": False, "error": f"模型 {model_name} 未配置API密钥"}), 400

    # 更新进度
    clipping_progress["status"] = "analyzing"
    clipping_progress["message"] = "正在分析内容..."

    def analyze_thread():
        global clipping_progress
        try:
            # 加载JSON
            transcription_data = JSONHandler.load_transcription(json_path)
            segments = transcription_data.get("segments", [])
            audio_file = transcription_data.get("audio_file", "")

            # 创建分析器
            client = LLMManager.create_client(
                model_name,
                model_config["api_key"],
                {"base_url": model_config["base_url"], "model": model_config["model"]}
            )
            analyzer = ContentAnalyzer(client)

            def progress_callback(msg):
                clipping_progress["message"] = msg

            # 生成分析结果保存路径
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = os.path.splitext(os.path.basename(json_path))[0].replace("_transcription", "")
            analysis_save_path = os.path.join("output/analysis", f"{base_name}_analysis_{timestamp}.json")

            # 执行分析（保存结果）
            result = analyzer.analyze(
                segments,
                prompt,
                progress_callback,
                save_path=analysis_save_path,
                audio_file=audio_file
            )

            clipping_progress["status"] = "analyzed"
            clipping_progress["message"] = f"分析完成! 选中了 {len(result['selected_ids'])} 个片段"
            clipping_progress["selected_ids"] = result["selected_ids"]
            clipping_progress["selected_segments"] = result.get("selected_segments", [])
            clipping_progress["reason"] = result.get("reason", "")
            clipping_progress["summary"] = result.get("summary", "")
            clipping_progress["analysis_path"] = analysis_save_path

        except Exception as e:
            clipping_progress["status"] = "error"
            clipping_progress["message"] = f"分析失败: {str(e)}"
            clipping_progress["error"] = str(e)

    thread = threading.Thread(target=analyze_thread, daemon=True)
    thread.start()

    return jsonify({"success": True, "message": "分析任务已启动"})


@app.route('/api/clip', methods=['POST'])
def clip_audio():
    """剪辑音频"""
    data = request.json
    json_path = data.get('json_path')
    segments = data.get('segments')  # 选中的片段列表
    output_filename = data.get('output_filename', 'clip.mp3')

    # 验证输入
    if not json_path:
        return jsonify({"success": False, "error": "请提供JSON文件路径"}), 400

    if not segments:
        return jsonify({"success": False, "error": "请选择要剪辑的片段"}), 400

    # 加载JSON获取音频路径
    transcription_data = JSONHandler.load_transcription(json_path)
    audio_path = transcription_data.get("audio_path")

    if not audio_path or not os.path.exists(audio_path):
        return jsonify({"success": False, "error": f"找不到音频文件: {audio_path}"}), 400

    # 更新进度
    clipping_progress["status"] = "clipping"
    clipping_progress["message"] = "正在剪辑音频..."

    def clip_thread():
        global clipping_progress
        try:
            # 创建剪辑器
            clipper = AudioClipper(audio_path)

            # 输出路径
            output_dir = "output/clips"
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, output_filename)

            def progress_callback(msg):
                clipping_progress["message"] = msg

            # 执行剪辑
            result_path = clipper.clip_segments(segments, output_path, progress_callback=progress_callback)

            clipping_progress["status"] = "completed"
            clipping_progress["message"] = "剪辑完成!"
            clipping_progress["output_path"] = result_path

        except Exception as e:
            clipping_progress["status"] = "error"
            clipping_progress["message"] = f"剪辑失败: {str(e)}"
            clipping_progress["error"] = str(e)

    thread = threading.Thread(target=clip_thread, daemon=True)
    thread.start()

    return jsonify({"success": True, "message": "剪辑任务已启动"})


@app.route('/api/clipping-progress')
def get_clipping_progress():
    """获取剪辑进度"""
    return jsonify(clipping_progress)


@app.route('/output/clips/<path:filename>')
def download_clip(filename):
    """下载剪辑的音频"""
    return send_from_directory('output/clips', filename, as_attachment=True)


@app.route('/api/analysis-files')
def list_analysis_files():
    """列出所有分析结果文件"""
    analysis_dir = "output/analysis"
    if not os.path.exists(analysis_dir):
        return jsonify({"files": []})

    files = []
    for filename in os.listdir(analysis_dir):
        if filename.endswith('.json'):
            filepath = os.path.join(analysis_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                files.append({
                    "name": filename,
                    "path": filepath,
                    "size": os.path.getsize(filepath),
                    "modified": os.path.getmtime(filepath),
                    "audio_file": data.get("audio_file", ""),
                    "prompt": data.get("prompt", ""),
                    "selected_count": len(data.get("selected_ids", []))
                })
            except:
                files.append({
                    "name": filename,
                    "path": filepath,
                    "size": os.path.getsize(filepath),
                    "modified": os.path.getmtime(filepath),
                    "audio_file": "",
                    "prompt": "",
                    "selected_count": 0
                })

    files.sort(key=lambda x: x["modified"], reverse=True)
    return jsonify({"files": files})


@app.route('/api/clip-files')
def list_clip_files():
    """列出所有剪辑音频文件"""
    clips_dir = "output/clips"
    if not os.path.exists(clips_dir):
        return jsonify({"files": []})

    files = []
    for filename in os.listdir(clips_dir):
        if filename.endswith('.mp3'):
            filepath = os.path.join(clips_dir, filename)
            files.append({
                "name": filename,
                "path": filepath,
                "size": os.path.getsize(filepath),
                "modified": os.path.getmtime(filepath)
            })

    files.sort(key=lambda x: x["modified"], reverse=True)
    return jsonify({"files": files})


@app.route('/output/analysis/<path:filename>')
def download_analysis(filename):
    """下载分析结果文件"""
    return send_from_directory('output/analysis', filename, as_attachment=True)


@app.route('/api/analysis-file/<path:filename>')
def get_analysis_file(filename):
    """获取分析文件内容"""
    filepath = os.path.join("output/analysis", filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 404


def main():
    """主函数"""
    os.makedirs("output", exist_ok=True)
    os.makedirs("uploads", exist_ok=True)

    print("=" * 50)
    print("CutPodcastAgent Web 服务启动")
    print("=" * 50)
    print("访问地址: http://localhost:5000")
    print("=" * 50)

    app.run(host='0.0.0.0', port=5000, debug=True)


if __name__ == '__main__':
    main()
