// CutPodcastAgent 前端逻辑

let currentResultPath = null;
let currentSegments = [];
let inputMethod = 'local';
let progressInterval = null;

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    loadJsonFiles();
    setupFileUpload();
    loadModels();
    loadAnalysisFiles();
    loadClipFiles();
});

// 设置文件上传
function setupFileUpload() {
    const fileInput = document.getElementById('fileInput');
    const uploadArea = document.getElementById('uploadArea');

    // 点击上传区域
    uploadArea.addEventListener('click', () => fileInput.click());

    // 文件选择
    fileInput.addEventListener('change', handleFileSelect);

    // 拖放上传
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileUpload(files[0]);
        }
    });
}

// 切换输入方式
document.getElementById('toggleMethodBtn').addEventListener('click', function() {
    const methods = document.querySelectorAll('.input-method');
    methods.forEach(m => m.classList.remove('active'));

    if (inputMethod === 'local') {
        inputMethod = 'upload';
        methods[1].classList.add('active');
        this.textContent = '切换到本地路径模式';
    } else {
        inputMethod = 'local';
        methods[0].classList.add('active');
        this.textContent = '切换到上传文件模式';
    }
});

// 处理文件选择
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFileUpload(file);
    }
}

// 处理文件上传
async function handleFileUpload(file) {
    const uploadStatus = document.getElementById('uploadStatus');
    uploadStatus.textContent = '上传中: ' + file.name;

    const formData = new FormData();
    formData.append('audio', file);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();

        if (result.success) {
            uploadStatus.textContent = '上传成功: ' + result.filename;
            uploadStatus.style.color = 'var(--success-color)';
            // 设置到路径输入框（用于后续处理）
            document.getElementById('audioPath').value = result.path;
        } else {
            uploadStatus.textContent = '上传失败: ' + result.error;
            uploadStatus.style.color = 'var(--danger-color)';
        }
    } catch (error) {
        uploadStatus.textContent = '上传失败: ' + error.message;
        uploadStatus.style.color = 'var(--danger-color)';
    }
}

// 开始转写
async function startTranscription() {
    const audioPath = document.getElementById('audioPath').value.trim();
    const modelSize = document.querySelector('input[name="model"]:checked').value;
    const language = document.querySelector('input[name="language"]:checked').value;
    const outputPath = document.getElementById('outputPath').value.trim();

    if (!audioPath) {
        alert('请提供音频文件路径或上传文件');
        return;
    }

    // 禁用按钮
    const btn = document.getElementById('transcribeBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="btn-icon">⏳</span> 识别中...';

    // 显示进度
    document.getElementById('progressSection').style.display = 'block';
    document.getElementById('resultCard').style.display = 'none';

    // 发起转写请求
    try {
        const response = await fetch('/api/transcribe', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                audio_path: audioPath,
                model_size: modelSize,
                language: language,
                output_path: outputPath
            })
        });

        const result = await response.json();

        if (result.success) {
            // 开始轮询进度
            startProgressPolling();
        } else {
            alert('转写启动失败: ' + result.error);
            resetUI();
        }
    } catch (error) {
        alert('请求失败: ' + error.message);
        resetUI();
    }
}

// 开始轮询进度
function startProgressPolling() {
    progressInterval = setInterval(async () => {
        try {
            const response = await fetch('/api/progress');
            const data = await response.json();

            updateProgress(data);

            if (data.status === 'completed') {
                clearInterval(progressInterval);
                showResult(data);
                loadJsonFiles();
            } else if (data.status === 'error') {
                clearInterval(progressInterval);
                alert('转写失败: ' + (data.error || data.message));
                resetUI();
            }
        } catch (error) {
            console.error('获取进度失败:', error);
        }
    }, 500);
}

// 更新进度显示
function updateProgress(data) {
    const progressFill = document.getElementById('progressFill');
    const progressMessage = document.getElementById('progressMessage');

    progressMessage.textContent = data.message || '处理中...';

    if (data.status === 'loading') {
        progressFill.style.width = '30%';
    } else if (data.status === 'transcribing') {
        progressFill.style.width = '70%';
    } else if (data.status === 'completed') {
        progressFill.style.width = '100%';
    }
}

