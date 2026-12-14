import sys
from pathlib import Path

# 让测试能 import app.*（backend 目录加入 sys.path）
sys.path.insert(0, str(Path(__file__).resolve().parent))
