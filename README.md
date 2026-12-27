课程设计选题：题目三-个人记账本（收支管理 + 图表统计）

# 小橘记账本 · 个人记账本（收支管理 + 图表统计）

> SK3017《Python Web企业级项目开发》课程设计 · 路线 B · 题目三

**小橘记账本**是一款面向个人用户的收支记账 Web 应用：用一笔笔账单记录日常开销与收入，用直观的图表看懂钱花在了哪里，再用月度预算提醒自己别超支。

当前版本采用 **Flask + Jinja2 服务端渲染 + MySQL + 本地 ECharts** 架构：页面由 Flask 路由直接渲染，登录态使用服务端 Session 签名的 HttpOnly Cookie，所有写操作使用表单 POST + CSRF 校验。**不再使用 Vue 3 / Vite / Axios / JWT / CORS 的前后端分离方案**，运行时不需要 Node.js 或 npm 构建。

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
- [页面与表单路由](#页面与表单路由)
- [运行测试](#运行测试)
- [已知限制与后续扩展](#已知限制与后续扩展)
- [开源协议与致谢](#开源协议与致谢)

## 功能特性

| 模块 | 已实现功能 |
| --- | --- |
| 架构 | **Jinja2 服务端渲染**：Flask 页面路由 + 模板继承（`base.html`、页面模板、宏与提示片段）+ 业务服务层；浏览器只加载本地 CSS 与少量原生 JS，不再有独立前端工程、REST API 蓝图、JWT 或跨域配置。 |
| 注册与登录 | 用户名 + 密码注册（用户名非空且不超过 80 字符、密码至少 6 位并二次确认、重名返回 409），注册成功自动生成 15 个默认分类；登录校验通过后写入 Flask Session（24 小时有效），密码使用 Werkzeug 加盐哈希（scrypt）存储，不保存明文；登录页不显示、不预填任何演示账号。 |
| 退出与登录态 | 退出为 `POST /logout`（带 CSRF）；服务端 `session.clear()` 后回到登录页。受保护页面在未登录时重定向到 `/login`；HTML 响应设置 `Cache-Control: no-store`，配合前端 `pageshow` 检查，退出后按浏览器返回键不会恢复旧账目页面。 |
| 导航布局 | 登录后所有页面共用固定分格顶栏：品牌 + `账单 / 统计 / 预算 / 分类` 四个独立标签（当前页高亮）+ 当前用户名 + 退出按钮；≤700px 时导航换行等分。 |
| 分类管理 | 默认 8 个支出分类 + 7 个收入分类（含工资、奖金）；支持新增自定义分类（同用户同类型重名拦截）；仅未被账单引用的自定义分类可删除，默认分类前后端均禁止删除；所有操作校验当前用户归属。 |
| 账单管理 | 新增、查看、编辑、删除；按月份 / 类型 / 分类组合筛选，每页 10 条分页（日期倒序、同日按 id 倒序）；顶部收入、支出、结余与当月预算状态汇总卡；删除前二次确认；删除后自动修正页码。 |
| 输入校验 | 日期必须为真实存在的日期（如 2 月 30 日被拒绝）；金额非负、最多两位小数、上限 99,999,999.99；分类必须属于当前用户且与收支类型匹配；备注不超过 255 字符。服务端校验为准，表单回填保留用户输入；金额输入框聚焦时按 `↑` / `↓` 在个位加减 1 元并保持两位小数（如 `23.58` → `24.58` / `22.58`，空值按 `↑` 得 `1.00`、按 `↓` 得 `0.00`）。 |
| 统计图表 | 统计页支持 `全部 / 支出 / 收入` 口径切换（Jinja2 链接携带查询参数并由服务端重新渲染），月份、类型、分类筛选联动；三张图由本地 ECharts 5 渲染：① 当月支出或收入分类占比环图；② 以所选月为终点的近 6 个月收支并列柱状图；③ 当月每日趋势折线图。空月份有占位与补零兜底；聚合在服务端由 SQL `SUM + GROUP BY` 完成，页面只嵌入服务端准备好的 JSON。 |
| 预算管理 | 按月设置 / 修改预算，输入 0 或留空保存即清除当月预算；展示当月支出、预算金额、使用率、剩余（或超出）金额、进度条与中文状态：`正常`（低于 80%）、`预算预警`（≥80% 且 <100%）、`已超预算`（≥100%）、`未设置预算`；未设置时使用率为 0，不做除零。 |
| CSV 导出 | 账单页按当前筛选条件（月份 / 类型 / 分类）通过普通 GET 链接导出当前用户的全部匹配账单，不受分页限制；UTF-8 BOM 让 Excel 直接打开不乱码；表头 `日期,类型,分类,金额,备注`，金额固定两位小数，备注做公式注入防护；文件名 `ledger_<月份或all>_<YYYYMMDD>.csv`。 |
| 响应式 | 媒体查询适配窄屏（≤700px）：统计图折叠为单列、汇总卡两列、分类管理单列、导航换行；390px 宽度下主要页面实测无横向溢出。 |
| 工程质量 | **65 项 pytest 自动化测试**全部通过；8 张真实 Chrome 浏览器截图（2026-12-27 按 Jinja2 页面重新生成）；真实 MySQL 8.0.42 测试库验证统计聚合与预算；数据库建表与演示数据脚本齐备。 |

## 界面预览

> 以下均为真实 Chrome 无头浏览器访问本项目 Jinja2 服务端渲染页面的实际界面（视口宽 1440px；演示数据在 2026-12-27 生成）。登录页与注册页不显示、不预填任何演示账号信息。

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
    subgraph Browser["浏览器"]
        HTML["Jinja2 渲染的 HTML 页面"]
        JS["原生 app.js 渐进增强<br/>本地 ECharts 5 图表"]
        HTML --> JS
    end

    subgraph Server["Flask 应用（app/）"]
        BP["web 蓝图<br/>页面路由 · Session 登录 · CSRF"]
        SVC["services.py 业务服务<br/>SQLAlchemy ORM · SUM + GROUP BY"]
        TPL["Jinja2 模板<br/>base + 页面 + 宏"]
        STATIC["Flask 静态资源<br/>main.css · app.js · stats.js · 本地 ECharts"]
        BP --> SVC
        BP --> TPL
        BP --> STATIC
    end

    Browser -->|"HTTP GET 页面 / POST 表单 + Session Cookie"| BP
    SVC -->|"PyMySQL"| DB[("MySQL 8<br/>users · categories<br/>transactions · budgets")]
```

请求链路：浏览器发起页面 GET 或表单 POST → Flask `web` 蓝图（POST 先做 CSRF 校验，随后从签名 Session Cookie 读取 `user_id` 并加载当前用户）→ 路由调用 `services.py` 完成参数校验、权限范围过滤与数据库操作 → Jinja2 模板渲染完整 HTML 返回浏览器。账单、分类、预算、统计的读写均在服务端完成；收入、支出、分类占比、月度对比与每日趋势由数据库通过 `SUM + GROUP BY` 聚合，Python 只做缺失月份 / 日期的补零。统计页把结果 JSON 嵌入页面，由本地 ECharts 5 渲染三张图；其余 JS 仅做方向键步进、分类选项联动、自动提交、删除确认与往返缓存刷新等渐进增强，关闭 JS 后表单与链接仍可完成主要业务操作。

### 技术栈

| 层次 | 技术 | 版本 / 说明 |
| --- | --- | --- |
| 后端语言 | Python | ≥ 3.10；本次重构实测 3.14.6 |
| Web 框架 | Flask | 3.1.2 |
| 模板引擎 | Jinja2 | 3.1.6（随 Flask 使用，`requirements.txt` 显式锁定） |
| ORM | Flask-SQLAlchemy / SQLAlchemy | 3.1.1 / 2.0.43 |
| 数据库驱动 | PyMySQL / cryptography | 1.1.1 / 45.0.7 |
| 配置与工具 | python-dotenv / python-dateutil | 1.1.1 / 2.9.0.post0（后者用于演示数据的月份推算） |
| 会话与安全 | Flask Session（签名 Cookie）+ 自建 CSRF 同步令牌 | HttpOnly、SameSite=Lax；`SESSION_COOKIE_SECURE` 可按 HTTPS 环境开启 |
| 图表 | ECharts | 5.6.0（本地静态文件 `app/static/vendor/echarts.min.js`，随项目提供，无需外网或 npm） |
| 数据库 | MySQL | 8.x（本机实测 8.0.42），字符集 utf8mb4 |
| 测试 | pytest / requests | 8.4.2 / 2.32.5；pytest 使用内存 SQLite 临时库；requests 仅用于临时验收脚本，应用运行时不使用 |
| 浏览器验收 | Chrome + Playwright（仅本次验收临时安装） | 用于真实页面交互、图表 canvas 与 390px 响应式检查，未写入运行时依赖 |

版本以 [`requirements.txt`](requirements.txt) 为准；不再有 `frontend/package.json`，也不需要 Node.js / npm。

## 项目目录

```text
xiaoju-account-book/              # 本机目录名：课设_课程存档/
├── app/                          # Flask 应用（服务端渲染，无独立前端工程）
│   ├── __init__.py               # 应用工厂：配置、静态 MIME 校正、Session 用户加载、CSRF、模板上下文/过滤器、错误页、安全响应头
│   ├── routes.py                 # web 蓝图：登录注册、账单 CRUD/筛选/分页/CSV、统计、预算、分类
│   ├── services.py               # 业务服务：用户与默认分类、校验、查询、汇总、预算快照、SQL 聚合统计
│   ├── models.py                 # User / Category / Transaction / Budget 四个 ORM 模型
│   ├── utils.py                  # 默认分类、金额 / 月份 / 日期校验、近 6 月、预算状态算法与格式化
│   ├── extensions.py             # SQLAlchemy 实例
│   ├── static/
│   │   ├── css/main.css          # 暖橙 / 米色扁平风格与响应式样式
│   │   ├── js/app.js             # 渐进增强：分类联动、金额方向键步进、自动提交、删除确认、bfcache 刷新
│   │   ├── js/stats.js           # 读取页面 JSON 并用本地 ECharts 渲染三张图
│   │   └── vendor/               # echarts.min.js 与 ECharts LICENSE
│   └── templates/
│       ├── base.html             # 页面骨架、固定顶栏、退出表单、静态资源引用
│       ├── _flash.html           # 闪现消息
│       ├── _macros.html          # 预算状态提示宏
│       ├── error.html            # 400 / 403 / 404 / 405 / 500 错误页
│       ├── auth/                 # login.html、register.html
│       ├── records/              # list.html、form.html（新增与编辑复用）
│       ├── stats/index.html      # 统计图表页（嵌入服务端 JSON）
│       ├── budget/index.html     # 预算管理页
│       └── categories/index.html # 分类管理页
├── database/
│   ├── schema.sql                # 纯 DDL：建库与四张表（不含演示数据）
│   └── seed.py                   # 重建四张表并写入 demo 演示数据（随机种子 3017）
├── tests/
│   ├── conftest.py               # 每个用例独立的内存 SQLite 库、CSRF / 表单辅助函数、auth fixture
│   └── test_web.py               # 65 项服务端渲染页面、表单、权限、导出、统计与预算测试
├── screenshots/                  # 8 张真实 Chrome 截图（1440px 宽，2026-12-27 更新）
├── docs/                         # 开发日志等课程文档
├── .env.example                  # 环境变量模板（仅占位符，不含 JWT 配置）
├── .gitignore                    # 忽略 .env、.venv/、instance/、tmp/ 等本地文件
├── LICENSE                       # MIT
├── requirements.txt              # 后端与测试依赖（已移除 Flask-JWT-Extended / Flask-Cors）
├── run.py                        # 启动入口：python run.py（127.0.0.1:5000，debug=True）
└── README.md
```

> `.env`、`.venv/`、`__pycache__/`、`.pytest_cache/`、`instance/`、`tmp/` 等本地运行文件均被 [`.gitignore`](.gitignore) 忽略，不进入版本库。旧版 `frontend/`、`app/api.py`、`tests/test_api.py` 已在重构中删除。

## 快速开始

### 环境要求

| 依赖 | 要求 | 本次验证环境 |
| --- | --- | --- |
| Python | ≥ 3.10 | 3.14.6 |
| MySQL | 8.x，服务已启动，账号具备建库建表权限 | 8.0.42 |
| Node.js / npm | **不需要** | 运行时不再使用 |

以下命令均在项目根目录执行（本机为 `课设_课程存档/`，即仓库根目录）；PowerShell 示例适用于 Windows 10/11。

### 1. 克隆仓库

```powershell
git clone https://github.com/foam255/xiaoju-account-book.git
cd xiaoju-account-book
```

### 2. 创建虚拟环境并安装依赖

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
| `SECRET_KEY` | Flask 密钥，同时用于签名 Session Cookie 与 CSRF 令牌；把模板中的 `change-me` 换成自己的随机字符串，**不要使用默认值部署**。 |
| `DATABASE_URL` | MySQL 连接串，模板为 `mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/sk3017_ledger?charset=utf8mb4`；把 `YOUR_MYSQL_PASSWORD` 换成你本机的 MySQL 密码（如含 `@`、`:` 等特殊字符需 URL 编码），用户名、地址与库名按本机情况调整。未设置时应用回退到 `sqlite:///ledger.db` 便于本地试用。 |
| `TEST_DATABASE_URL` | 预留的测试库连接串（模板指向 `sk3017_ledger_test`）；pytest 当前使用内存 SQLite，不读取此变量。 |
| `SESSION_COOKIE_SECURE` | 本地 HTTP 调试保持 `false`；通过 HTTPS 部署时改为 `true`，让 Session Cookie 仅经 HTTPS 发送。 |

`.env` 已被 [`.gitignore`](.gitignore) 忽略，不会进入版本库；仓库中只有占位符模板 [`.env.example`](.env.example)，请勿提交真实密码或密钥。旧版的 `JWT_SECRET_KEY` 已不再使用。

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

### 5. 启动项目

```powershell
.\.venv\Scripts\python.exe run.py
```

浏览器打开 `http://127.0.0.1:5000`。现在只有 **一个 Flask 服务**：页面、表单、静态资源与图表数据都由它提供，不需要启动 Vite 开发服务器，也不需要 `npm install` / `npm run build`。

> 说明：`run.py` 固定以 `debug=True`、端口 `5000` 启动，不读取 `PORT` 环境变量；如需更换端口请直接修改 [`run.py`](run.py)。开发服务器仅用于本地课程演示，生产部署请使用 WSGI 服务器并关闭 debug。

### 6. 演示账号

| 项目 | 内容 |
| --- | --- |
| 用户名 | `demo` |
| 密码 | `demo123456` |
| 来源 | `database/seed.py` 创建（密码在库中为加盐哈希） |
| 初始数据 | 15 个默认分类、近 6 个自然月共 72 笔账单、6 条月度预算 |

> 登录页不显示、不预填演示账号，README 仅用于本地运行与课程验收时手动登录。也可以点击“注册”创建自己的账号：新用户会自动获得 15 个默认分类，没有账单与预算。

### 7. 演示路径

1. **登录**：打开页面自动进入 `/login`，输入 `demo / demo123456` 登录后进入“账单明细”；密码错误会在表单内显示中文提示。
2. **账单明细 `/records`**：默认每页 10 条分页；按月份、类型、分类组合筛选（切换类型时，不匹配的已选分类由脚本自动清空；点击“查询”提交）。点击“＋ 新增记账”填写类型、分类、金额、日期、备注并保存（金额框聚焦后按 `↑` / `↓` 可按整数 1 元步进）；点击“编辑”修改；点击“删除”并在确认框中确认。点击“⬇ 导出 CSV”按当前筛选条件下载全部匹配账单（不受分页限制）。
3. **统计图表 `/stats`**：默认当前月、口径“全部”。点击“全部 / 支出 / 收入”分段链接后，浏览器按服务端 URL 重新加载页面，三张图与分类下拉立即按新口径渲染；切换月份、分类可查看不同范围；选择没有数据的月份（如很早的 `2000-01`）可查看空数据兜底：环图占位“当月暂无数据”、柱图与折线补 0、预算显示“未设置预算”。
4. **预算管理 `/budget`**：默认当前月，可看到约 72% 的“正常”状态；把月份切到上月可看到约 86% 的“预算预警”（琥珀色进度条与中文提示），切到上上月可看到约 105% 的“已超预算”（红色进度条与超出金额）。修改预算金额并“保存预算”；输入 `0`（或留空）并保存可清除当月预算。
5. **分类管理 `/categories`**：查看左侧 8 个支出默认分类与右侧 7 个收入默认分类；新增自定义分类；删除未被账单引用的自定义分类（默认分类无删除按钮，服务端同样拦截）。
6. **退出**：点击右上角“退出”，服务端清空 Session 并回到登录页；此时再访问 `/records`、`/stats` 等会被重定向回登录页，使用浏览器返回键也不会恢复旧账目页面。

## 演示数据与统计口径

### 演示数据

- [`database/seed.py`](database/seed.py) 以**运行当天**为基准，固定随机种子 `3017`，生成最近 6 个自然月的演示数据：每月 9 笔支出 + 3 笔收入，共 12 笔 × 6 个月 = **72 笔账单**；每月 1 条预算，共 **6 条预算**；分类直接取自 `app.utils.defaults()`，共 **15 个**（8 支出 + 7 收入）。
- 每月 3 笔收入中固定包含“工资”“奖金”和 1 笔其他非工资 / 奖金类收入；支出金额在 20～180 元之间随机，便于展示分类占比。
- 6 个月预算使用率从早到晚的目标值约为 **60%、68%、76%、105%、86%、72%**：当前月约 72%（正常）、上月约 86%（预算预警）、上上月约 105%（已超预算），更早的三个月均为正常。预算金额 = 当月支出 ÷ 目标比例（保留两位小数），因此实际使用率与目标值略有舍入差异；具体金额与月份随运行日期变化。
- 本次 2026-12-27 生成的 SQLite 演示库中，2026-12 收入 5419.20、支出 870.05、结余 4549.15、预算 1208.40、使用率 72.00%（正常），与上方新截图一致；演示数据均为脚本合成的虚拟账目，不代表真实用户账目。

### 预算状态规则

设 `使用率 = 当月支出 ÷ 当月预算 × 100%`：

| 状态值 | 界面文案 | 判定条件 | 界面表现 |
| --- | --- | --- | --- |
| `normal` | 正常 | 预算 > 0 且 使用率 < 80% | 橙色进度条，显示使用率与剩余额度 |
| `warning` | 预算预警 | 80% ≤ 使用率 < 100% | 琥珀色进度条，提示已达到 80% 预警线并显示剩余额度 |
| `over` | 已超预算 | 使用率 ≥ 100% | 红色进度条，提示已达到 100% 并显示超出金额 |
| `unset` | 未设置预算 | 未设置当月预算，或预算金额为 0 | 使用率按 0 处理，不执行除法，提示前往预算页设置 |

- 剩余额度 = 当月预算 − 当月支出；为负数时表示已超出，界面显示“已超出 X 元”。
- 预算金额允许 `0`～`99,999,999.99`，最多两位小数；保存 `0` 或留空即删除当月预算。预算与账单一样按用户隔离。
- 服务层内部状态值为英文枚举（`normal / warning / over / unset`），模板展示时统一通过 `budget_status_label()` 映射为中文。

### 统计三图口径

| 图表 | 数据范围 | 统计口径与实现 |
| --- | --- | --- |
| 当月分类占比（环图） | 所选月份；`type=income` 时聚焦收入，`type=all` 或 `expense` 时聚焦支出；可选分类 | 服务端 `SUM(amount)` 按分类分组（关联 `categories`），按金额倒序；无数据时 ECharts 显示“当月暂无数据”占位。 |
| 近 6 个月收支对比（并列柱状图） | 以所选月份为最后一个月，向前连续 6 个自然月；分类条件可选 | `type=all` 同时显示收入、支出两组柱；`type=expense` 只显示支出；`type=income` 只显示收入。SQL 按“月份 + 类型”分组求和，Python 对缺失的月份 / 类型补 0。 |
| 当月每日趋势（折线图） | 所选月份的自然日（1 日至当月最后一天）；聚焦口径与环图一致；分类条件可选 | SQL 按“日”分组求和，Python 按当月实际天数逐日补 0；无数据时为全 0 折线。 |

- 顶部汇总卡（收入 / 支出 / 结余 / 预算）始终按所选月份的整体收支统计，不随“支出 / 收入”口径或分类筛选变化；三张图才随口径与分类联动。
- 月度汇总用一条 SQL 的 `SUM(CASE WHEN ...)` 同时算出收入与支出；统计聚合在 MySQL 中通过 `SUM + GROUP BY` 完成，Jinja2 页面只负责把服务端数据交给本地 ECharts 渲染。MySQL 使用 `DATE_FORMAT(txn_date, '%Y-%m')` 与 `DAY(txn_date)`，pytest 的内存 SQLite 走等价的 `strftime` 方言分支。
- 账单明细页的汇总卡同样只按所选月份整体统计，不受类型、分类筛选影响；未选月份时显示全部账单汇总，预算卡显示当前月预算。

## 页面与表单路由

- 所有业务页面由 Flask `web` 蓝图直接渲染；POST 表单均需隐藏字段 `csrf_token`，与 Session 中的令牌不一致时返回 400 错误页。
- 受保护页面未登录时重定向到 `/login`；旧版 `/api/*` 路由已移除，访问会得到 404 错误页。
- 错误页统一为 Jinja2 模板：400 / 403 / 404 / 405 / 500 均有中文提示与返回首页链接。

| 方法 | 路径 | 登录 | 说明 |
| --- | --- | --- | --- |
| GET | `/` | 否 | 已登录跳转 `/records`，未登录跳转 `/login`。 |
| GET | `/health` | 否 | 健康检查，返回 `{"status":"ok"}`。 |
| GET / POST | `/login` | 否 | GET 渲染登录页；POST 校验用户名 / 密码，失败 401 或 400 并回填用户名，成功写入 Session 后重定向 `/records`。 |
| GET / POST | `/register` | 否 | GET 渲染注册页；POST 校验用户名非空且 ≤80 字符、密码 ≥6 位且两次一致，重名 409；成功创建用户与 15 个默认分类并重定向 `/login`。 |
| POST | `/logout` | 是 | 校验 CSRF 后清空 Session，重定向 `/login`。 |
| GET | `/records?month=&type=&category_id=&page=` | 是 | 账单列表：筛选、每页 10 条分页、汇总卡与预算卡；非法月份 / 类型 / 分类返回 400。 |
| GET / POST | `/records/new` | 是 | GET 渲染新增账单表单；POST 校验并创建账单后重定向 `/records`；校验失败 400 并回填。 |
| GET / POST | `/records/<id>/edit` | 是 | GET 渲染编辑表单（仅本人账单，否则 404）；POST 校验并更新后重定向 `/records`。 |
| POST | `/records/<id>/delete` | 是 | 仅删除本人账单（否则 404）；保留筛选条件与页码重定向，末页删空自动回到上一页。 |
| GET | `/records/export.csv?month=&type=&category_id=` | 是 | 按筛选条件导出当前用户全部匹配账单（不分页）；UTF-8 BOM、CSV 转义、公式注入防护；非法参数 400，分类不存在或非本人 404。 |
| GET | `/stats?month=&type=&category_id=` | 是 | 统计页：服务端聚合后渲染三张图容器并嵌入 JSON；`month` 默认当前月，`type` 默认 `all`；非法参数 400。 |
| GET / POST | `/budget?month=` | 是 | GET 显示所选月预算与状态；POST 保存或清除预算（金额 0 或留空清除），成功重定向回 `/budget?month=...`；非法金额 / 月份 400。 |
| GET | `/categories` | 是 | 分类管理页，分支出 / 收入两栏。 |
| POST | `/categories` | 是 | 新增自定义分类；空名 / 超长 / 非法类型或同用户同类型重名会被拦截并闪现中文提示。 |
| POST | `/categories/<id>/delete` | 是 | 仅可删除本人的非默认且未被账单引用的分类；默认分类拦截，已有账单引用拦截，不存在或非本人 404。 |

## 运行测试

### 自动化测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

本次重构后的实测结果：**65 passed, 236 warnings in 11.12s**（警告为 Python 3.14 + SQLite 日期适配器弃用提示，不影响通过；如本机系统临时目录受限，可加 `-p no:cacheprovider` 并把 `--basetemp` 指向项目内可写目录）。

- 测试通过 Flask `test_client` 访问真实页面路由；[`tests/conftest.py`](tests/conftest.py) 为每个用例创建一个独立的 **内存 SQLite** 库（`TESTING=True`、`SECRET_KEY='test-secret'`），不读写 MySQL 演示库 `sk3017_ledger`，也不读取 `TEST_DATABASE_URL`。
- [`tests/test_web.py`](tests/test_web.py) 共 65 个用例，覆盖：健康检查与旧 `/api` 已移除；注册页面 / 成功 / 各类非法输入 / 重名；登录失败、Session Cookie 属性（HttpOnly、SameSite=Lax）、退出 CSRF 与 Session 清理；所有受保护页面未登录重定向；写操作 CSRF 防护；默认 15 个分类；分类新增、重名、非法类型、默认分类删除拦截、被引用拦截、越权删除；账单创建与列表、金额 / 日期 / 类型 / 分类 / 备注校验、越权分类拒绝、编辑 / 删除 / 404、越权不可编辑删除、末页删空页码回退；组合筛选、汇总卡与预算卡、分页与非法页码；CSV 导出格式 / 转义 / 公式注入防护 / 筛选不分页 / 用户隔离 / 非法参数 / 空导出；统计默认页、收入口径工资奖金对账、空月份补零、非法参数、分类筛选不改变汇总；预算查询 / 保存 / 更新 / 清零 / 留空清除 / 非法输入、阈值边界、三档状态页面与统计页预警、用户隔离；模板自动转义（XSS 防护）、错误页与工具函数。
- 真实 MySQL 8.0.42 测试库 `sk3017_ledger_test` 已做本次重构后的服务层验证：创建临时用户与账单 / 预算，确认 15 个默认分类、收入 5000.50 / 支出 32.30 / 结余 4968.20、预算 100.00 / 使用率 32.30% / 正常、环图合计 32.30、柱图 6 个月、折线 31 天、收入口径工资 4200.50 + 奖金 800.00、分页查询均正确；验证后已清理临时数据（测试库用户数回到 0），未改动演示库 `sk3017_ledger`。
- 真实 Chrome 无头浏览器验收（临时安装 Playwright 驱动本机 Chrome，未加入 `requirements.txt`）：验证登录错误提示、演示账号登录、账单分页 72 条、ECharts 三图真实 canvas 与收入口径切换、预算 72% 正常 / 86% 预警页面、分类新增删除、账单新增 / 编辑 / 删除、金额方向键 23.58 → 24.58 / 22.58、预算方向键 500.50 → 501.50 与清零、退出后返回键无法恢复受保护页面、390px 宽度四个主要页面无横向溢出；重新生成 8 张 1440px 截图。

### 前端构建验证

不再需要。项目已删除 `frontend/`、Vue / Vite / Axios 依赖与构建产物；本地 ECharts 与页面样式随 Flask 静态目录直接提供，克隆并安装 Python 依赖后即可运行。

> 课程报告与日志等材料随课程材料单独提交。

## 已知限制与后续扩展

**当前限制**

- Flask 默认 Session 为客户端签名 Cookie（仅防篡改，不加密内容），没有服务端会话表或令牌吊销黑名单；退出通过清空 Cookie、HTML `no-store` 与 `pageshow` 刷新避免返回键恢复旧页面，但被窃取的 Cookie 在 24 小时有效期内仍可能被复用。生产环境应启用 HTTPS、设置 `SESSION_COOKIE_SECURE=true`、缩短有效期并考虑服务端会话 / 吊销机制。
- `run.py` 使用 Flask 自带开发服务器（`debug=True`），适合课程演示与本地使用，不适用于生产部署。
- 统计图口径切换采用服务端整页重渲染（Jinja2 架构取舍），不再像旧版 SPA 那样局部刷新三张图；换来了无 Node 构建、单服务部署与更简单的请求链路。
- 页面脚本是渐进增强：禁用 JavaScript 时表单、筛选、分页、导出与统计仍可用，但金额方向键步进、分类选项联动、自动提交与删除确认弹窗不会生效。
- 本地 ECharts 为完整构建（约 1.03 MB），未做按需裁剪或打包压缩；不影响运行。
- 自动化测试基于内存 SQLite，MySQL 专属 SQL 由真实 MySQL 测试库单独验证；两者方言分支需同步维护。
- 演示数据由固定随机种子合成，仅用于展示；每次重跑 `seed.py` 都会清空并重灌四张表。

**后续可扩展（当前版本尚未实现）**

- 账单关键字搜索、按金额区间 / 日期区间筛选、批量操作；
- 周期记账 / 自动生成固定账单、账单模板；
- 分类预算、年度预算、预算超支通知；
- 服务端 Session 存储 / 吊销、修改密码、个人资料设置；
- 图表按年 / 自定义区间统计、数据导入（CSV / 银行账单）与更多导出格式。

## 开源协议与致谢

本项目基于 [MIT License](LICENSE) 开源，版权归作者所有，可自由学习、使用与修改，请保留版权与许可声明。

感谢 SK3017《Python Web企业级项目开发》课程与指导老师；感谢 Flask、Jinja2、SQLAlchemy、ECharts、pytest 等开源项目。

---

**仓库地址**：[https://github.com/foam255/xiaoju-account-book](https://github.com/foam255/xiaoju-account-book)

如果这个项目对你有帮助，欢迎 Star ⭐
