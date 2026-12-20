课程设计选题：题目三-个人记账本（收支管理 + 图表统计）

# 小橘记账本 · 个人记账本（收支管理 + 图表统计）

> SK3017《Python Web企业级项目开发》课程设计 · 路线 B · 题目三

**小橘记账本**是一款面向个人用户的收支记账 Web 应用：用一笔笔账单记录日常开销与收入，用直观的图表看懂钱花在了哪里，再用月度预算提醒自己别超支。项目采用 **Vue 3 单页应用 + Flask REST API + MySQL** 的完全前后端分离架构，覆盖注册登录、分类管理、账单增删改查、组合筛选与分页、CSV 导出、统计图表和预算预警的完整闭环。

- 仓库地址：[https://github.com/foam255/xiaoju-account-book](https://github.com/foam255/xiaoju-account-book)
- 开源协议：[MIT](LICENSE)
- 界面风格：暖橙 / 米色扁平卡片风格（米白底 `#fff8f0`、白卡片、细橙边 `#ffd4ad`、橙色主按钮 `#ff8c42`、青绿链接与徽标 `#00897b`）

## 目录

- [功能特性](#功能特性)
- [界面预览](#界面预览)
- [技术架构](#技术架构)
- [项目目录](#项目目录)
- [快速开始](#快速开始)
- [演示数据与统计口径](#演示数据与统计口径)
- [API 一览](#api-一览)
- [运行测试](#运行测试)
- [课程文档](#课程文档)
- [工具脚本](#工具脚本)
- [已知限制与后续扩展](#已知限制与后续扩展)
- [开源协议与致谢](#开源协议与致谢)

## 功能特性

| 模块 | 已实现功能 |
| --- | --- |
| 架构 | 前后端完全分离：Vue 3 SPA 通过 Axios 调用 `/api`，Flask 提供 REST API 与 JWT 鉴权；开发模式由 Vite 代理 `/api`，单服务模式由 Flask 直接托管构建产物 `frontend/dist`。 |
| 注册与登录 | 用户名 + 密码注册（用户名非空且不超过 80 字符、密码至少 6 位并二次确认、重名返回 409），注册成功自动生成 15 个默认分类；登录签发有效期 24 小时的 JWT；密码使用 Werkzeug 加盐哈希（scrypt）存储，不保存明文。 |
| 退出与登录态 | 退出时调用 `POST /api/auth/logout`，清理 `localStorage` / `sessionStorage` 中的认证键与浏览器可读 Cookie 并回到登录页；任意接口返回 401 时同样清理并跳转；路由守卫 + `pageshow` 校验兜底，退出后按浏览器返回键不会恢复受保护页面。 |
| 导航布局 | 登录后所有页面共用固定分格顶栏：品牌 + `账单 / 统计 / 预算 / 分类` 四个独立标签（当前页高亮）+ 当前用户名 + 退出按钮；≤700px 时导航换行等分。 |
| 分类管理 | 默认 8 个支出分类 + 7 个收入分类；支持新增自定义分类（同用户同类型重名拦截）；仅未被账单引用的自定义分类可删除，默认分类前后端均禁止删除。 |
| 账单管理 | 新增、查看、编辑、删除；按月份 / 类型 / 分类组合筛选，每页 10 条分页；顶部收入、支出、结余与当月预算状态汇总卡；删除前二次确认。 |
| 输入校验 | 日期必须为真实存在的日期（如 2 月 30 日被拒绝）；金额非负、最多两位小数、上限 99,999,999.99；分类必须属于当前用户且与收支类型匹配；备注不超过 255 字符。金额输入框聚焦时按 `↑` / `↓` 在个位加减 1 元并保持两位小数（如 `23.58` → `24.58` / `22.58`，空值按 `↑` 得 `1.00`、按 `↓` 得 `0.00`）。 |
| 统计图表 | 统计页支持 `全部 / 支出 / 收入` 口径切换，切换即重新请求并刷新三张 ECharts 图，不整页刷新：① 当月支出或收入分类占比环图；② 以所选月为终点的近 6 个月收支并列柱状图；③ 当月每日趋势折线图。月份、类型、分类筛选联动，分类下拉随口径过滤；空月份有占位与补零兜底；聚合在服务端由 SQL `SUM + GROUP BY` 完成。 |
| 预算管理 | 按月设置 / 修改预算，输入 0 保存即清除当月预算；展示当月支出、预算金额、使用率、剩余（或超出）金额、进度条与中文状态：`正常`（低于 80%）、`预算预警`（≥80% 且 <100%）、`已超预算`（≥100%）、`未设置预算`；未设置时使用率为 0，不做除零。 |
| CSV 导出 | 账单页按当前筛选条件（月份 / 类型 / 分类）导出当前用户的全部匹配账单，不受分页限制；UTF-8 BOM 让 Excel 直接打开不乱码；表头 `日期,类型,分类,金额,备注`，金额固定两位小数，备注做公式注入防护；文件名 `ledger_<月份或all>_<YYYYMMDD>.csv`。 |
| 响应式 | 媒体查询适配窄屏（≤700px）：统计图折叠为单列、汇总卡两列、分类管理单列、导航换行；390px 宽度下五个主要页面实测无横向溢出。 |
| 工程质量 | 36 项 pytest 自动化测试；8 张真实浏览器截图；设计文档、开发日志、调试日志、AI 协作记录与课程设计报告（PDF / DOCX）齐备；报告生成与截图脚本可复用。 |

## 界面预览

> 以下均为真实浏览器访问本项目的实际界面（视口宽 1440px；演示数据在 2026-12-26 生成）。登录页与注册页不显示、不预填任何演示账号信息。

| 登录页 | 注册页 |
| :---: | :---: |
| ![登录页](screenshots/login.png) | ![注册页](screenshots/register.png) |
| 账单明细：组合筛选、分页、新增 / 编辑 / 删除与导出 CSV | 统计图表（`全部` 口径，三图聚焦支出） |
| ![账单明细](screenshots/records.png) | ![统计图表](screenshots/stats.png) |
| 统计图表（`收入` 口径：收入分类占比、收入柱图与收入每日趋势） | 预算管理（当前月，状态“正常”） |
| ![统计图表-收入视图](screenshots/stats_income.png) | ![预算管理](screenshots/budget.png) |
| 预算预警示例（上月，使用率约 86%） | 分类管理（8 个支出 + 7 个收入默认分类） |
| ![预算预警示例](screenshots/budget_warning.png) | ![分类管理](screenshots/categories.png) |

## 技术架构

```mermaid
flowchart LR
    subgraph Client["浏览器"]
        UI["Vue 3 SPA<br/>Vue Router · ECharts 5"]
        AX["Axios 实例<br/>/api · Bearer Token"]
        UI --> AX
    end

    subgraph Server["Flask 后端（app/）"]
        API["REST API 蓝图<br/>JWT 鉴权 · 参数校验"]
        SVC["业务逻辑<br/>SQLAlchemy ORM · SUM + GROUP BY"]
        STATIC["静态托管<br/>frontend/dist（单服务模式）"]
        API --> SVC
    end

    AX -->|"HTTP JSON / CSV"| API
    SVC -->|"PyMySQL"| DB[("MySQL 8<br/>users · categories<br/>transactions · budgets")]
    STATIC -.-> UI
```

请求链路：浏览器中的 Vue 3 SPA → Axios（`/api`，自动携带 `Authorization: Bearer <token>`）→ Vite 开发代理（开发模式）或 Flask 同源（单服务模式）→ Flask REST API（JWT 鉴权、参数校验）→ 业务逻辑 / SQLAlchemy → MySQL 8。收入、支出、分类占比、月度对比与每日趋势均由数据库通过 `SUM + GROUP BY` 聚合，Python 只做缺失月份 / 日期的补零，前端用 ECharts 5 渲染三张图表。

### 技术栈

| 层次 | 技术 | 版本 / 说明 |
| --- | --- | --- |
| 后端语言 | Python | ≥ 3.10；开发与实测 3.13.2 |
| Web 框架 | Flask | 3.1.2 |
| ORM | Flask-SQLAlchemy / SQLAlchemy | 3.1.1 / 2.0.43 |
| 数据库驱动 | PyMySQL / cryptography | 1.1.1 / 45.0.7 |
| 认证与跨域 | Flask-JWT-Extended / Flask-Cors | 4.7.1 / 6.0.1 |
| 配置与工具 | python-dotenv / python-dateutil | 1.1.1 / 2.9.0.post0（后者用于演示数据的月份推算） |
| 前端框架 | Vue 3 / Vue Router | ^3.5.13 / ^4.5.0 |
| HTTP 与图表 | Axios / ECharts | ^1.8.4 / ^5.6.0 |
| 构建工具 | Vite / @vitejs/plugin-vue | ^6.2.0 / ^5.2.1；开发环境 Node.js v26.12.1、npm 11.20.0（要求 Node.js 18+） |
| 数据库 | MySQL | 8.x（实测 8.0.42），字符集 utf8mb4 |
| 测试 | pytest / requests | 8.4.2 / 2.32.5（requests 仅用于辅助 HTTP 核对脚本，应用运行时不使用） |
| 文档工具 | python-docx / reportlab / Pillow | 1.2.0 / 4.4.3 / 13.0.0（报告生成与图表绘制脚本使用，应用运行时不依赖） |

版本以 [`requirements.txt`](requirements.txt) 与 [`frontend/package.json`](frontend/package.json) 为准。

## 项目目录

```text
xiaoju-account-book/            # 本机目录名：课设/
├── app/                        # Flask 后端
│   ├── __init__.py             # 应用工厂：配置、CORS、JWT 错误处理、frontend/dist 托管与 SPA 回退
│   ├── api.py                  # REST API 蓝图：认证、分类、账单、CSV 导出、统计、预算
│   ├── models.py               # User / Category / Transaction / Budget 四个 ORM 模型
│   ├── utils.py                # 默认分类、金额 / 月份 / 日期校验、近 6 月、预算状态算法
│   └── extensions.py           # SQLAlchemy 实例
├── database/
│   ├── schema.sql              # 纯 DDL：建库与四张表（不含演示数据）
│   └── seed.py                 # 重建四张表并写入 demo 演示数据（随机种子 3017）
├── frontend/                   # Vue 3 + Vite 前端工程
│   ├── src/
│   │   ├── api/http.js         # Axios 实例：/api、注入 Bearer Token、401 清理跳转、Blob 错误解析
│   │   ├── assets/main.css     # 暖橙 / 米色扁平风格与响应式样式
│   │   ├── layouts/AppLayout.vue   # 固定分格导航 + 用户名 / 退出
│   │   ├── router/index.js     # 路由与登录守卫、bfcache pageshow 校验
│   │   ├── stores/auth.js      # token / user 读写，退出时清理认证存储与 Cookie
│   │   ├── utils/              # amount.js（金额 ↑↓ 步进）、budget.js（预算状态中文化）
│   │   ├── views/              # Login / Register / Records / RecordForm / Stats / Budget / Categories 七个页面
│   │   └── App.vue、main.js    # 根组件与入口
│   ├── index.html
│   ├── package.json / package-lock.json
│   └── vite.config.js          # 端口 5173，/api 代理到 http://127.0.0.1:5000
├── tests/
│   ├── conftest.py             # 每个用例独立的 SQLite 临时库与 auth fixture
│   └── test_api.py             # 36 项 API 自动化测试
├── docs/                       # 课程文档与报告
│   ├── 设计文档.md
│   ├── DEVELOPMENT_LOG.md
│   ├── DEBUG_LOG.md
│   ├── AI协作记录.md
│   ├── 课程设计报告.pdf、课程设计报告.docx
│   └── diagrams/               # architecture.png、er.png（报告用图）
├── screenshots/                # 8 张真实浏览器截图（1440px 宽）
├── tools/
│   ├── generate_report.py      # 生成架构图 / ER 图、DOCX 与 PDF 报告
│   ├── docx_pdf_reportlab.py   # 用 reportlab 将报告 DOCX 渲染为 PDF
│   └── capture_screenshots.mjs # Edge / Chrome 无头 + CDP 截图与界面断言
├── .env.example                # 环境变量模板（仅占位符）
├── .gitignore                  # 忽略 .env、.venv/、node_modules/、dist/ 等本地文件
├── LICENSE                     # MIT
├── requirements.txt            # 后端、测试与文档工具依赖
├── run.py                      # 启动入口：python run.py（127.0.0.1:5000，debug=True）
└── README.md
```

> `.env`、`.venv/`、`frontend/node_modules/`、`frontend/dist/`、`__pycache__/`、`.pytest_cache/`、`instance/`、`tmp/` 等本地运行文件均被 [`.gitignore`](.gitignore) 忽略，不进入版本库。

## 快速开始

### 环境要求

| 依赖 | 要求 | 开发 / 实测版本 |
| --- | --- | --- |
| Python | ≥ 3.10 | 3.13.2 |
| Node.js / npm | Node.js 18+ | Node.js v26.12.1 / npm 11.20.0 |
| MySQL | 8.x，服务已启动，账号具备建库建表权限 | 8.0.42 |

以下命令均在项目根目录执行（本机为 `课设/`，即仓库根目录）；PowerShell 示例适用于 Windows 10/11。

### 1. 克隆仓库

```powershell
git clone https://github.com/foam255/xiaoju-account-book.git
cd xiaoju-account-book
```

### 2. 创建虚拟环境并安装后端依赖

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> 如果 PowerShell 提示禁止运行脚本，可以不激活虚拟环境，后续直接使用 `.\.venv\Scripts\python.exe` 运行命令；macOS / Linux 请使用 `python3 -m venv .venv` 与 `source .venv/bin/activate`。

### 3. 配置 `.env`

```powershell
Copy-Item .env.example .env
```

然后按 [`.env.example`](.env.example) 中的变量名填写本机配置：

| 变量 | 说明 |
| --- | --- |
| `FLASK_ENV` | 运行环境标识，模板值为 `development`。 |
| `SECRET_KEY` | Flask 密钥；把模板中的 `change-me` 换成自己的随机字符串。 |
| `JWT_SECRET_KEY` | JWT 签名密钥；把 `change-me-jwt` 换成自己的随机字符串；未设置时回退使用 `SECRET_KEY`。 |
| `DATABASE_URL` | MySQL 连接串，模板为 `mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/sk3017_ledger?charset=utf8mb4`；把 `YOUR_MYSQL_PASSWORD` 换成你本机的 MySQL 密码（如含 `@`、`:` 等特殊字符需 URL 编码），用户名、地址与库名按本机情况调整。 |
| `TEST_DATABASE_URL` | 预留的测试库连接串（模板指向 `sk3017_ledger_test`）；当前 pytest 使用独立的 SQLite 临时库，不读取此变量。 |

`.env` 已被 [`.gitignore`](.gitignore) 忽略，不会进入版本库；仓库中只有占位符模板 [`.env.example`](.env.example)，请勿提交真实密码或密钥。

### 4. 初始化数据库与演示数据

[`database/seed.py`](database/seed.py) 会连接 `DATABASE_URL` 指向的 MySQL 库，**删除并重建四张表**后写入演示数据。因此请先确保目标数据库已经存在（脚本本身不执行 `CREATE DATABASE`），并确认该库中没有需要保留的数据。

```powershell
# 4.1 创建演示库（只需执行一次；已存在可跳过）
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS sk3017_ledger CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 4.2 重建四张表并写入演示数据（可重复执行，每次都会清空这四张表后重灌）
.\.venv\Scripts\python.exe database\seed.py
```

> 4.1 需要本机已安装 MySQL 命令行客户端并加入 `PATH`，用户名 / 密码按本机情况调整；也可以使用 Navicat、MySQL Workbench 等客户端执行同样的建库语句。运行成功后终端会输出 `seeded demo data`、`users=1 categories=15 transactions=72 budgets=6` 以及各月预算使用率。

**可选：只建表、不写演示数据。** 在 MySQL 客户端中执行 [`database/schema.sql`](database/schema.sql)（例如登录 MySQL 后执行 `SOURCE database/schema.sql;`）：它会创建 `sk3017_ledger` 与 `sk3017_ledger_test` 两个库，并只在 `sk3017_ledger` 中建好四张表，不包含演示用户与数据；随后可在登录页点击“注册”创建新账号使用。

### 5. 启动项目（二选一）

#### 方式 A：开发模式（前后端分别启动，适合修改代码）

终端 1 —— 启动后端：

```powershell
.\.venv\Scripts\python.exe run.py
```

后端监听 `http://127.0.0.1:5000`（[`run.py`](run.py) 中为 `debug=True, port=5000`）。

终端 2 —— 启动前端：

```powershell
cd frontend
npm install
npm run dev
```

浏览器打开 `http://127.0.0.1:5173`。Vite 已在 [`frontend/vite.config.js`](frontend/vite.config.js) 中把 `/api` 代理到 `http://127.0.0.1:5000`，前端改动的热更新在 5173 端口生效。

#### 方式 B：单服务模式（Flask 托管构建产物，适合演示与验收）

```powershell
cd frontend
npm install
npm run build
cd ..
.\.venv\Scripts\python.exe run.py
```

浏览器打开 `http://127.0.0.1:5000`。Flask 会直接托管 `frontend/dist/index.html` 与 `/assets/*`，并对 `/records`、`/stats` 等前端路由回退到 `index.html`。`frontend/dist/` 已被 `.gitignore` 忽略、不入库，克隆后必须先自行构建；修改前端源码后也要重新执行 `npm run build`，5000 端口才会提供最新页面。若尚未构建 `frontend/dist`，访问 5000 端口只会看到后端返回的启动提示，此时请使用方式 A 或先完成构建。

> 说明：`run.py` 固定以 `debug=True`、端口 `5000` 启动，不读取 `PORT` 环境变量；如需更换端口请直接修改 [`run.py`](run.py)。

### 6. 演示账号

| 项目 | 内容 |
| --- | --- |
| 用户名 | `demo` |
| 密码 | `demo123456` |
| 来源 | `database/seed.py` 创建（密码在库中为加盐哈希） |
| 初始数据 | 15 个默认分类、近 6 个自然月共 72 笔账单、6 条月度预算 |

> 登录页不显示、不预填演示账号，README 仅用于本地运行与课程验收时手动登录。也可以点击“注册”创建自己的账号：新用户会自动获得 15 个默认分类，没有账单与预算。

### 7. 演示路径

1. **登录**：打开页面自动进入 `/login`，输入 `demo / demo123456` 登录后进入“账单明细”。
2. **账单明细 `/records`**：默认每页 10 条分页；按月份、类型、分类组合筛选（切换类型时，不匹配的已选分类会自动清空）。点击“＋ 新增记账”填写类型、分类、金额、日期、备注并保存（金额框聚焦后按 `↑` / `↓` 可按整数 1 元步进）；点击“编辑”修改；点击“删除”并在确认框中确认。点击“⬇ 导出 CSV”按当前筛选条件下载全部匹配账单（不受分页限制）。
3. **统计图表 `/stats`**：默认当前月、口径“全部”。点击“全部 / 支出 / 收入”分段按钮，三张图与分类下拉立即联动刷新；切换月份、分类可查看不同范围；选择没有数据的月份（如很早的 `2000-01`）可查看空数据兜底：环图占位“当月暂无数据”、柱图与折线补 0、预算显示“未设置预算”。
4. **预算管理 `/budget`**：默认当前月，可看到约 72% 的“正常”状态；把月份切到上月可看到约 86% 的“预算预警”（琥珀色进度条与中文提示），切到上上月可看到约 105% 的“已超预算”（红色进度条与超出金额）。修改预算金额并“保存预算”；输入 `0` 并保存可清除当月预算。
5. **分类管理 `/categories`**：查看左侧 8 个支出默认分类与右侧 7 个收入默认分类；新增自定义分类；删除未被账单引用的自定义分类（默认分类无删除按钮，后端同样拦截）。
6. **退出**：点击右上角“退出”，清理本地认证存储与 Cookie 并回到登录页；此时再访问 `/records`、`/stats` 会被重定向回登录页，直接请求受保护 API 返回 401。

## 演示数据与统计口径

### 演示数据

- [`database/seed.py`](database/seed.py) 以**运行当天**为基准，固定随机种子 `3017`，生成最近 6 个自然月的演示数据：每月 9 笔支出 + 3 笔收入，共 12 笔 × 6 个月 = **72 笔账单**；每月 1 条预算，共 **6 条预算**；分类直接取自 `app.utils.defaults()`，共 **15 个**（8 支出 + 7 收入）。
- 每月 3 笔收入中固定包含“工资”“奖金”和 1 笔其他非工资 / 奖金类收入；支出金额在 20～180 元之间随机，便于展示分类占比。
- 6 个月预算使用率从早到晚的目标值约为 **60%、68%、76%、105%、86%、72%**：当前月约 72%（正常）、上月约 86%（预算预警）、上上月约 105%（已超预算），更早的三个月均为正常。预算金额 = 当月支出 ÷ 目标比例（保留两位小数），因此实际使用率与目标值略有舍入差异；具体金额与月份随运行日期变化。
- 仓库中的截图、测试断言与文档数值对应 **2026-12-26** 生成的演示库；演示数据均为脚本合成的虚拟账目，不代表真实用户账目。

### 预算状态规则

设 `使用率 = 当月支出 ÷ 当月预算 × 100%`：

| 接口状态值 | 界面文案 | 判定条件 | 界面表现 |
| --- | --- | --- | --- |
| `normal` | 正常 | 预算 > 0 且 使用率 < 80% | 橙色进度条，显示使用率与剩余额度 |
| `warning` | 预算预警 | 80% ≤ 使用率 < 100% | 琥珀色进度条，提示已达到 80% 预警线并显示剩余额度 |
| `over` | 已超预算 | 使用率 ≥ 100% | 红色进度条，提示已达到 100% 并显示超出金额 |
| `unset` | 未设置预算 | 未设置当月预算，或预算金额为 0 | 使用率按 0 处理，不执行除法，提示前往预算页设置 |

- 剩余额度 = 当月预算 − 当月支出；为负数时表示已超出，界面显示“已超出 X 元”。
- 预算金额允许 `0`～`99,999,999.99`，最多两位小数；保存 `0` 即删除当月预算。预算与账单一样按用户隔离。
- 后端返回的状态值为英文枚举（`normal / warning / over / unset`），前端在展示时统一映射为中文。

### 统计三图口径

| 图表 | 数据范围 | 统计口径与实现 |
| --- | --- | --- |
| 当月分类占比（环图） | 所选月份；`type=income` 时聚焦收入，`type=all` 或 `expense` 时聚焦支出；可选分类 | 服务端 `SUM(amount)` 按分类分组（关联 `categories`），按金额倒序；无数据时前端显示“当月暂无数据”占位。 |
| 近 6 个月收支对比（并列柱状图） | 以所选月份为最后一个月，向前连续 6 个自然月；分类条件可选 | `type=all` 同时显示收入、支出两组柱；`type=expense` 只显示支出；`type=income` 只显示收入。SQL 按“月份 + 类型”分组求和，Python 对缺失的月份 / 类型补 0。 |
| 当月每日趋势（折线图） | 所选月份的自然日（1 日至当月最后一天）；聚焦口径与环图一致；分类条件可选 | SQL 按“日”分组求和，Python 按当月实际天数逐日补 0；无数据时为全 0 折线。 |

- 顶部汇总卡（收入 / 支出 / 结余 / 预算）始终按所选月份的整体收支统计，不随“支出 / 收入”口径或分类筛选变化；三张图才随口径与分类联动。
- 月度汇总用一条 SQL 的 `SUM(CASE WHEN ...)` 同时算出收入与支出；统计聚合在 MySQL 中通过 `SUM + GROUP BY` 完成，前端只负责渲染。MySQL 使用 `DATE_FORMAT(txn_date, '%Y-%m')` 与 `DAY(txn_date)`，pytest 的 SQLite 临时库走等价的 `strftime` 方言分支。
- 账单明细页的汇总卡同样只按所选月份整体统计，不受类型、分类筛选影响。

## API 一览

- 基础前缀：`/api`；除健康检查、注册、登录外，均需请求头 `Authorization: Bearer <token>`（JWT 有效期 24 小时）。
- 统一响应：成功 `{"code":0,"msg":"ok","data":...}`；失败 `{"code":<HTTP 状态码>,"msg":"...","data":null}`，并返回对应 HTTP 状态码。

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/health` | 否 | 健康检查，返回 `{status:"ok"}`。 |
| POST | `/api/auth/register` | 否 | JSON：`username`、`password`、`confirm_password`；用户名非空且 ≤80 字符，密码 ≥6 位且两次一致；重名 409；成功 201 返回 `{id,username}` 并写入 15 个默认分类。 |
| POST | `/api/auth/login` | 否 | JSON：`username`、`password`；成功 200 返回 `{access_token,user:{id,username}}`；账号或密码错误 401。 |
| GET | `/api/auth/me` | 是 | 当前登录用户 `{id,username}`。 |
| POST | `/api/auth/logout` | 是 | 返回 `{logged_out:true}`，并下发 5 个常见认证 Cookie 名的过期 `Set-Cookie`；JWT 无状态不吊销，前端清理本地存储与 Cookie 后回登录页。 |
| GET | `/api/categories?type=all\|income\|expense` | 是 | 当前用户的分类列表 `[{id,name,type,is_default}]`，`type` 默认 `all`；非法值 400。 |
| POST | `/api/categories` | 是 | JSON：`name`、`type`；成功 201；同用户同类型重名 409；参数不合法 400。 |
| DELETE | `/api/categories/<id>` | 是 | 仅可删除本人的非默认且未被任何账单引用的分类；不存在或非本人 404，默认分类 400，已被引用 409。 |
| GET | `/api/records?month=&type=&category_id=&page=` | 是 | 分页查询（每页 10 条，按日期倒序、同日期按 id 倒序）并返回 `pagination` 与 `summary`；`month` 为 `YYYY-MM`，`type` 默认 `all`；非法月份 / 类型 400；`page` 非法按 1 处理，超过末页返回空列表；`summary` 只按月份整体统计。 |
| POST | `/api/records` | 是 | JSON：`type`、`category_id`、`amount`、`txn_date`、`note`；分类须属于本人且类型匹配，金额、日期校验见上文；成功 201 返回账单。 |
| GET | `/api/records/<id>` | 是 | 本人账单详情；不存在或非本人 404。 |
| PUT | `/api/records/<id>` | 是 | 与新增相同的完整字段整体更新；校验同新增；失败 400 / 404。 |
| DELETE | `/api/records/<id>` | 是 | 删除本人账单，返回 `{deleted:true}`；不存在或非本人 404。 |
| GET | `/api/records/export.csv?month=&type=&category_id=` | 是 | 按筛选条件导出当前用户全部匹配账单（不分页）；`text/csv; charset=utf-8`，UTF-8 BOM，文件名 `ledger_<月份或all>_<YYYYMMDD>.csv`，表头 `日期,类型,分类,金额,备注`，类型为“收入 / 支出”，金额两位小数，备注公式注入防护；非法 `month` / `type` / 非整数 `category_id` 返回 400 JSON，分类不存在或非本人 404 JSON。 |
| GET | `/api/stats?month=&type=&category_id=` | 是 | 统计数据：`month`、`focus_type`、`summary`、`pie:{type,items}`、`bar:{months,income,expense,visible_types}`、`line:{type,days,values}`；`month` 默认当前月，`type` 默认 `all`；非法参数 400。 |
| GET | `/api/budget?month=` | 是 | 返回所选月份（默认当前月）的 `amount`、`budget`、`expense`、`budget_usage`、`budget_remaining`、`budget_status`；未设置时 `amount` 为 `null`、状态 `unset`、使用率 `0.0`。 |
| POST / PUT | `/api/budget` | 是 | JSON：`month`（可省略，默认当前月，也可由查询参数传入）、`amount`（0～99,999,999.99，最多两位小数）；存在则更新、不存在则新增，`amount=0` 删除当月预算；返回最新预算状态对象；非法参数 400。 |

更完整的字段、校验规则、ER 关系与 SQL 说明见 [`docs/设计文档.md`](docs/设计文档.md)。

## 运行测试

### 后端自动化测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

最近一次实测结果：**36 passed**（约 8.84 秒；仅有 SQLAlchemy 旧 API 与 Python 3.12+ SQLite 日期适配器的弃用警告，不影响通过）。

- 测试通过 Flask `test_client` 调用接口；[`tests/conftest.py`](tests/conftest.py) 为每个用例在 `tmp_path` 下新建独立的 SQLite 临时库（`TESTING=True`、`JWT_SECRET_KEY='test'`），用例结束后销毁，**不会读写或污染 MySQL 演示库 `sk3017_ledger`**，也不读取 `TEST_DATABASE_URL`。
- [`tests/test_api.py`](tests/test_api.py) 共 36 个用例，覆盖：健康检查；注册 / 登录 / 重复注册 / 非法注册；未登录 401；15 个默认分类及顺序；分类新增 / 重名 / 默认分类删除拦截；账单新增、非法金额、非法日期、类型不匹配、列表、404、更新与删除、筛选与非法页码；统计默认口径、收入视图、工资奖金对账、非法月份、空月份；预算查询 / 设置 / 清零 / 非法参数 / 80% 与 100% 阈值边界；退出返回过期 Cookie 头；`/api/auth/me`；以及 CSV 导出 6 个用例（未登录 401、格式与转义、筛选且不分页、仅本人数据、非法参数、空数据仅表头）。
- 说明：pytest 默认在 SQLite 临时库上运行，MySQL 专属的 `DATE_FORMAT` / `DAY` 聚合 SQL 由真实 MySQL 演示库上的运行、真实浏览器截图与文档中的实测记录验证。

### 前端构建验证

```powershell
cd frontend
npm install
npm run build
```

构建成功会在 `frontend/dist/` 生成静态产物（该目录不入库）。

## 课程文档

| 文档 | 内容 |
| --- | --- |
| [`docs/设计文档.md`](docs/设计文档.md) | 项目概述、技术栈、系统架构与模块职责、数据库 ER 关系与四张表字段 / 约束 / 索引、JWT 认证与退出清理流程、REST API、统计口径与三图 SQL、预算预警算法、输入校验与异常处理、前端设计、运行与测试、已知限制。 |
| [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md) | M0～M6 里程碑的开发进展、问题、产出与实测数据，需求变更记录与最终交付状态。 |
| [`docs/DEBUG_LOG.md`](docs/DEBUG_LOG.md) | BUG-001～BUG-011 的真实现象、根因、解决方式与预防措施，以及需求澄清与复盘小结。 |
| [`docs/AI协作记录.md`](docs/AI协作记录.md) | 8 条关键 AI 协作记录（意图、提示词、AI 回复摘要、自己的修改或采纳）与协作经验小结。 |
| [`docs/课程设计报告.pdf`](docs/课程设计报告.pdf) · [`docs/课程设计报告.docx`](docs/课程设计报告.docx) | 课程设计报告：选题与功能、架构与数据库设计、核心实现与关键代码、8 张真实截图、实测与测试结果、问题与解决、总结与展望、AI 协作说明。报告封面的学生姓名、学号、教学班、递交日期等个人信息由作者本人补填后提交。 |
| [`docs/diagrams/architecture.png`](docs/diagrams/architecture.png) · [`docs/diagrams/er.png`](docs/diagrams/er.png) | 报告使用的系统架构图与数据库 ER 图。 |

## 工具脚本

| 脚本 | 作用 | 用法 |
| --- | --- | --- |
| [`tools/generate_report.py`](tools/generate_report.py) | 用 Pillow 重绘 `docs/diagrams/` 下的架构图与 ER 图，用 python-docx 生成报告 DOCX，并默认调用 `docx_pdf_reportlab.py` 用 reportlab 渲染 PDF。 | `.\.venv\Scripts\python.exe tools\generate_report.py`（默认）；`--no-pdf` 只生成图表与 DOCX；`--diagrams-only` 只重绘两张图；`--word-pdf` 改用本机 Word COM 导出 PDF。 |
| [`tools/docx_pdf_reportlab.py`](tools/docx_pdf_reportlab.py) | 按 DOCX 排版用 reportlab 直接渲染 PDF（微软雅黑 / Consolas 子集嵌入，不依赖 Microsoft Word）。 | 通常由 `generate_report.py` 自动调用。 |
| [`tools/capture_screenshots.mjs`](tools/capture_screenshots.mjs) | 启动本机 Edge / Chrome 无头浏览器，经 CDP 真实登录演示账号，截取 8 张页面截图并执行界面断言。 | 先让 Flask 托管已构建的前端并连接已灌入演示数据的库，再执行 `node tools\capture_screenshots.mjs`。脚本默认访问 `http://127.0.0.1:5056`；若按上文在 5000 端口启动，可先执行 `$env:LEDGER_BASE = "http://127.0.0.1:5000"`。还支持 `EDGE_PATH`、`CDP_PORT`、`SHOT_OUT` 环境变量。 |

> 上述报告生成与截图脚本会重写 `docs/`、`screenshots/` 下的已有产物，仅在想重新生成材料时运行。

## 已知限制与后续扩展

**当前限制**

- JWT 为无状态访问令牌，没有刷新令牌与吊销黑名单；退出通过清理前端认证存储 / Cookie 并由后端下发过期 Cookie 头实现，已签发的令牌在 24 小时有效期内仍可能被复用，生产环境应配合 HTTPS、更短的有效期与令牌黑名单。
- 单服务模式使用 Flask 自带开发服务器托管 `frontend/dist`（`run.py` 默认 `debug=True`），适合课程演示与本地使用，不适用于生产部署。
- 前端全量引入 ECharts，构建后的 JS 包约 1.2 MB，构建时会有体积提示但不影响运行。
- 未知前端路由统一重定向到 `/records`（未登录再跳 `/login`），没有独立的 404 页面。
- 自动化测试基于 SQLite 临时库，MySQL 专属 SQL 依赖真实 MySQL 运行验证。
- 演示数据由固定随机种子合成，仅用于展示；每次重跑 `seed.py` 都会清空并重灌四张表。

**后续可扩展（当前版本尚未实现）**

- 账单关键字搜索、按金额区间 / 日期区间筛选、批量操作；
- 周期记账 / 自动生成固定账单、账单模板；
- 分类预算、年度预算、预算超支通知；
- 刷新令牌与令牌吊销、修改密码、个人资料设置；
- 图表按年 / 自定义区间统计、数据导入（CSV / 银行账单）与更多导出格式。

## 开源协议与致谢

本项目基于 [MIT License](LICENSE) 开源，版权归作者所有，可自由学习、使用与修改，请保留版权与许可声明。

感谢 SK3017《Python Web企业级项目开发》课程与指导老师；感谢 Flask、SQLAlchemy、Vue、Vite、ECharts、pytest 等开源项目。

---

**仓库地址**：[https://github.com/foam255/xiaoju-account-book](https://github.com/foam255/xiaoju-account-book)

如果这个项目对你有帮助，欢迎 Star ⭐