// 显示结果
function showResult(data) {
    currentResultPath = data.output_path;

    const resultInfo = document.getElementById('resultInfo');
    resultInfo.innerHTML = `
        <p><strong>识别完成！</strong></p>
        <p>共识别到 <strong>${data.segments_count}</strong> 个语音片段</p>
        <p>JSON 文件已保存到: <code>${data.output_path}</code></p>
    `;

    document.getElementById('resultCard').style.display = 'block';
    document.getElementById('progressSection').style.display = 'none';

    resetUI();
}

// 重置UI状态
function resetUI() {
    const btn = document.getElementById('transcribeBtn');
    btn.disabled = false;
    btn.innerHTML = '<span class="btn-icon">▶</span> 开始识别';
}

// 下载结果
function downloadResult() {
    if (currentResultPath) {
        const filename = currentResultPath.split('/').pop();
        window.location.href = `/output/${filename}`;
    }
}

// 查看片段
async function viewSegments() {
    if (currentResultPath) {
        const filename = currentResultPath.split('/').pop();
        try {
            const response = await fetch(`/api/json-file/${filename}`);
            const result = await response.json();

            if (result.success) {
                currentSegments = result.data.segments || [];
                displaySegments(currentSegments);
            }
        } catch (error) {
            alert('加载片段失败: ' + error.message);
        }
    }
}

// 显示片段列表
function displaySegments(segments) {
    const segmentsView = document.getElementById('segmentsView');
    const segmentsList = document.getElementById('segmentsList');

    segmentsList.innerHTML = segments.map(seg => `
        <div class="segment-item">
            <div class="segment-time">${formatTime(seg.start)} - ${formatTime(seg.end)}</div>
            <div class="segment-text">${escapeHtml(seg.text)}</div>
        </div>
    `).join('');

    segmentsView.style.display = 'block';
}

// 格式化时间
function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// 转义HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 加载JSON文件列表
async function loadJsonFiles() {
    try {
        const response = await fetch('/api/json-files');
        const data = await response.json();

        const filesList = document.getElementById('filesList');

        if (data.files && data.files.length > 0) {
            filesList.innerHTML = data.files.map(file => `
                <div class="file-item">
                    <div class="file-info">
                        <div class="file-name">${escapeHtml(file.name)}</div>
                        <div class="file-meta">${formatFileSize(file.size)} · ${formatDate(file.modified)}</div>
                    </div>
                    <div class="file-actions">
                        <button class="btn btn-secondary btn-sm" onclick="viewJsonFile('${file.name}')">查看</button>
                        <button class="btn btn-success btn-sm" onclick="downloadJsonFile('${file.name}')">下载</button>
                    </div>
                </div>
            `).join('');
        } else {
            filesList.innerHTML = '<p class="empty-state">暂无历史记录</p>';
        }
    } catch (error) {
        console.error('加载文件列表失败:', error);
    }
}

// 查看JSON文件
async function viewJsonFile(filename) {
    try {
        const response = await fetch(`/api/json-file/${filename}`);
        const result = await response.json();

        if (result.success) {
            currentResultPath = 'output/' + filename;
            currentSegments = result.data.segments || [];

            document.getElementById('resultInfo').innerHTML = `
                <p><strong>文件:</strong> ${escapeHtml(filename)}</p>
                <p><strong>音频:</strong> ${escapeHtml(result.data.audio_file || 'N/A')}</p>
                <p><strong>时长:</strong> ${result.data.duration ? result.data.duration.toFixed(2) + ' 秒' : 'N/A'}</p>
                <p><strong>模型:</strong> ${escapeHtml(result.data.model || 'N/A')}</p>
                <p><strong>片段数量:</strong> ${currentSegments.length}</p>
            `;

            document.getElementById('resultCard').style.display = 'block';
            displaySegments(currentSegments);
        }
    } catch (error) {
        alert('加载文件失败: ' + error.message);
    }
}

// 下载JSON文件
function downloadJsonFile(filename) {
    window.location.href = `/output/${filename}`;
}

