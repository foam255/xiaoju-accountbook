课程设计选题：题目三-个人记账本（收支管理 + 图表统计）

# 小橘记账本 · 课设项目（SK3017 Python Web 企业级项目开发）

本项目采用**前后端完全分离**架构：后端 Flask RESTful API + JWT + MySQL；前端 Vue 3 + Vite + vue-router + Axios + ECharts 5 单页应用（SPA）。支持多用户注册与数据隔离、收支分类与账单增删改查/筛选/分页、三张 ECharts 统计图联动、月度预算预警。

- 课程：Python Web 企业级项目开发（SK3017）　选题：路线 B 题目三
- 仓库状态：本地 Git 仓库已完成，**尚未推送**至 GitHub/Gitee（待用户补充远端链接）
- 配套文档：[`docs/课程设计报告.pdf`](docs/课程设计报告.pdf)（最终版，含真实截图与实测数据）、[`docs/课程设计报告.docx`](docs/课程设计报告.docx)、[`docs/设计文档.md`](docs/设计文档.md)、[`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md)、[`docs/DEBUG_LOG.md`](docs/DEBUG_LOG.md)、[`docs/AI协作记录.md`](docs/AI协作记录.md)

## 功能清单

| 类别 | 功能 |
| --- | --- |
| 基础必做 | 注册（自动生成 13 个默认分类）、登录、JWT 鉴权（24h）、退出；密码 scrypt 哈希存储 |
| 基础必做 | 账单新增、查看、编辑、删除；按月份/类型/分类筛选；每页 10 条分页；顶部收入/支出/结余汇总 |
| 基础必做 | 分类管理：8 个支出默认分类 + 5 个收入默认分类；可新增自定义分类、删除未被引用的自定义分类（默认分类不可删） |
| 基础必做 | 统计：支出/收入分类占比环图、近 6 个月收支对比柱图、每日趋势折线图；类型与分类筛选联动 |
| 加分扩展 | 月度预算保存、使用率、剩余额度与预警（`<80%` normal、`80%~<100%` warning、`≥100%` over、未设置/0 为 unset 不除零）、进度条 |
| 加分扩展 | 统计由服务端 SQL `SUM + GROUP BY` 完成，Python 仅补零；空月份空数据兜底；SPA 由 Flask 直接托管；26 个自动化测试；5 张真实浏览器截图；报告一键生成脚本 |

## 技术栈与环境要求

| 项 | 版本 / 要求 |
| --- | --- |
| 操作系统 | Windows 10/11（已在 Windows 11 验证） |
| Python | 3.13.2（项目使用 `课设/.venv` 虚拟环境） |
| 后端依赖 | 见 [`requirements.txt`](requirements.txt)：Flask 3.1.2、Flask-SQLAlchemy 3.1.1、SQLAlchemy 2.0.43、PyMySQL 1.1.1、cryptography 45.0.7、Flask-JWT-Extended 4.7.1、Flask-Cors 6.0.1、python-dotenv 1.1.1、pytest 8.4.2、requests 2.32.5、reportlab 4.4.3、python-docx 1.2.0、python-dateutil 2.9.0.post0（已与 `.venv` 实际版本逐项核对一致） |
| 数据库 | MySQL 8.0（实测 8.0.42），仅使用 `sk3017_ledger`（演示库）与 `sk3017_ledger_test`（验证测试库）；utf8mb4 |
| 前端依赖 | Node.js v26.12.1 / npm 11.20.0；Vue ^3.5.13、vue-router ^4.5.0、axios ^1.8.4、echarts ^5.6.0、Vite ^6.2.0、@vitejs/plugin-vue ^5.2.1（见 `frontend/package.json` 与 `package-lock.json`） |

## 目录结构

```text
课设/
├── app/                    # Flask 后端：__init__.py（工厂/静态托管/异常处理）、api.py、models.py、utils.py、extensions.py
├── database/               # schema.sql（纯 DDL，不含数据）、seed.py（重建表并写入演示数据）
├── frontend/               # Vue 3 工程
│   ├── src/api/http.js     # Axios 实例：注入 Bearer token，401 清 token 跳登录
│   ├── src/router/index.js # 8 条路由记录 + meta.auth 守卫
│   ├── src/views/          # Login / Register / Records / RecordForm / Stats / Budget / Categories（7 个页面）
│   ├── src/assets/main.css # 暖色扁平样式与响应式
│   ├── dist/               # npm run build 产物（本地保留用于 Flask 直接托管，被 .gitignore 忽略）
│   └── vite.config.js      # dev 端口 5173，/api 代理到 127.0.0.1:5000
├── tests/                  # conftest.py（每用例独立 SQLite 临时库）、test_api.py（26 用例）
├── screenshots/            # login.png、records.png、stats.png、budget.png、categories.png（真实 1440 宽）
├── docs/                   # 四份 Markdown、最终 PDF/DOCX、diagrams/（报告用架构图与 ER 图）
├── tools/                  # generate_report.py（报告图表、DOCX 与 PDF 生成脚本）、docx_pdf_reportlab.py（reportlab PDF 渲染器）
├── .env.example            # 配置模板（全占位符）
├── .gitignore              # 忽略 .env、.venv/、缓存、instance/、node_modules/、dist/、frontend/tmp/、pip-*/ 等
├── requirements.txt
├── run.py                  # 启动入口：python run.py（127.0.0.1:5000）
└── README.md
```

## 快速开始

> 本机 `课设/` 下已有可直接演示的 `.venv/`、`frontend/node_modules/`、`frontend/dist/`、`.env`（均被 `.gitignore` 忽略、不入库），因此在本机直接执行第 4 步启动即可。以下步骤用于全新环境。

```powershell
cd 课设
# 1) 创建虚拟环境并安装依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# 2) 配置环境变量：复制模板为 .env，再填写真实密钥与 MySQL 密码
Copy-Item .env.example .env
# 3) 初始化演示库：会 drop/create sk3017_ledger 的四张表并写入 demo 数据（仅影响演示库）
.\.venv\Scripts\python.exe database\seed.py
# 4) 启动后端：监听 http://127.0.0.1:5000，同时托管已构建的 SPA（frontend/dist）
.\.venv\Scripts\python.exe run.py
```

### `.env` 配置说明（`.env` 未入库；`.env.example` 只含占位符）

| 变量 | 示例/说明 |
| --- | --- |
| `FLASK_ENV` | `development` |
| `SECRET_KEY` | Flask 密钥，占位符 `change-me`，请替换为随机值 |
| `JWT_SECRET_KEY` | JWT 签名密钥，占位符 `change-me-jwt`，请替换为随机值；未设置时回退到 `SECRET_KEY` |
| `DATABASE_URL` | `mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/sk3017_ledger?charset=utf8mb4`，把 `YOUR_MYSQL_PASSWORD` 换成本机 MySQL root 密码 |
| `TEST_DATABASE_URL` | 形如 `mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/sk3017_ledger_test?charset=utf8mb4`；pytest 当前使用 SQLite 临时库，不读取此变量 |

如需仅建表不写演示数据，可在 MySQL 客户端直接执行 `database/schema.sql`（创建两库，只在 `sk3017_ledger` 建 4 张表，无演示用户；之后在登录页点“注册”）。

### 前端开发模式（可选）

```powershell
cd frontend
npm install
npm run dev        # http://localhost:5173，/api 代理到 http://127.0.0.1:5000
# 修改前端源码后重新构建，使 Flask 直接托管的 dist 更新（Windows 下把临时目录指向项目内，避免系统 TEMP 权限问题）
$env:TEMP = "$PWD\tmp"; $env:TMP = "$PWD\tmp"; npm run build
```

访问方式：生产/演示直接访问 `http://127.0.0.1:5000`（`/` 返回 `dist/index.html`，`/assets/*` 返回带正确 MIME 的 JS/CSS，`/stats`、`/records` 等前端路由回退 `index.html`）；开发模式访问 `http://localhost:5173`。前端改动后必须重新 `npm run build`，否则 5000 端口仍是旧构建。

## 演示账号与功能演示路径

- 演示账号：**`demo / demo123456`**（`seed.py` 生成；登录页默认已预填；密码在库中为 scrypt 哈希）。也可在登录页点“注册”创建新用户（自动获得 13 个默认分类，无账单与预算）。
- 演示路径（已在 Edge 无头浏览器真实走通并截图）：
  1. 打开 `http://127.0.0.1:5000` → 跳转 `/login`（自动重定向）→ 点“登录”进入账单明细 `/records`（演示库全量 72 条、8 页，顶部汇总：收入 8238.75 / 支出 5833.97 / 结余 2404.78）。
  2. 在账单页按月份（如 2026-12）、类型、分类筛选；点“新增记账”填写类型/分类/金额/日期/备注保存；点“编辑”修改；“删除”有确认框。
  3. 顶部导航“统计” `/stats`：默认当前月 2026-12，汇总卡片 收入 1530.60 / 支出 870.05 / 结余 660.55 / 预算 warning 84% 与进度条；三张图依次为“支出分类占比”环图（其他 264.07、学习 261.50、居住 159.03、娱乐 95.34、医疗 90.11，合计 870.05）、“近6个月收支对比”柱图（2026-07～2026-12）、“支出每日趋势”折线图（31 天）。切换类型为“收入”查看收入分类环图与每日入账趋势；选择分类（如“学习”）三图联动；选择空月份（如 2000-01）查看空数据兜底（饼图占位“当月暂无数据”、柱图全 0、折线全 0）。
  4. “预算” `/budget`：默认 2026-12 预算 1035.77、当月支出 870.05、使用率 84%、状态 warning、剩余 165.72；修改金额并“保存预算”，或把金额改为 0 保存可清除当月预算（unset）。
  5. “分类” `/categories`：左侧 8 个支出默认分类、右侧 5 个收入默认分类，均有“默认”徽标；可新增自定义分类，删除仅对自定义且未被账单引用的分类可用（默认分类无删除按钮，后端同样拦截）。

## 自动化测试与真实核对

```powershell
cd 课设
.\.venv\Scripts\python.exe -m pytest -q
# 实测结果：26 passed, 409 warnings in 6.89s（收尾首次 6.31s；警告为 SQLAlchemy Query.get 旧 API 与 Python 3.12+ SQLite 日期适配器弃用提示，不影响通过）
```

测试使用 Flask `test_client`，每个用例在 `tmp_path` 新建 SQLite 临时库（`TESTING=True`、`JWT_SECRET_KEY='test'`），覆盖健康检查、注册/登录/重复注册/非法注册、未登录 401、13 个默认分类、分类新增/重复/默认删除拦截、账单新增/非法金额/非法日期/类型不匹配/列表/不存在 404/更新删除/筛选（含非法 page）、统计默认（6 月 31 天）/收入视图/非法月份/空月份、预算查询/设置/清零/非法参数、`/api/auth/me`。MySQL 方言查询（`DATE_FORMAT`、`DAY`）、统计分类联动与预算阈值由真实 HTTP 冒烟与截图验收覆盖。

**收尾实测 HTTP 摘要**（演示库 `sk3017_ledger`，临时端口 5056，测完已停止）：

| 检查项 | 实测结果 |
| --- | --- |
| `GET /api/health` | 200 `{"code":0,"data":{"status":"ok"},"msg":"ok"}` |
| 未登录 `GET /api/stats` | 401 `application/json`，`{"code":401,"msg":"未登录或缺少令牌","data":null}` |
| `POST /api/auth/login` demo/demo123456 | 200，JWT 三段式（HS256）、长度 325；错密码 401；`/api/auth/me` 返回 `{id:1,username:"demo"}` |
| `GET /api/records`（无筛选） | 200，`items=10`，`per_page=10`，`total=72`，`pages=8`；汇总 income=8238.75、expense=5833.97、balance=2404.78 |
| `GET /api/records?month=2026-12&type=expense` | 200，`total=9`；`summary`（按月不按类型）= income 1530.60 / expense 870.05 / balance 660.55 |
| `GET /api/stats?month=2026-12` | 200；income 1530.60 / expense 870.05 / balance 660.55 / budget 1035.77 / usage 84.0 / status warning / remaining 165.72；pie 5 项合计 870.05 = expense；bar.months=6（2026-07…2026-12）；line.days=31，折线合计 870.05 |
| `GET /api/stats?month=2026-12&type=income` | 200；focus_type=income；饼图 奖学金 579.67 + 生活费 482.90 + 理财 468.03 = 1530.60 = summary.income；visible_types=["income"] |
| `GET /api/stats?month=2026-12&type=expense&category_id=3`（学习） | 200；饼图仅“学习 261.50”，折线合计 261.50，柱图支出 `96.9, 324.06, 71.85, 0, 294.12, 261.5` |
| 空月份 `GET /api/stats?month=2000-01` | 200；pie.items=[]；柱图 6 个月全 0；line.days=31 全 0；status=unset、usage=0.0、expense=0.0 |
| `GET /api/budget?month=2026-12` | 200；amount 1035.77、expense 870.05、usage 84.0、status warning、remaining 165.72；6 个月状态：07 60% normal、08 68% normal、09 76% normal、10 84% warning、11 105% over（-51.61）、12 84% warning |
| `GET /`、`GET /stats` | 均 200 `text/html; charset=utf-8`，`/stats` 内容与 `index.html` 一致（SPA 回退） |
| `GET /assets/index-BYoq2sib.js`、`index-LZ_notmj.css` | 200 `application/javascript; charset=utf-8`（1,216,398 字节）、200 `text/css; charset=utf-8`（1,950 字节） |
| `GET /assets/nope.js`、`GET /api/nope`、`POST /api/health` | 404 JSON、404 JSON、405 JSON（均为统一 `{code,msg,data}` 结构） |

**统计口径速记**：`type=income` 时饼图/折线聚焦收入，`all` 或 `expense` 时聚焦支出；柱图 `all` 显示收入+支出两条、单类型只显示所选；分类条件同时作用于三条 SQL。月度汇总用 `COALESCE(SUM(CASE WHEN ...))` 一条 SQL；饼图 `SUM + GROUP BY` 分类；柱图按 `DATE_FORMAT(txn_date,'%Y-%m')`（别名 `ym_label`，避免 MySQL 保留字 `year_month`）与 `type` 分组，Python 对近 6 月缺失组合补 0；折线按 `DAY(txn_date)` 分组，Python 按当月实际天数逐日补 0。预算 `budget_info`：`<80` normal、`>=80 且 <100` warning、`>=100` over，预算缺失或 `<=0` 为 unset（usage 0，不除零），剩余 = 预算 − 支出。

## API 清单（前缀 `/api`）

统一响应：成功 `{code:0,msg:"ok",data:...}`；失败 `{code:<HTTP状态码>,msg:"...",data:null}`。除 health、register、login 外均需请求头 `Authorization: Bearer <token>`。

| 方法 | 路径 | 登录 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/health` | 否 | 健康检查，返回 `{status:"ok"}` |
| POST | `/api/auth/register` | 否 | JSON `username`、`password`、`confirm_password`；用户名非空≤80、密码≥6 且两次一致；重名 409；成功 201 `{id,username}` 并写入 13 个默认分类 |
| POST | `/api/auth/login` | 否 | JSON `username`、`password`；成功 200 `{access_token,user:{id,username}}`；失败 401 |
| GET | `/api/auth/me` | 是 | 当前用户 `{id,username}` |
| POST | `/api/auth/logout` | 是 | 返回 `{logged_out:true}`（JWT 无状态，不吊销令牌，前端清 token） |
| GET | `/api/categories?type=all\|income\|expense` | 是 | 当前用户分类列表 `[{id,name,type,is_default}]`；非法 type 400 |
| POST | `/api/categories` | 是 | JSON `name`、`type`；成功 201；重名 409；不合法 400 |
| DELETE | `/api/categories/<cid>` | 是 | 仅可删本人非默认且未被账单引用的分类；不存在/非本人 404、默认 400、有引用 409 |
| GET | `/api/records?month=&type=&category_id=&page=` | 是 | 账单分页（每页 10，按日期与 id 倒序）+ 汇总；month/type/category_id 非法 400；`page` 非法按 1，超过末页返回空 `items` |
| POST | `/api/records` | 是 | JSON `type`、`category_id`、`amount`、`txn_date`、`note`；金额非负≤99,999,999.99 且最多两位小数，日期须真实存在，分类须属于本人且类型匹配；成功 201 |
| GET | `/api/records/<rid>` | 是 | 本人账单详情；不存在/非本人 404 |
| PUT | `/api/records/<rid>` | 是 | 与新增相同的完整 JSON，整体更新；校验同新增；失败 400/404 |
| DELETE | `/api/records/<rid>` | 是 | 删除本人账单，返回 `{deleted:true}`；失败 404 |
| GET | `/api/stats?month=&type=&category_id=` | 是 | 统计对象：`month`、`focus_type`、`summary`、`pie:{type,items}`、`bar:{months[6],income[6],expense[6],visible_types}`、`line:{type,days,values}`；`month` 默认当月；非法参数 400 |
| GET | `/api/budget?month=` | 是 | 预算与当月支出、使用率、状态、剩余；未设置返回 `amount:null,status:"unset",usage:0.0`；非法月份 400 |
| POST / PUT | `/api/budget` | 是 | JSON `month`（可省略，或查询参数）、`amount`（0～99,999,999.99，最多两位小数）；`amount=0` 删除当月预算；存在则更新否则新增；成功 200 返回状态对象；非法 400 |

更完整的请求/响应字段、校验规则、SQL 与算法见 [`docs/设计文档.md`](docs/设计文档.md)。

## 截图说明（真实浏览器生成，1440px 宽）

| 截图 | 尺寸 / 大小 | 内容与检查结论 |
| --- | --- | --- |
| [`screenshots/login.png`](screenshots/login.png) | 1440×1000 / 17,296 B | 米白背景居中登录卡片，标题“小橘记账本”，用户名 demo、密码圆点已预填，提示“演示账号 demo / demo123456”，含注册链接；中文显示正常 |
| [`screenshots/records.png`](screenshots/records.png) | 1440×1231 / 70,184 B | 账单明细：收入 8238.75 / 支出 5833.97 / 结余 2404.78 汇总卡片，月份/类型/分类筛选，10 行账单（首行 2026-12-26 支出 其他 23.58），编辑/删除按钮，分页“第 1 / 8 页（共 72 条）”；布局对齐正常（“新增记账”链接为橙色带下划线文字样式，功能正常，属观感小瑕疵） |
| [`screenshots/stats.png`](screenshots/stats.png) | 1440×1131 / 58,233 B | **真实渲染的三张 ECharts 图与预算预警**：顶部汇总收入 1530.60 / 支出 870.05 / 结余 660.55 / 预算 warning 84%，橙色进度条约 84% 并标“预算预警”；支出分类占比环图（其他、学习、居住、娱乐、医疗五色扇区与标签）；近6个月收支对比柱图（2026-07…2026-12 蓝/绿双系列）；支出每日趋势折线面积图（01…31 日，峰值约 160）；非白屏、非占位 |
| [`screenshots/budget.png`](screenshots/budget.png) | 1440×1000 / 22,093 B | 预算管理：月份 2026年12月、预算金额 1035.77、保存按钮；当月支出 870.05 元、预算使用率 84%、状态 warning、进度条 84%；中文与布局正常 |
| [`screenshots/categories.png`](screenshots/categories.png) | 1440×1000 / 35,413 B | 分类管理：名称输入、类型下拉、新增分类按钮；左“支出分类”8 项（餐饮、交通、学习、娱乐、购物、居住、医疗、其他，均带“默认”徽标），右“收入分类”5 项（生活费、奖学金、兼职、理财、其他）；布局正常 |

截图由本机 Edge 无头浏览器以 `1440×1000` 视口、登录演示账号后访问真实 Flask 托管页面生成；`stats.png` 等为整页截图（`fullPage`），因此高度大于 1000。收尾阶段已用图像查看工具逐张人工查看确认。

## 文档与报告

| 文档 | 内容 |
| --- | --- |
| [`docs/设计文档.md`](docs/设计文档.md) | 项目概述、技术栈、架构图与模块职责、目录结构、ER 关系与四表字段/约束/索引、JWT 认证与权限隔离、REST API 清单、统计口径与三图 SQL、预算预警算法、校验/异常/安全、运行与测试、已知限制 |
| [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md) | M0～M5 里程碑总览（2026-12-26 全部达成 ✅）、按里程碑的今日进展/遇到问题/产出/里程碑、真实需求变更记录、最终实测数据 |
| [`docs/DEBUG_LOG.md`](docs/DEBUG_LOG.md) | BUG-001～BUG-009 真实现象/根因/解决/预防与分类复盘小结 |
| [`docs/AI协作记录.md`](docs/AI协作记录.md) | 7 条真实关键协作，每条含意图/提示词/AI回复摘要/我的修改或采纳，以及协作总览表与经验小结 |
| [`docs/课程设计报告.pdf`](docs/课程设计报告.pdf) / [`.docx`](docs/课程设计报告.docx) | 最终版课程设计报告：封面（姓名/学号/教学班/递交日期“待填写”）、选题、功能清单、架构与数据库设计（架构图/ER 图）、核心实现与关键代码、嵌入真实截图、实测结果与测试、问题与解决、总结与不足、AI 协作说明、仓库链接待填写；重新生成方式见下 |

报告由 [`tools/generate_report.py`](tools/generate_report.py) 生成：脚本用 Pillow 绘制 `docs/diagrams/architecture.png` 与 `docs/diagrams/er.png`，用 python-docx 输出 `docs/课程设计报告.docx`，再由 [`tools/docx_pdf_reportlab.py`](tools/docx_pdf_reportlab.py) 用 reportlab 按 DOCX 排版直接渲染同名 PDF（微软雅黑 / Consolas 子集嵌入，中文可复制可检索，不依赖 Microsoft Word）。重新生成（需 python-docx、Pillow、reportlab）：

```powershell
.\.venv\Scripts\python.exe tools\generate_report.py --no-pdf     # 仅生成图表与 DOCX
.\.venv\Scripts\python.exe tools\generate_report.py              # 生成 DOCX 并用 reportlab 渲染 PDF（默认，18 页）
.\.venv\Scripts\python.exe tools\generate_report.py --word-pdf   # 可选：改用本机 Word COM 导出 PDF
```

## 已知事项与待完成项

1. **远端仓库待推送**：当前仅本地 Git 仓库，未配置远端；报告/README 中远端链接位置待用户推送至 GitHub/Gitee 后补充，本仓库不包含任何 token 或远端凭据。
2. **报告个人信息待填写**：封面“学生姓名 / 学号 / 教学班 / 递交日期”按要求写为“待填写”，由用户本人补填后提交。
3. **本地运行文件不入库**：`.env`（含本机密钥与 MySQL 密码）、`.venv/`、`frontend/node_modules/`、`frontend/dist/`、`.pytest_cache/`、`instance/`、`frontend/tmp/` 等均被 `.gitignore` 忽略，Git 未跟踪；其中 `.venv`、`node_modules`、`dist` 与 `.env` 本地保留用于直接演示。
4. **演示数据**：`seed.py` 使用 `random.seed(3017)` 且以运行当天日期为基准生成近 6 个月数据，换一天重建日期窗口会变化，但测试与文档中的数值对应 2026-12-26 生成的演示库。演示数据仅供展示，不代表真实用户账目。
5. **已知小瑕疵（不影响功能与验收）**：预算状态枚举在界面原样显示为英文 `normal/warning/over/unset`；统计页分类下拉未随类型过滤（选收入分类时需把类型切到“收入”，否则默认聚焦支出会得到空图）；登录页“注册”为浏览器默认蓝色链接；`/records` 的“新增记账”呈橙色下划线文字链接样式；无当前导航高亮与独立 404 页面；`page` 超过末页返回空列表；`Category.query.get` 产生 SQLAlchemy 弃用警告；`requests` 列入依赖但当前未使用。
6. **测试范围**：pytest 26 用例基于 SQLite 临时库；真实 MySQL 8.0.42 的统计 SQL、分类筛选、预算状态由收尾 HTTP 冒烟与真实截图验证，未纳入自动化集成测试。本机已存在演示库时可直接 `run.py` 演示，无需重跑 `seed.py`。
