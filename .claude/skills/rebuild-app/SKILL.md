---
name: rebuild-app
description: 重新构建「课程知识库问答系统」的前端并重启后端，让改动生效。当用户说"重新构建""重新打包""build""重启后端""部署到本地"时使用。
---

# rebuild-app —— 重新构建前端并重启后端

本项目不是打包成安装包的桌面应用，而是 Web 应用：前端 build 成静态文件、由后端 FastAPI 单进程托管。所以「重新构建」= 构建前端 + 重启后端。

## 构建步骤

1. **构建前端**（`frontend/` 目录）：
   - 如果 `node_modules` 目录不存在，先执行 `npm install`。
   - 执行 `npm run build`，产物在 `frontend/dist/`（后端会自动托管它）。

2. **重启后端**（让新代码和新前端生效）：
   - 本地开发：在 `backend/` 目录下重新启动
     `./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
     （Windows 用 `.venv\Scripts\python.exe`；Linux 用 `.venv/bin/python`）。
   - 如果当前已有后端进程在跑，先停掉旧的再启动新的（否则端口 8000 被占用）。
   - Linux 生产（systemd）：`sudo systemctl restart course-rag`。

3. **确认成功**：
   - 浏览器访问 `http://localhost:8000/api/health`，返回 `{"status":"ok",...}` 即后端正常。
   - 访问 `http://localhost:8000` 能打开页面、且能看到新改动，即前端构建成功。

## 注意事项

- **前后端改动要分别处理**：只改了前端就只 `npm run build` + 重启；只改了后端 `.py` 就只需重启后端（不用重新 build 前端）。
- **不要动 `backend/.env`**：里面是数据库连接和 LLM 密钥，构建/重启都不需要改它。
- **首次构建前端较慢**（要装依赖 + 打包），属正常现象，耐心等命令结束。
- **模型预热**：后端重启后会在后台加载 embedding 模型，日志出现 `warmup done` 之前第一次提问可能较慢，属正常。
- 如果用户要部署到 Linux 服务器，引导去看 `docs/deploy-linux.md`，本技能只负责本地构建/重启。