// 格式化文件大小
function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

// 格式化日期
function formatDate(timestamp) {
    const date = new Date(timestamp * 1000);
    return date.toLocaleString('zh-CN');
}

// 重置表单
function resetForm() {
    document.getElementById('audioPath').value = '';
    document.getElementById('outputPath').value = '';
    document.getElementById('uploadStatus').textContent = '';
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultCard').style.display = 'none';
    document.getElementById('segmentsView').style.display = 'none';
    currentResultPath = null;
    currentSegments = [];
}

// ========== 剪辑相关功能 ==========

let selectedSegments = [];
let clipOutputPath = null;

// 加载模型列表
async function loadModels() {
    try {
        const response = await fetch('/api/models');
        const data = await response.json();

        const clipModel = document.getElementById('clipModel');
        const keyModelSelect = document.getElementById('keyModelSelect');

        clipModel.innerHTML = '';
        keyModelSelect.innerHTML = '';

        if (data.models && data.models.length > 0) {
            data.models.forEach(model => {
                const option = document.createElement('option');
                option.value = model.name;
                option.textContent = model.name + (model.has_key ? ' ✓' : '');
                clipModel.appendChild(option);

                const keyOption = option.cloneNode(true);
                keyModelSelect.appendChild(keyOption);
            });
        } else {
            clipModel.innerHTML = '<option value="">暂无可用模型</option>';
        }
    } catch (error) {
        console.error('加载模型列表失败:', error);
    }
}

// 打开配置模态框
function openConfigModal() {
    document.getElementById('configModal').style.display = 'flex';
}

// 关闭配置模态框
function closeConfigModal() {
    document.getElementById('configModal').style.display = 'none';
}

// 保存API密钥
async function saveApiKey() {
    const modelName = document.getElementById('keyModelSelect').value;
    const apiKey = document.getElementById('apiKeyInput').value;

    if (!modelName) {
        alert('请选择模型');
        return;
    }

    if (!apiKey) {
        alert('请输入API密钥');
        return;
    }

    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                action: 'set_api_key',
                model_name: modelName,
                api_key: apiKey
            })
        });

        const result = await response.json();

        if (result.success) {
            alert('API密钥保存成功!');
            closeConfigModal();
            loadModels();
        } else {
            alert('保存失败: ' + result.error);
        }
    } catch (error) {
        alert('保存失败: ' + error.message);
    }
}

// 开始分析
async function startAnalyze() {
    const jsonPath = document.getElementById('clipJsonPath').value;
    const prompt = document.getElementById('clipPrompt').value.trim();
    const modelName = document.getElementById('clipModel').value;

    if (!jsonPath) {
        alert('请先选择JSON文件（从历史记录中点击"查看"）');
        return;
    }

    if (!prompt) {
        alert('请输入剪辑需求');
        return;
    }

    if (!modelName) {
        alert('请选择模型');
        return;
    }

    // 禁用按钮
    document.getElementById('analyzeBtn').disabled = true;
    document.getElementById('clipProgressSection').style.display = 'block';
    document.getElementById('clipProgressMessage').textContent = '正在分析内容...';

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                json_path: jsonPath,
                prompt: prompt,
                model_name: modelName
            })
        });

        const result = await response.json();

        if (result.success) {
            // 开始轮询进度
            pollClippingProgress();
        } else {
            alert('分析启动失败: ' + result.error);
            resetClipUI();
        }
    } catch (error) {
        alert('请求失败: ' + error.message);
        resetClipUI();
    }
}

// 轮询剪辑进度
async function pollClippingProgress() {
    const interval = setInterval(async () => {
        try {
            const response = await fetch('/api/clipping-progress');
            const data = await response.json();

            updateClipProgress(data);

            if (data.status === 'analyzed') {
                clearInterval(interval);
                showAnalysisResult(data);
            } else if (data.status === 'completed') {
                clearInterval(interval);
                showClipComplete(data);
            } else if (data.status === 'error') {
                clearInterval(interval);
                alert('处理失败: ' + (data.error || data.message));
                resetClipUI();
            }
        } catch (error) {
            console.error('获取进度失败:', error);
        }
    }, 500);
}

