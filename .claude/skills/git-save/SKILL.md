---
name: git-save
description: 把「课程知识库问答系统」项目保存并上传到远程仓库（GitHub / Gitee）。当用户说"保存到 github""上传""备份""git save""提交代码""push"时使用。
---

# git-save —— 保存并上传到远程仓库

把当前项目提交并推送到远程仓库（GitHub，可选同步 Gitee）。操作要稳妥、有提示。

## 一、远程仓库约定

- `origin` = 主远程仓库（默认 GitHub）。
- 用户如果给了远程地址，就用那个地址；没给，先问清楚要推到哪、地址是什么。
- 本项目之前**尚未初始化 git**，第一次使用需先做「一次性准备」。

## 二、一次性准备（第一次跑时做，之后跳过）

1. 如果还不是 git 仓库（`git rev-parse --git-dir` 报错），先执行 `git init`。
2. 用 `git remote -v` 检查有没有 `origin`；没有就执行：
   `git remote add origin <用户给的仓库地址>`（例如 `git@github.com:xxx/course-rag.git`）。
3. 用 `git status` / `git ls-files` 确认这些文件**没有被 git 跟踪**（应在 `.gitignore` 里）：
   - `backend/.env`（含真实 API Key）
   - `backend/rag.db`、`backend/chroma_db/`、`backend/uploads/`
   - `backend/.venv/`、`frontend/node_modules/`、`frontend/dist/`
   - `.claude/settings.local.json`
   若哪个没在 `.gitignore` 里，先补上；若已被跟踪，执行 `git rm -r --cached <路径>`（只取消跟踪，本地保留）。
4. 确认提交拦截 hook 已启用：执行 `git config core.hooksPath .githooks`（这样 `git commit` 才会走 `.githooks/pre-commit`）。
5. 默认分支：GitHub 一般是 `main`；用 `git branch -M main` 设成 main（用户有别的偏好就听用户的）。

## 三、每次保存

1. `git add -A`（`.gitignore` 会自动排除 node_modules / dist / .venv / .env / rag.db / chroma_db / uploads / settings.local.json 等）。
2. 提交：
   `git commit -m "<提交说明>" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"`
   - 提交说明：用户给了就用用户的；没给就用默认 `更新课程知识库问答系统`。
3. 推送到 origin：`git push -u origin main`（分支名以实际为准）。
4. 如果用户还配了 Gitee 远程（`gitee`），再同步一份：`git push gitee main`。

## 四、遇到问题

- **`Permission denied (publickey)`**：SSH 没配上。让用户把 `~/.ssh/id_rsa.pub` 内容加到 GitHub「Settings → SSH keys」，再重试。
- **推送被拒（远端已有内容 / 历史不同）**：先 `git pull --rebase origin main`（历史完全无关时加 `--allow-unrelated-histories`），再推。
- **别把敏感文件传上去**：`.env`、密钥、`.claude/settings.local.json` 等不能提交。提交前用 `git status` 扫一眼有没有可疑文件。
- **`git commit` 被 pre-commit hook 拦下**（输出里有「提交被拦截 / 缺少通过标记 / 已过期」）：说明单元测试或质量检查没过、或代码又变动了。此时**不要 push**，告诉用户先调用 gitcommit-agent（说「提交」）重新检查。
- **第一次提交时 `git rev-parse HEAD` 报错**（还没有任何提交、没有 HEAD）：这是正常的，先做一次**不带拦截的初始提交**建立历史——`git commit --no-verify -m "初始化课程知识库问答系统"`，之后的提交再走拦截 hook。

## 五、完成后告诉用户（大白话）

- 提交了几个文件、提交说明是什么、推到哪个仓库、成功没有。
- 别堆 git 术语。
