# Linux 服务器部署指南（Ubuntu 22.04 / 无 Docker）

本文档给出一套可直接照抄的部署步骤：**systemd 守护后端 + Nginx 反向代理 + PostgreSQL**，与本地开发共用同一套代码（不引入 Docker）。

## 一、部署架构

```
浏览器 ──HTTPS/80──> Nginx ──proxy──> Uvicorn(127.0.0.1:8000)
                                        ├── PostgreSQL（业务库：用户/会话/消息/文档）
                                        ├── Chroma（本地持久化向量库）
                                        └── BGE 本地 embedding 模型
```

- Nginx 负责：静态资源（`frontend/dist`）、反向代理 `/api/*` 与 SSE 流式、TLS 终止。
- Uvicorn 由 systemd 守护，开机自启、崩溃自动拉起。
- 无 Redis：缓存/限流/预热均为进程内实现（单实例部署）。

## 二、系统依赖

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3-pip postgresql nginx nodejs npm
```

> 若系统默认 Python 不是 3.11，用 `python3.11 -m venv` 显式指定。

## 三、PostgreSQL 建库

```bash
sudo -u postgres psql <<'SQL'
CREATE USER rag WITH PASSWORD 'rag_password';
CREATE DATABASE rag_kb OWNER rag;
SQL
```

> 建议改一个强密码，并同步到 `.env` 的 `POSTGRES_*`。

## 四、部署后端

```bash
sudo mkdir -p /opt/course-rag && sudo chown $USER /opt/course-rag
# 把代码放到 /opt/course-rag（git clone / scp 上传均可），下面假设已在 /opt/course-rag

cd /opt/course-rag/backend
python3.11 -m venv .venv
source .venv/bin/activate

# 用清华镜像加速（国内服务器）
pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install -r requirements-rag.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 配置 .env（PostgreSQL 生产配置）
cp .env.example .env
# 编辑 .env：去掉 DATABASE_URL 的 SQLite 覆盖（或留空），
#   填 POSTGRES_USER/PASSWORD/HOST/DB，填 *_API_KEY，SECRET_KEY 改成随机串
```

`.env` 生产环境要点：

```ini
# 生产用 PostgreSQL（不要设置 sqlite 的 DATABASE_URL）
DATABASE_URL=
POSTGRES_HOST=localhost
POSTGRES_USER=rag
POSTGRES_PASSWORD=rag_password
POSTGRES_DB=rag_kb

SECRET_KEY=改成一段足够长的随机字符串
DEFAULT_LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxx
SERVE_FRONTEND=true
```

## 五、构建前端（后端单进程托管）

```bash
cd /opt/course-rag/frontend
npm install
npm run build          # 产物在 frontend/dist，后端会自动托管
```

> 服务器内存小、不想装 Node 时，也可在本地 build 后只把 `frontend/dist` 上传到服务器同路径。

## 六、systemd 服务

```bash
sudo tee /etc/systemd/system/course-rag.service >/dev/null <<'EOF'
[Unit]
Description=Course RAG Q&A System
After=network.target postgresql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/course-rag/backend
Environment=HF_ENDPOINT=https://hf-mirror.com
Environment=HF_HUB_ENDPOINT=https://hf-mirror.com
ExecStart=/opt/course-rag/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo chown -R www-data:www-data /opt/course-rag   # 确保有写权限（chroma_db / rag.db / uploads）
sudo systemctl daemon-reload
sudo systemctl enable --now course-rag
sudo systemctl status course-rag   # 看到 active (running) 即成功
```

> `HF_ENDPOINT` 指向 hf-mirror，国内服务器首次启动下载 embedding 模型更快。

## 七、Nginx 反向代理

```bash
sudo tee /etc/nginx/sites-available/course-rag >/dev/null <<'EOF'
server {
    listen 80;
    server_name your.domain.com;

    client_max_body_size 50m;   # 上传文档大小上限

    # 问答流式接口：必须关闭代理缓冲，否则 SSE 会卡住整段才返回
    location /api/chat {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/course-rag /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

> 上线 HTTPS：用 `certbot --nginx -d your.domain.com` 一键签发证书。

## 八、防火墙

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

后端 8000 端口只监听 127.0.0.1，不对外暴露，全部流量经 Nginx。

## 九、验证

```bash
curl http://127.0.0.1:8000/api/health          # {"status":"ok",...}
curl http://your.domain.com/api/health         # 经 Nginx 访问

# 日志观察（含请求耗时、检索延迟、缓存命中）
journalctl -u course-rag -f
```

## 十、日常运维

```bash
sudo systemctl restart course-rag    # 重启（改 .env 后必须重启）
sudo systemctl status course-rag
journalctl -u course-rag -n 100      # 最近 100 行日志

# 备份：PostgreSQL + Chroma + 上传文件
pg_dump -U rag rag_kb > backup.sql
tar czf chroma_uploads.tar.gz backend/chroma_db backend/uploads
```

## 常见问题

| 现象 | 处理 |
|---|---|
| 启动报 `ModuleNotFoundError` | 确认用 `source .venv/bin/activate` 后安装了两个 requirements |
| 首问很慢 | 正常（首次下载/加载 embedding），系统已在启动时后台预热，等日志出现 `warmup done` 再问 |
| 回答卡住不流式 | 检查 Nginx 是否配了 `proxy_buffering off` |
| 上传大文件 413 | 调大 `client_max_body_size` |
| 国内下载模型失败 | 确认 `.service` 里 `Environment=HF_ENDPOINT=https://hf-mirror.com` |
