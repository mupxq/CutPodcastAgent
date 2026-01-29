"""CutPodcastAgent 主入口"""
import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """主函数 - 启动 Flask Web 服务"""
    # 确保目录存在
    os.makedirs("output", exist_ok=True)
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    # 导入并启动 Flask 应用
    from web.app import app
    app.run(host='0.0.0.0', port=5010, debug=True)


if __name__ == "__main__":
    main()
