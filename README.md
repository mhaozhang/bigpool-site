# bigpool-site

美股科技股与 AI 晚间简报合集 + 精选研报分析栏目（静态站，Enzonic Node.js 部署）。

- `index.html`：简报目录页（最新一期 + 按月目录 + 精选研报分析入口）
- `briefs/`：每期简报页
- `research/`：精选研报分析栏目
- `index.js`：零依赖静态文件服务器，监听 `0.0.0.0:$SERVER_PORT`（或 `$PORT`）
- `build_briefs.py`：把简报 Markdown 编成 HTML 并更新目录（本地运行，不参与部署）
<!-- redeploy trigger 2026-12-23 -->