// 更新剪辑进度
function updateClipProgress(data) {
    const message = data.message || '处理中...';
    document.getElementById('clipProgressMessage').textContent = message;

    if (data.status === 'analyzing') {
        document.getElementById('clipProgressFill').style.width = '50%';
    } else if (data.status === 'clipping') {
        document.getElementById('clipProgressFill').style.width = '80%';
    } else if (data.status === 'completed') {
        document.getElementById('clipProgressFill').style.width = '100%';
    }
}

// 显示分析结果
function showAnalysisResult(data) {
    selectedSegments = data.selected_segments || [];

    document.getElementById('selectedCount').textContent = selectedSegments.length;
    document.getElementById('selectedReason').textContent = data.reason || '';
    document.getElementById('selectedSummary').textContent = data.summary || '';

    // 显示下载链接
    if (data.analysis_path) {
        const filename = data.analysis_path.split('/').pop();
        const downloadLink = document.getElementById('downloadAnalysisLink');
        downloadLink.href = `/output/analysis/${filename}`;
        downloadLink.style.display = 'inline-block';
    }

    // 显示分析结果和剪辑按钮
    document.getElementById('clipActions').style.display = 'block';
    document.getElementById('analyzeBtn').disabled = false;
    document.getElementById('clipProgressSection').style.display = 'none';

    // 刷新分析文件列表
    loadAnalysisFiles();
}

// 开始剪辑
async function startClip() {
    if (selectedSegments.length === 0) {
        alert('没有可剪辑的片段');
        return;
    }

    const jsonPath = document.getElementById('clipJsonPath').value;

    document.getElementById('clipBtn').disabled = true;
    document.getElementById('clipProgressSection').style.display = 'block';
    document.getElementById('clipProgressMessage').textContent = '正在剪辑音频...';

    try {
        const response = await fetch('/api/clip', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                json_path: jsonPath,
                segments: selectedSegments,
                output_filename: 'clip_' + Date.now() + '.mp3'
            })
        });

        const result = await response.json();

        if (result.success) {
            pollClippingProgress();
        } else {
            alert('剪辑启动失败: ' + result.error);
            resetClipUI();
        }
    } catch (error) {
        alert('请求失败: ' + error.message);
        resetClipUI();
    }
}

// 显示剪辑完成
function showClipComplete(data) {
    clipOutputPath = data.output_path;

    document.getElementById('clipComplete').style.display = 'block';
    document.getElementById('clipProgressSection').style.display = 'none';
    document.getElementById('clipBtn').disabled = false;
}

// 下载剪辑后的音频
function downloadClip() {
    if (clipOutputPath) {
        const filename = clipOutputPath.split('/').pop();
        window.location.href = `/output/clips/${filename}`;
    }
}

// 重置剪辑UI
function resetClipUI() {
    document.getElementById('analyzeBtn').disabled = false;
    document.getElementById('clipBtn').disabled = true;
    document.getElementById('clipProgressSection').style.display = 'none';
    document.getElementById('clipActions').style.display = 'none';
    document.getElementById('clipComplete').style.display = 'none';
    document.getElementById('downloadAnalysisLink').style.display = 'none';
}

// Tab切换
function switchTab(tabName) {
    // 隐藏所有tab内容
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));

    // 显示选中的tab
    document.getElementById(tabName + 'Tab').classList.add('active');

    // 高亮对应的按钮
    event.target.classList.add('active');

    // 加载对应的文件列表
    if (tabName === 'transcription') {
        loadJsonFiles();
    } else if (tabName === 'analysis') {
        loadAnalysisFiles();
    } else if (tabName === 'clips') {
        loadClipFiles();
    }
}

