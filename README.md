课程设计选题：题目三-个人记账本（收支管理 + 图表统计）

# 小橘记账本 · 课设项目（SK3017 Python Web 企业级项目开发）

本项目采用**前后端完全分离**架构：后端 Flask RESTful API + JWT + MySQL；前端 Vue 3 + Vite + vue-router + Axios + ECharts 5 单页应用（SPA）。支持多用户注册与数据隔离、收支分类与账单增删改查/筛选/分页、按筛选条件导出 CSV、三张 ECharts 统计图联动、月度预算预警。

> **界面风格说明**：最终界面仍是项目原有的**暖橙 / 米色扁平风格**（米白底 `#fff8f0`、白卡片、细橙边 `#ffd4ad`、橙色主按钮 `#ff8c42`、青绿链接/徽标 `#00897b`）。本轮用户最初提出“整体重做”后已澄清为“保留原风格、只改细节”，因此没有保留任何蓝绿重做样式；只做了登录/注册列表行且去掉演示提示、固定分格导航、显眼的新增记账盒子、金额方向键整数步进、预算状态中文化与演示比例调整、统计口径切换、默认收入分类扩充、退出清 Cookie 等细节，并追加了 CSV 导出。

- 课程：Python Web 企业级项目开发（SK3017）　选题：路线 B 题目三
- 仓库状态：本地 Git 仓库已完成，**尚未推送**至 GitHub/Gitee（待用户补充远端链接）
- 配套文档：[`docs/课程设计报告.pdf`](docs/课程设计报告.pdf)（最终版，含真实截图与实测数据）、[`docs/课程设计报告.docx`](docs/课程设计报告.docx)、[`docs/设计文档.md`](docs/设计文档.md)、[`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md)、[`docs/DEBUG_LOG.md`](docs/DEBUG_LOG.md)、[`docs/AI协作记录.md`](docs/AI协作记录.md)

## 功能清单

| 类别 | 功能 |
| --- | --- |
| 基础必做 | 注册（自动生成 15 个默认分类：8 支出 + 7 收入）、登录、JWT 鉴权（24h）、退出；密码 scrypt 哈希存储；登录/注册为原暖橙卡片内的列表式表单行，Enter 可提交，**页面不显示任何演示账号提示或预填** |
| 基础必做 | 账单新增、查看、编辑、删除；按月份/类型/分类筛选；每页 10 条分页；顶部收入/支出/结余/预算（中文状态）汇总卡；删除前确认 |
| 基础必做 | 分类管理：8 个支出默认分类 + 7 个收入默认分类（生活费、奖学金、兼职、理财、**工资**、**奖金**、其他）；可新增自定义分类、删除未被引用的自定义分类（默认分类不可删） |
| 基础必做 | 统计：支出/收入分类占比环图、近 6 个月收支对比柱图、每日趋势折线图；明显的“全部 / 支出 / 收入”分段切换，点击即刷新三图；分类下拉随口径过滤并在不匹配时清空 |
| 加分扩展 | 月度预算保存、使用率、剩余额度与预警（`<80%` normal、`80%~<100%` warning、`≥100%` over、未设置/0 为 unset 不除零）、进度条；界面中文化为 正常 / 预算预警 / 已超预算 / 未设置预算，并说明 80% 预警、100% 超支规则 |
| 加分扩展 | 按当前筛选条件导出 CSV：`GET /api/records/export.csv`，UTF-8 BOM、中文表头、金额两位小数、备注公式注入防护，导出全部匹配记录（不受分页限制），仅当前用户数据 |
| 加分扩展 | 固定分格顶部导航（所有登录后页面统一）、金额输入框 ↑/↓ 在个位 ±1 元（保持两位小数，空值 1.00/0.00）、退出清空 localStorage/sessionStorage 认证键与全部 Cookie、401 同样清理跳转、bfcache 返回键兜底 |
| 加分扩展 | 统计由服务端 SQL `SUM + GROUP BY` 完成，Python 仅补零；空月份空数据兜底；SPA 由 Flask 直接托管；**36 个自动化测试**；**8 张真实浏览器截图**；报告一键生成脚本与 Edge 无头 CDP 截图脚本 |

## 技术栈与环境要求

| 项 | 版本 / 要求 |
| --- | --- |
| 操作系统 | Windows 10/11（已在 Windows 11 验证） |
| Python | 3.13.2（项目使用 `课设/.venv` 虚拟环境） |
| 后端依赖 | 见 [`requirements.txt`](requirements.txt)：Flask 3.1.2、Flask-SQLAlchemy 3.1.1、SQLAlchemy 2.0.43、PyMySQL 1.1.1、cryptography 45.0.7、Flask-JWT-Extended 4.7.1、Flask-Cors 6.0.1、python-dotenv 1.1.1、pytest 8.4.2、requests 2.32.5（仅临时核对脚本使用，应用未使用）、reportlab 4.4.3、python-docx 1.2.0、python-dateutil 2.9.0.post0（已与 `.venv` 实际版本逐项核对一致） |
| 数据库 | MySQL 8.0（实测 8.0.42），仅使用 `sk3017_ledger`（演示库）与 `sk3017_ledger_test`（验证测试库）；utf8mb4 |
| 前端依赖 | Node.js v26.12.1 / npm 11.20.0；Vue ^3.5.13、vue-router ^4.5.0、axios ^1.8.4、echarts ^5.6.0、Vite ^6.2.0、@vitejs/plugin-vue ^5.2.1（见 `frontend/package.json` 与 `package-lock.json`）；无额外 UI 库/字体/CDN |

## 目录结构

```text
课设/
├── app/                    # Flask 后端：__init__.py（工厂/静态托管/异常处理）、api.py（含 CSV 导出）、models.py、utils.py、extensions.py
├── database/               # schema.sql（纯 DDL，不含数据）、seed.py（重建表并写入演示数据）
├── frontend/               # Vue 3 工程
│   ├── src/api/http.js     # Axios 实例：注入 Bearer token，401 清存储与 Cookie 跳登录，支持 blob 错误解析与 rawResponse
│   ├── src/router/index.js # 8 条路由记录 + meta.auth 守卫 + pageshow 校验
│   ├── src/layouts/AppLayout.vue # 固定分格暖橙导航（品牌 + 4 个标签 + 用户名/退出）
│   ├── src/stores/auth.js  # 会话工具：token/user 读写、清空 storage、遍历过期全部 Cookie
│   ├── src/utils/amount.js # 金额方向键步进：↑/↓ 个位 ±1，保持两位小数
│   ├── src/utils/budget.js # 预算状态中文化与百分比格式化
│   ├── src/views/          # Login / Register / Records / RecordForm / Stats / Budget / Categories（7 个页面）
│   ├── src/assets/main.css # 原暖橙扁平样式完整保留 + 细节增强样式（固定导航、列表行、新增盒子、分段按钮等）
│   ├── dist/               # npm run build 产物（本地保留用于 Flask 直接托管，被 .gitignore 忽略）
│   └── vite.config.js      # dev 端口 5173，/api 代理到 127.0.0.1:5000
├── tests/                  # conftest.py（每用例独立 SQLite 临时库）、test_api.py（36 用例，含 CSV 导出 6 例）
├── screenshots/            # login、register、records、stats、stats_income、budget、budget_warning、categories（8 张真实 1440 宽 PNG）
├── docs/                   # 四份 Markdown + AI协作记录、最终 PDF（24 页）/DOCX、diagrams/（报告用架构图与 ER 图）
├── tools/                  # generate_report.py、docx_pdf_reportlab.py、capture_screenshots.mjs（Edge 无头 + CDP 截图与界面断言）
├── .env.example            # 配置模板（全占位符）
├── .gitignore              # 忽略 .env、.venv/、缓存、instance/、node_modules/、dist/、tmp/、frontend/tmp/、pip-*/ 等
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
$env:TEMP = "..\tmp"; $env:TMP = "..\tmp"; npm run build
```

访问方式：生产/演示直接访问 `http://127.0.0.1:5000`（`/` 返回 `dist/index.html`，`/assets/*` 返回带正确 MIME 的 JS/CSS，`/stats`、`/records` 等前端路由回退 `index.html`）；开发模式访问 `http://localhost:5173`。前端改动后必须重新 `npm run build`，否则 5000 端口仍是旧构建。

## 演示账号与功能演示路径

- 演示账号：**`demo / demo123456`**（`seed.py` 生成；**登录页不再预填，也不显示任何演示账号提示**，评阅时手动输入；密码在库中为 scrypt 哈希）。也可在登录页点“注册”创建新用户（自动获得 15 个默认分类，无账单与预算）。
- 演示路径（已用 `tools/capture_screenshots.mjs` 在 Edge 无头浏览器真实走通并截图）：
  1. 打开 `http://127.0.0.1:5000` → 跳转 `/login`：居中暖橙卡片内为“用户名 / 密码”两行列表，底部“登录”主按钮与“注册”次按钮；输入 `demo / demo123456` 后按 Enter 或点“登录”进入账单明细 `/records`。顶部为固定在窗口顶部的暖橙分格导航：品牌“小橘记账本” + `账单 | 统计 | 预算 | 分类` 四个独立边框标签（当前页橙色实底白字）+ 右侧 `demo` 与“退出”。
  2. 账单明细 `/records`：默认演示库全量 72 条、8 页；汇总卡：收入 **32255.44** / 支出 **5656.38** / 结余 **26599.06** / 本月预算 **正常 · 72.0%**。标题右侧的暖橙高亮盒子内有醒目的“＋ 新增记账”主按钮与“⬇ 导出 CSV”次按钮。按月份（如 2026-12，共 12 条 / 2 页）、类型、分类筛选；类型切换时分类下拉只保留匹配类型，已选不匹配分类会清空；“新增记账”填写类型/分类/金额/日期/备注保存（金额框聚焦后按 ↑/↓ 在个位 ±1 元，如 23.58 → 24.58 / 22.58；空值 ↑ → 1.00、↓ → 0.00）；“编辑”进入 `/records/:id/edit`；“删除”弹出确认框。
  3. 导出 CSV：在账单页选好月份/类型/分类后点击“⬇ 导出 CSV”，按钮显示“导出中…”并禁用，成功后浏览器下载 `ledger_<月份或all>_<YYYYMMDD>.csv`（UTF-8 BOM，可直接用 Excel 打开）；失败时按钮下方显示中文错误。
  4. 统计 `/stats`：默认当前月 2026-12、口径“全部”，汇总卡 收入 **5419.20** / 支出 **870.05** / 结余 **4549.15** / 预算 **正常 72.0%**；预算状态条为中文并说明“当月支出达到预算 80% 进入预算预警，达到 100% 为已超预算”。三图依次为“支出分类占比”环图（其他 264.07、学习 261.50、居住 159.03、娱乐 95.34、医疗 90.11，合计 870.05）、“近6个月收支对比”柱图（2026-07～2026-12）、“支出每日趋势”折线图（31 天）。点击明显的“收入”分段按钮：立即重新请求 `/api/stats` 并刷新三图（不整页刷新），饼图变为 **工资 4271.50、奖金 679.67、理财 468.03**（合计 5419.20），柱图只显示收入系列，折线变为“收入每日趋势”；此时分类下拉只列 7 个收入分类。切“支出”则分类下拉只列 8 个支出分类、柱图只显示支出系列；选择“学习”分类三图联动；选择空月份（如 2000-01）查看空数据兜底（饼图占位“当月暂无数据”、柱图全 0、折线全 0、预算“未设置预算”）。
  5. 预算 `/budget`：默认 2026-12 预算 **1208.40**、当月支出 **870.05**、使用率 **72.0%**、状态 **正常**、剩余 **338.35**；把月份切到 2026-11 查看 **预算预警 86.0%**（预算 1186.50 / 支出 1020.39 / 剩余 166.11，琥珀色进度条与中文原因说明）；切到 2026-10 查看 **已超预算 105.0%**（预算 1010.93 / 支出 1061.48 / 超出 50.55，红色进度条与中文提示）。预算金额框同样支持 ↑/↓ 个位 ±1 元；修改金额并“保存预算”，或把金额改为 0 保存可清除当月预算（未设置预算）。
  6. 分类 `/categories`：左侧 8 个支出默认分类、右侧 7 个收入默认分类（生活费、奖学金、兼职、理财、工资、奖金、其他），均有“默认”徽标；可新增自定义分类，删除仅对自定义且未被账单引用的分类可用（默认分类无删除按钮，后端同样拦截）。
  7. 退出：点击右上角“退出”，清除 localStorage/sessionStorage 中的 token、user 等认证键与全部浏览器 Cookie，调用 `/api/auth/logout`（后端返回过期 Set-Cookie 头兜底），`router.replace('/login')` 回到登录页；之后按浏览器返回键或手动访问 `/records`、`/stats` 均被路由守卫重定向 `/login`，不带令牌访问 API 返回 401。

> 关于旧截图里的“预算 warning 84%”：规则是当月支出达到预算 80% 进入预警、达到 100% 为超支；旧演示数据把当前月预算设为支出的约 1/0.84，所以一打开就触发预警。现在界面全部中文显示状态并解释原因，且 seed 改为当前月约 72%（正常）、上月约 86%（预警演示）、上上月约 105%（超支演示），其余月份正常。

## 自动化测试与真实核对

```powershell
cd 课设
.\.venv\Scripts\python.exe -m pytest -q
# 实测结果：36 passed, 686 warnings in 10.28s（退出码 0；警告为 SQLAlchemy Query.get 旧 API 与 Python 3.12+ SQLite 日期适配器弃用提示，不影响通过）
.\.venv\Scripts\python.exe -m compileall -q app
```

测试使用 Flask `test_client`，每个用例在 `tmp_path` 新建 SQLite 临时库（`TESTING=True`、`JWT_SECRET_KEY='test'`），覆盖健康检查、注册/登录/重复注册/非法注册、未登录 401、**15 个默认分类及名称顺序**、分类新增/重复/默认删除拦截、账单新增/非法金额/非法日期/类型不匹配/列表/不存在 404/更新删除/筛选（含非法 page）、统计默认（6 月 31 天）/收入视图/**工资奖金收入记录对账**/非法月份/空月份、预算查询/设置/清零/非法参数/**`budget_info` 80%/100% 阈值边界**、**登出返回过期 Set-Cookie 头**、`/api/auth/me`，以及 **CSV 导出 6 个用例**（未登录 401；BOM/Content-Type/文件名/表头/中文/金额两位小数/逗号引号换行转义/公式注入防护；筛选且不分页截断；仅导出本人数据；非法参数 400/404；空数据仅表头）。MySQL 方言查询（`DATE_FORMAT`、`DAY`）由真实 HTTP 冒烟与截图验收覆盖。

**收尾实测 HTTP 摘要**（演示库 `sk3017_ledger`，临时端口 5056，测完已停止）：

| 检查项 | 实测结果 |
| --- | --- |
| `GET /api/health` | 200 `{"code":0,"data":{"status":"ok"},"msg":"ok"}` |
| 未登录 `GET /api/stats` / `GET /api/records/export.csv` | 401 `application/json`，`{"code":401,"msg":"未登录或缺少令牌","data":null}` |
| `POST /api/auth/login` demo/demo123456 | 200，JWT 三段式 HS256；错密码 401“用户名或密码错误”；`/api/auth/me` 返回 `{id:1,username:"demo"}` |
| `POST /api/auth/logout` | 200 `{logged_out:true}`，响应含 5 个 `Max-Age=0` 的过期 Set-Cookie 头（`access_token_cookie`、`refresh_token_cookie`、`session`、`csrf_access_token`、`csrf_refresh_token`） |
| `GET /api/categories` | 200，共 15 个：支出 8（餐饮、交通、学习、娱乐、购物、居住、医疗、其他），收入 7（生活费、奖学金、兼职、理财、工资、奖金、其他） |
| `GET /api/records`（无筛选） | 200，`items=10`，`per_page=10`，`total=72`，`pages=8`；全量 summary：income=32255.44、expense=5656.38、balance=26599.06；首条 2026-12-26 支出 其他 23.58 备注“日常杂项” |
| `GET /api/records?month=2026-12&type=expense` | 200，`total=9`；`summary`（按月不按类型）= income 5419.20 / expense 870.05 / balance 4549.15；`month=2026-12` 全部类型 total=12、pages=2；`month=2026-12&type=income` total=3（工资 4271.50、理财 468.03、奖金 679.67） |
| `GET /api/stats?month=2026-12` | 200；income 5419.20 / expense 870.05 / balance 4549.15 / budget 1208.40 / usage 72.0 / status **normal** / remaining 338.35；pie 5 项合计 870.05 = expense；bar.months=6（2026-07…2026-12）；line.days=31，折线合计 870.05 |
| `GET /api/stats?month=2026-12&type=income` | 200；focus_type=income；饼图 **工资 4271.50 + 奖金 679.67 + 理财 468.03 = 5419.20 = summary.income**；`visible_types=["income"]`；折线合计 5419.20 |
| `GET /api/stats?month=2026-12&type=expense&category_id=3`（学习） | 200；饼图仅“学习 261.50”，折线合计 261.50，柱图支出 `96.9, 324.06, 71.85, 0, 294.12, 261.5` |
| 空月份 `GET /api/stats?month=2000-01` | 200；pie.items=[]；柱图 6 个月全 0；line.days=31 全 0；status=unset、usage=0.0、expense=0.0 |
| `GET /api/budget`（6 个月） | 2026-07：预算 1430.27 / 支出 858.16 / 60.0% normal / 剩余 572.11；08：1667.25 / 1133.73 / 68.0% normal / 533.52；09：937.59 / 712.57 / 76.0% normal / 225.02；10：1010.93 / 1061.48 / **105.0% over** / −50.55；11：1186.50 / 1020.39 / **86.0% warning** / 166.11；12：1208.40 / 870.05 / **72.0% normal** / 338.35；2000-01：amount=null、unset、0.0 |
| `GET /api/records/export.csv`（全量） | 200 `text/csv; charset=utf-8`；`Content-Disposition: attachment; filename="ledger_all_20261226.csv"`；BOM `EF BB BF`；表头 `日期,类型,分类,金额,备注` + 72 条 = 73 行、3398 字节；首条 `2026-12-26,支出,其他,23.58,日常杂项` |
| `GET /api/records/export.csv?month=2026-12&type=income` | 200；`filename="ledger_2026-12_20261226.csv"`；3 条收入记录（工资 4271.50、理财 468.03、奖金 679.67），178 字节 |
| `GET /api/records/export.csv?month=2026-12&type=expense&category_id=3` | 200；2 条学习支出（109.73、151.77），137 字节；`month=bad` → 400 JSON；`category_id=abc` → 400 JSON；`category_id=99999` → 404 JSON |
| `GET /`、`GET /stats`、`/records`、`/budget`、`/categories`、`/login` | 均 200 `text/html; charset=utf-8`，内容与 `index.html` 一致（SPA 回退） |
| `GET /assets/index-rZ_G7VSu.js`、`index-BQpRG_zc.css` | 200 `application/javascript; charset=utf-8`（1,230,692 字节）、200 `text/css; charset=utf-8`（7,849 字节） |
| `GET /assets/nope.js`、`GET /api/nope`、`POST /api/health` | 404 JSON、404 JSON、405 JSON（均为统一 `{code,msg,data}` 结构） |

**统计口径速记**：`type=income` 时饼图/折线聚焦收入，`all` 或 `expense` 时聚焦支出；柱图 `all` 显示收入+支出两条、单类型只显示所选；分类条件同时作用于三条 SQL。月度汇总用 `COALESCE(SUM(CASE WHEN ...))` 一条 SQL；饼图 `SUM + GROUP BY` 分类；柱图按 `DATE_FORMAT(txn_date,'%Y-%m')`（别名 `ym_label`，避免 MySQL 保留字 `year_month`）与 `type` 分组，Python 对近 6 月缺失组合补 0；折线按 `DAY(txn_date)` 分组，Python 按当月实际天数逐日补 0。预算 `budget_info`：`<80` normal、`>=80 且 <100` warning、`>=100` over，预算缺失或 `<=0` 为 unset（usage 0，不除零），剩余 = 预算 − 支出；界面统一映射为中文。CSV 导出复用账单筛选口径（month 可空、type 默认 all、category_id 可选且须属于当前用户），不受分页限制，按 `txn_date DESC, id DESC` 排序，用 Python `csv` 模块转义并对公式起始字符加 `'` 前缀，响应带 UTF-8 BOM 与 `Content-Disposition`。

## API 清单（前缀 `/api`）

统一响应：成功 `{code:0,msg:"ok",data:...}`；失败 `{code:<HTTP状态码>,msg:"...",data:null}`。除 health、register、login 外均需请求头 `Authorization: Bearer <token>`。

| 方法 | 路径 | 登录 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/health` | 否 | 健康检查，返回 `{status:"ok"}` |
| POST | `/api/auth/register` | 否 | JSON `username`、`password`、`confirm_password`；用户名非空≤80、密码≥6 且两次一致；重名 409；成功 201 `{id,username}` 并写入 15 个默认分类 |
| POST | `/api/auth/login` | 否 | JSON `username`、`password`；成功 200 `{access_token,user:{id,username}}`；失败 401 |
| GET | `/api/auth/me` | 是 | 当前用户 `{id,username}` |
| POST | `/api/auth/logout` | 是 | 返回 `{logged_out:true}`，并返回 5 个常见认证 Cookie 名的过期 Set-Cookie 头；JWT 无状态不吊销令牌，前端清 storage 与 Cookie 后跳登录 |
| GET | `/api/categories?type=all\|income\|expense` | 是 | 当前用户分类列表 `[{id,name,type,is_default}]`；非法 type 400 |
| POST | `/api/categories` | 是 | JSON `name`、`type`；成功 201；重名 409；不合法 400 |
| DELETE | `/api/categories/<cid>` | 是 | 仅可删本人非默认且未被账单引用的分类；不存在/非本人 404、默认 400、有引用 409 |
| GET | `/api/records?month=&type=&category_id=&page=` | 是 | 账单分页（每页 10，按日期与 id 倒序）+ 汇总；month/type/category_id 非法 400；`page` 非法按 1，超过末页返回空 `items` |
| POST | `/api/records` | 是 | JSON `type`、`category_id`、`amount`、`txn_date`、`note`；金额非负≤99,999,999.99 且最多两位小数，日期须真实存在，分类须属于本人且类型匹配；成功 201 |
| GET | `/api/records/<rid>` | 是 | 本人账单详情；不存在/非本人 404 |
| PUT | `/api/records/<rid>` | 是 | 与新增相同的完整 JSON，整体更新；校验同新增；失败 400/404 |
| DELETE | `/api/records/<rid>` | 是 | 删除本人账单，返回 `{deleted:true}`；失败 404 |
| GET | `/api/records/export.csv?month=&type=&category_id=` | 是 | 按筛选导出当前用户全部匹配账单（不分页）；`text/csv; charset=utf-8`，UTF-8 BOM，`Content-Disposition: attachment; filename="ledger_<月份或all>_<YYYYMMDD>.csv"`，表头 `日期,类型,分类,金额,备注`，类型“收入/支出”，金额两位小数，备注公式注入防护；非法 month/type/非整数 category_id 400 JSON，分类不存在或非本人 404 JSON |
| GET | `/api/stats?month=&type=&category_id=` | 是 | 统计对象：`month`、`focus_type`、`summary`、`pie:{type,items}`、`bar:{months[6],income[6],expense[6],visible_types}`、`line:{type,days,values}`；`month` 默认当月；非法参数 400 |
| GET | `/api/budget?month=` | 是 | 预算与当月支出、使用率、状态、剩余；未设置返回 `amount:null,status:"unset",usage:0.0`；非法月份 400 |
| POST / PUT | `/api/budget` | 是 | JSON `month`（可省略，或查询参数）、`amount`（0～99,999,999.99，最多两位小数）；`amount=0` 删除当月预算；存在则更新否则新增；成功 200 返回状态对象；非法 400 |

更完整的请求/响应字段、校验规则、SQL 与算法见 [`docs/设计文档.md`](docs/设计文档.md)。

## 截图说明（真实浏览器生成，1440px 宽）

| 截图 | 尺寸 / 大小 | 内容与检查结论 |
| --- | --- | --- |
| [`screenshots/login.png`](screenshots/login.png) | 1440×1000 / 20,209 B | 原暖橙风格居中卡片：标题“小橘记账本”，列表式“用户名 / 密码”两行（左标签右输入，细橙线分隔），底部橙色“登录”主按钮与描边“注册”次按钮；输入框为空、**无任何演示账号提示** |
| [`screenshots/register.png`](screenshots/register.png) | 1440×1000 / 22,129 B | 原暖橙风格注册卡片：列表式“用户名 / 密码 / 确认密码”三行 + “注册”主按钮与“登录”次按钮；无演示提示 |
| [`screenshots/records.png`](screenshots/records.png) | 1440×1271 / 89,305 B | 固定分格导航（品牌 + 账单/统计/预算/分类四格，账单橙色高亮 + demo + 退出）；右上暖橙高亮盒子内为“⬇ 导出 CSV”与醒目的“＋ 新增记账”；汇总卡 收入 32255.44 / 支出 5656.38 / 结余 26599.06 / 本月预算 正常 · 72.0%；筛选栏、10 行账单（首行 2026-12-26 支出 其他 23.58 日常杂项）、编辑/删除按钮、分页“第 1 / 8 页（共 72 条）” |
| [`screenshots/stats.png`](screenshots/stats.png) | 1440×1254 / 96,067 B | 统计口径分段按钮（全部橙色高亮 / 支出 / 收入）；汇总 收入 5419.20 / 支出 870.05 / 结余 4549.15 / 预算 正常 72.0%；中文“预算状态：正常 72.0%”进度条与 80%/100% 规则；真实渲染的三张 ECharts 图（支出分类占比环图、近6个月收支对比柱图、支出每日趋势折线面积图，沿用原配色） |
| [`screenshots/stats_income.png`](screenshots/stats_income.png) | 1440×1254 / 84,039 B | 点击“收入”分段按钮后（不整页刷新）：收入按钮橙色高亮、分类下拉只剩 7 个收入分类；“收入分类占比”环图显示 **工资 4271.50、奖金 679.67、理财 468.03**；柱图仅收入单系列；折线为“收入每日趋势”；预算仍为正常 72.0% |
| [`screenshots/budget.png`](screenshots/budget.png) | 1440×1000 / 46,952 B | 预算管理（当前月 2026-12）：月份、预算金额 1208.40、保存预算按钮与方向键提示；当月支出 870.05 元、使用率 72.0%、状态“正常”、剩余 338.35 元、橙色进度条与中文规则说明 |
| [`screenshots/budget_warning.png`](screenshots/budget_warning.png) | 1440×1000 / 49,492 B | 预算管理切到 2026-11（预警演示月）：预算 1186.50、支出 1020.39、使用率 86.0%、状态“预算预警”、剩余 166.11 元，琥珀色进度条与中文原因说明“达到 80% 进入预警” |
| [`screenshots/categories.png`](screenshots/categories.png) | 1440×1000 / 44,240 B | 分类管理：名称输入、类型下拉、新增分类按钮；左“支出分类”8 项（餐饮、交通、学习、娱乐、购物、居住、医疗、其他），右“收入分类”7 项（生活费、奖学金、兼职、理财、**工资、奖金**、其他），默认分类带“默认”徽标 |

截图由 [`tools/capture_screenshots.mjs`](tools/capture_screenshots.mjs) 驱动本机 Edge 无头浏览器（Node 内置 WebSocket + Chrome DevTools Protocol）真实访问 Flask 托管的 SPA 生成：视口 `1440×1000`，先截登录/注册页，再真实输入 `demo / demo123456` 并按 Enter 登录，依次访问 `/records`、`/stats`、`/budget`、`/categories` 截整页；`stats_income.png` 为点击“收入”分段按钮后所截，`budget_warning.png` 为把月份切到 2026-11 后所截；所有图片均为最终构建 `dist/assets/index-rZ_G7VSu.js` + `index-BQpRG_zc.css` 的真实渲染结果，非白屏、非占位图、非拼图。脚本同时输出界面断言（无演示提示、列表行、固定导航、中文状态、画布尺寸等），全部通过。另在临时交互验证脚本中实测了登录错误提示、筛选/分页/删除确认、CSV 下载 Blob、方向键步进、统计切换三图刷新、预算保存/清零、分类新增/删除、退出清存储与 Cookie、返回键/401 拦截，以及 390px 宽度下各页面无横向溢出；详细结果见 `docs/DEVELOPMENT_LOG.md` M6。

## 文档与报告

| 文档 | 内容 |
| --- | --- |
| [`docs/设计文档.md`](docs/设计文档.md) | 项目概述、技术栈、架构图与模块职责、目录结构、ER 关系与四表字段/约束/索引、JWT 认证与退出清理流程、REST API 清单（含 CSV 导出）、统计口径与三图 SQL、预算预警算法与中文状态说明、校验/异常/安全、前端细节设计、运行与测试、已知限制 |
| [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md) | M0～M6 里程碑总览、按里程碑的进展/问题/产出/实测数据、两轮真实需求变更记录（前后端分离、R-001 视觉需求澄清）、最终交付状态 |
| [`docs/DEBUG_LOG.md`](docs/DEBUG_LOG.md) | BUG-001～BUG-011 真实现象/根因/解决/预防、需求澄清 R-001 与分类复盘小结 |
| [`docs/AI协作记录.md`](docs/AI协作记录.md) | 8 条真实关键协作（含本轮需求澄清与 CSV 导出），每条含意图/提示词/AI回复摘要/我的修改或采纳，以及协作总览表与经验小结 |
| [`docs/课程设计报告.pdf`](docs/课程设计报告.pdf) / [`.docx`](docs/课程设计报告.docx) | 最终版课程设计报告（24 页）：封面（姓名/学号/教学班/递交日期“待填写”）、选题、功能清单、架构与数据库设计（架构图/ER 图）、核心实现与关键代码、8 张真实截图、实测结果与测试（36 passed）、问题与解决（含需求澄清记录）、总结与展望、AI 协作说明、仓库链接待填写 |

报告由 [`tools/generate_report.py`](tools/generate_report.py) 生成：脚本用 Pillow 绘制 `docs/diagrams/architecture.png` 与 `docs/diagrams/er.png`，用 python-docx 输出 `docs/课程设计报告.docx`，再由 [`tools/docx_pdf_reportlab.py`](tools/docx_pdf_reportlab.py) 用 reportlab 按 DOCX 排版直接渲染同名 PDF（微软雅黑 / Consolas 子集嵌入，中文可复制可检索，不依赖 Microsoft Word）。重新生成（需 python-docx、Pillow、reportlab）：

```powershell
.\.venv\Scripts\python.exe tools\generate_report.py --no-pdf     # 仅生成图表与 DOCX
.\.venv\Scripts\python.exe tools\generate_report.py              # 生成 DOCX 并用 reportlab 渲染 PDF（默认，24 页）
.\.venv\Scripts\python.exe tools\generate_report.py --word-pdf   # 可选：改用本机 Word COM 导出 PDF
node tools\capture_screenshots.mjs                               # 可选：先在 5056 启动 Flask 后重新生成 8 张真实截图并做界面断言
```

## 已知事项与待完成项

1. **远端仓库待推送**：当前仅本地 Git 仓库，未配置远端；报告/README 中远端链接位置待用户推送至 GitHub/Gitee 后补充，本仓库不包含任何 token 或远端凭据。
2. **报告个人信息待填写**：封面“学生姓名 / 学号 / 教学班 / 递交日期”按要求写为“待填写”，由用户本人补填后提交。
3. **本地运行文件不入库**：`.env`（含本机密钥与 MySQL 密码）、`.venv/`、`frontend/node_modules/`、`frontend/dist/`、`.pytest_cache/`、`instance/`、`tmp/`、`frontend/tmp/` 等均被 `.gitignore` 忽略，Git 未跟踪；其中 `.venv`、`node_modules`、`dist` 与 `.env` 本地保留用于直接演示。
4. **演示数据**：`seed.py` 使用 `random.seed(3017)` 且以运行当天日期为基准生成近 6 个月数据，换一天重建日期窗口会变化；测试、截图与文档中的数值对应 2026-12-26 生成的演示库。演示数据仅供展示，不代表真实用户账目。
5. **界面与交互现状**：最终界面为原暖橙 / 米色风格，无蓝绿重做残留；旧版“预算状态英文、统计分类下拉未过滤、注册链接默认蓝色、无导航高亮、新增记账为文字链接”等瑕疵均已修复。仍存在的限制：无独立 404 页面（未知路由重定向 `/records`，未登录再到 `/login`）；ECharts 全量引入使单个 JS 包约 1.23 MB（构建仅有体积提示）；`page` 超过末页返回空列表；`Category.query.get` 产生 SQLAlchemy 弃用警告；`requests` 仅用于临时核对脚本、应用未使用。
6. **测试与认证范围**：pytest 36 用例基于 SQLite 临时库；真实 MySQL 8.0.42 的统计 SQL、分类筛选、预算状态、CSV 导出由真实 HTTP 冒烟与真实浏览器截图/交互验证。JWT 无刷新令牌与吊销黑名单，退出仅清前端存储与 Cookie 并由后端返回过期 Cookie 头兜底；HttpOnly Cookie 无法被前端脚本直接清除。本机已存在演示库时可直接 `run.py` 演示，无需重跑 `seed.py`。
