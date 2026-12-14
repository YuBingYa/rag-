"""项目路径常量。"""
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]  # backend/
PROJECT_DIR = BACKEND_DIR.parent                   # 项目根目录
UPLOAD_DIR = BACKEND_DIR / "uploads"               # 上传文件存放
FRONTEND_DIST = PROJECT_DIR / "frontend" / "dist"  # 前端构建产物