// 加载分析文件列表
async function loadAnalysisFiles() {
    try {
        const response = await fetch('/api/analysis-files');
        const data = await response.json();

        const analysisList = document.getElementById('analysisList');

        if (data.files && data.files.length > 0) {
            analysisList.innerHTML = data.files.map(file => `
                <div class="file-item">
                    <div class="file-info">
                        <div class="file-name">${escapeHtml(file.name)}</div>
                        <div class="file-meta">
                            📁 ${escapeHtml(file.audio_file || 'N/A')} |
                            📝 ${escapeHtml(file.prompt || 'N/A')}
                        </div>
                        <div class="file-meta">
                            选中 ${file.selected_count} 个片段 · ${formatFileSize(file.size)} · ${formatDate(file.modified)}
                        </div>
                    </div>
                    <div class="file-actions">
                        <button class="btn btn-secondary btn-sm" onclick="viewAnalysisFile('${file.name}')">查看</button>
                        <button class="btn btn-success btn-sm" onclick="downloadAnalysisFile('${file.name}')">下载</button>
                    </div>
                </div>
            `).join('');
        } else {
            analysisList.innerHTML = '<p class="empty-state">暂无分析记录</p>';
        }
    } catch (error) {
        console.error('加载分析文件列表失败:', error);
    }
}

// 查看分析文件
async function viewAnalysisFile(filename) {
    try {
        const response = await fetch(`/api/analysis-file/${filename}`);
        const result = await response.json();

        if (result.success) {
            const data = result.data;
            currentResultPath = 'output/analysis/' + filename;
            selectedSegments = data.selected_segments || [];

            // 填充转录文件路径（用于后续剪辑）
            const audioFileName = (data.audio_file || '').replace(/\.(json|mp3|wav)$/, '');
            document.getElementById('clipJsonPath').value = `output/${audioFileName}_transcription.json`;

            // 显示剪辑区域
            document.getElementById('clipSection').style.display = 'block';

            // 显示分析结果
            document.getElementById('clipActions').style.display = 'block';
            document.getElementById('selectedCount').textContent = selectedSegments.length;
            document.getElementById('selectedReason').textContent = data.reason || '';
            document.getElementById('selectedSummary').textContent = data.summary || '';

            // 显示下载链接
            const downloadLink = document.getElementById('downloadAnalysisLink');
            downloadLink.href = `/output/analysis/${filename}`;
            downloadLink.style.display = 'inline-block';

            // 启用剪辑按钮
            document.getElementById('clipBtn').disabled = false;

            // 滚动到剪辑区域
            document.getElementById('clipSection').scrollIntoView({ behavior: 'smooth' });
        }
    } catch (error) {
        alert('加载文件失败: ' + error.message);
    }
}

// 下载分析文件
function downloadAnalysisFile(filename) {
    window.location.href = `/output/analysis/${filename}`;
}

// 加载剪辑文件列表
async function loadClipFiles() {
    try {
        const response = await fetch('/api/clip-files');
        const data = await response.json();

        const clipsList = document.getElementById('clipsList');

        if (data.files && data.files.length > 0) {
            clipsList.innerHTML = data.files.map(file => `
                <div class="file-item">
                    <div class="file-info">
                        <div class="file-name">${escapeHtml(file.name)}</div>
                        <div class="file-meta">
                            🎵 音频文件 · ${formatFileSize(file.size)} · ${formatDate(file.modified)}
                        </div>
                    </div>
                    <div class="file-actions">
                        <button class="btn btn-success btn-sm" onclick="downloadClipFile('${file.name}')">下载</button>
                    </div>
                </div>
            `).join('');
        } else {
            clipsList.innerHTML = '<p class="empty-state">暂无剪辑记录</p>';
        }
    } catch (error) {
        console.error('加载剪辑文件列表失败:', error);
    }
}

// 下载剪辑文件
function downloadClipFile(filename) {
    window.location.href = `/output/clips/${filename}`;
}

// 从历史记录查看时显示剪辑区域
const originalViewJsonFile = viewJsonFile;
viewJsonFile = async function(filename) {
    await originalViewJsonFile(filename);

    // 显示剪辑区域
    document.getElementById('clipSection').style.display = 'block';
    document.getElementById('clipJsonPath').value = 'output/' + filename;

    // 重置剪辑区域的状态
    document.getElementById('clipActions').style.display = 'none';
    document.getElementById('clipComplete').style.display = 'none';
    document.getElementById('clipProgressSection').style.display = 'none';
};
