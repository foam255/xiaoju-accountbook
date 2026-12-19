课程设计选题：题目三-个人记账本（收支管理 + 图表统计）

本项目采用前后端分离架构：Flask RESTful API + JWT + MySQL，Vue 3 + Vite + ECharts SPA。

## 运行
1. 在 `课设` 创建虚拟环境并安装 `pip install -r requirements.txt`。
2. 配置 `.env`（示例见 `.env.example`），执行 `python database/seed.py` 初始化演示库。
3. 启动后端：`python run.py`（5000 端口）。
4. 前端开发：`cd frontend && npm install && npm run dev`（5173，已配置 `/api` 代理）；或 `npm run build` 后直接访问后端托管的 SPA。
5. 测试：`pytest -q`。

演示账号：`demo / demo123456`。功能路径：登录→新增/删除账单→筛选→统计→预算管理→分类管理。空数据月份可在统计页选择很早的月份查看。

## 目录
`app/` 后端 API、`frontend/` Vue 工程、`database/` schema 与 seed、`tests/` 自动化测试、`docs/` 课程文档、`screenshots/` 截图。

