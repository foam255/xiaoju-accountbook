# 开发日志（DEVELOPMENT_LOG）

> 项目：题目三《个人记账本（收支管理 + 图表统计）》　课程：Python Web 企业级项目开发（SK3017）
> 协作 / 记录日期：2026-12-19、2026-12-20、2026-12-26、2026-12-27
> 使用工具：DeepSeek Harness（本机 Agent，主模型 deepseek-v4.1-flash；历史阶段曾使用插件调度与外部模型），直接在本机读写项目、运行 pytest、连接 MySQL 测试库并用真实 Chrome 验收。
> 口径说明：M0～M6 是历史阶段记录（初版 Jinja2 混合架构 → Vue 3 SPA + REST API → 细节增强与 CSV 导出）；**M7 为 2026-12-27 本次 Jinja2 服务端渲染重构后的当前最终状态**。凡历史阶段的测试数字、架构描述与当前不同处，均以 M7 为准；历史过程如实保留，不把旧架构写成当前架构。

## 一、里程碑总览

| 里程碑 | 名称 | 记录日期 | 验收标准（达成依据） | 状态 |
| --- | --- | --- | --- | --- |
| M0 | 项目启动 | 2026-12-19 | 读完课程设计资料，明确路线 B 题目三；确定 Flask / MySQL / 图表方向；在 `课设/` 初始化 Git 仓库，约定只使用 `sk3017_ledger`、`sk3017_ledger_test` 两个库。 | ✅ 历史阶段 |
| M1 | 后端 API 与数据库 | 2026-12-19 | 四表模型与唯一约束建立；注册 / 登录 / JWT 鉴权、分类、账单 CRUD、预算接口可调用；`seed.py` 首版生成 13 个默认分类（M6 扩充为 15 个，含工资、奖金）、72 笔演示账单、6 个月预算；统计接口改为服务端 `SUM + GROUP BY`（BUG-007）。 | ✅ 历史阶段 |
| M2 | 前端 SPA 与认证 | 2026-12-19 | 用户确认完全前后端分离后，Vue 3 + Vite + vue-router + axios 工程完成；登录 / 注册 / 路由守卫 / token 拦截器可用；`npm run build` 成功，Flask 能以正确 MIME 托管 `dist` 并支持 SPA 回退（BUG-003、BUG-005）。 | ✅ 历史阶段（前端已在 M7 删除） |
| M3 | 三图联动与预算 | 2026-12-20 | `StatsView` 渲染支出 / 收入分类环图、近 6 月收支柱图、每日趋势折线图；月份 / 类型 / 分类切换重新请求并更新；预算表单可保存，使用率与 normal / warning / over / unset 状态正确，超预算进度条封顶 100%；账单、分类、预算页面功能完整。 | ✅ 历史阶段（业务口径保留至 M7） |
| M4 | 联调测试与截图 | 2026-12-20 | 历史基线：`pytest -q` 为 26 passed；真实 MySQL 上 HTTP 核对登录、统计对账（2026-12 饼图合计 870.05 = 支出汇总）、预算预警；Edge 无头浏览器真实截取 5 张 1440px 截图（M6 已更新为 36 passed、8 张截图与新的预算比例）。 | ✅ 历史阶段 |
| M5 | 文档与交付 | 2026-12-26 | 历史阶段四份 Markdown 文档补强；README、`.env.example` 与当时代码一致；重新生成含真实截图与实测数据的 PDF / DOCX；清理根目录 20 个 `pip-*` 残留与旧进程；当时 pytest 26 passed、HTTP 冒烟通过。 | ✅ 历史阶段 |
| M6 | 细节增强、需求澄清与 CSV 导出 | 2026-12-26 | 按用户澄清停止蓝绿重做、保留原暖橙风格；完成列表式登录注册（无演示提示）、固定分格导航、显眼新增记账盒子、金额方向键整数步进、预算状态中文化与 72% / 86% / 105% 演示比例、统计口径分段切换、工资 / 奖金默认收入、退出清 Cookie 与 bfcache 兜底；追加按筛选导出 CSV；当时构建零错误、pytest 36 passed、8 张真实截图、报告 24 页。 | ✅ 历史阶段（旧 SPA 最终状态，已被 M7 取代） |
| M7 | **Jinja2 服务端渲染重构（本次）** | 2026-12-27 | 按用户明确要求放弃完全前后端分离，重构为 Flask + Jinja2 + Session + CSRF + MySQL + 本地 ECharts；删除 Vue / REST / JWT / CORS；全部业务功能、暖橙风格与 SQL 聚合口径保留；**pytest 65 passed**、真实 MySQL 8.0.42 测试库验证通过、真实 Chrome 验收通过、8 张新截图、README 与三份课程文档重写。 | ✅ **当前最终状态** |

**说明**：M0～M6 全部达成，但它们记录的是历史阶段；M7 推翻了 M2 / M5 / M6 中的 Vue SPA 架构与构建方式，保留了业务规则、视觉基线与验收方法。当前项目以 M7 为准。

## 二、按日期记录

### 2026-12-19 ｜ M0 项目启动

- **用户参与**：提供课程设计压缩包并要求提炼要点与方向；询问选题建议后确定题目三；授权在项目目录创建 Git 仓库、全权委托实现并提供本机 MySQL 凭据，明确只使用 `sk3017_ledger` 与 `sk3017_ledger_test`。
- **AI 工作**：阅读课程资料，提炼交付物与方向；给出 Flask + MySQL + ECharts、四张表的初版框架；初始化 Git 仓库与目录结构。
- **遇到问题**：初期委派边界不清，子代理把 `app/` 写到工作区根目录而非项目目录（BUG-001）；发现后立即移回并删除根目录误写，未触碰其他实验目录、原始压缩包与课程设计资料。
- **产出**：Git 仓库与初版提交；四表设计（`users`、`categories`、`transactions`、`budgets`）与技术栈定型。
- **里程碑**：M0 项目启动 ✅（历史阶段）

### 2026-12-19 ｜ M1 后端 API 与数据库

- **用户参与**：授权实现与测试；要求真实跑通、限定数据库使用边界。
- **AI 工作**：完成 Flask 应用工厂 `create_app()`、JWT 配置与统一 JSON 响应；实现注册（自动生成默认分类）、登录、`/api/auth/me`、`/api/auth/logout`、分类查询 / 新增 / 删除、账单分页筛选与增删改查、预算查询与保存；编写 `database/schema.sql`、`database/seed.py`（固定随机种子 3017）；将统计接口改为在 MySQL 侧用 `SUM + GROUP BY` 聚合，Python 只做近 6 月与每日补零。
- **遇到问题**：`seed.py` 出现字面量 `\n` 导致 `SyntaxError`（BUG-002），重写并编译检查后通过；`DATE_FORMAT(...) AS year_month` 触发 MySQL 1064 错误（BUG-004），别名改为 `ym_label`、表列加反引号；统计初版用 ORM 取数在 Python 聚合并返回，不符合规范（BUG-007），重写为原生 SQL 并在真实 MySQL 对账通过；pip 安装卡顿并遗留 20 个 `pip-*` 临时目录（BUG-006），核实依赖已装入 `.venv` 后直接验证，残留于收尾阶段清理。
- **产出**：`app/__init__.py`、`app/api.py`（M7 已删除）、`app/models.py`、`app/utils.py`、`app/extensions.py`；`database/schema.sql`、`database/seed.py`；`.env.example`、`.gitignore`、`requirements.txt`。历史提交包括 `a7b3291`、`41efc40`。
- **里程碑**：M1 后端 API 与数据库 ✅（历史阶段）

### 2026-12-19 ｜ M2 前端 SPA 与认证（历史阶段，M7 已删除）

- **用户参与**：先询问“前后端能否分离”，在了解改造点与代价后明确“使用前后端分离”。
- **AI 工作**：项目由初版 Jinja2 混合渲染重构为 Vue 3 + Vite + vue-router + axios + ECharts 的纯 SPA，后端只返回 JSON。完成 `LoginView`、`RegisterView`、`http.js` 请求 / 响应拦截器（自动附带 Bearer token，401 清 token 并跳登录）、路由守卫；后端增加 CORS（仅本地开发端口）与 `/assets` 静态托管、SPA 回退；执行 `npm run build` 生成 `frontend/dist`。
- **遇到问题**：系统 TEMP 下 esbuild 报 `Access denied` 构建失败（BUG-003），将 `TEMP/TMP` 指向项目内 `frontend/tmp` 后构建成功；Flask 直接托管时模块 JS MIME 为 `text/plain` 导致页面异常（BUG-005），改为按扩展名 `send_file(..., mimetype=...)` 并补齐 `request` 引用，同时确认 `/stats` 等前端路由回退返回 `index.html`。
- **产出**：`frontend/` 工程与历史提交 `f584430`、`6981c46`、`3543e94`、`8695fff`（这些前端文件在 M7 已全部删除）。
- **里程碑**：M2 前端 SPA 与认证 ✅（历史阶段）

### 2026-12-20 ｜ M3 三图联动与预算（历史阶段，业务规则保留至 M7）

- **用户参与**：要求三张图、预算、分类页面补完整并真实截图验收。
- **AI 工作**：完成 `StatsView.vue`：默认当月，可按月份、类型（全部 / 收入 / 支出）、分类筛选后重新请求 `/api/stats` 并更新三张 ECharts 图（分类环图、近 6 月收支柱图、每日趋势折线图）；汇总卡片显示收入 / 支出 / 结余 / 预算状态与使用率，下方进度条按状态显示“预算预警 / 已超预算 / 预算状态”。补齐 `RecordsView`（汇总卡片、月份 / 类型 / 分类筛选、分页、编辑 / 删除）、`RecordFormView`（新增 / 编辑、类型切换后分类联动过滤）、`BudgetView`（月份切换、预算保存、使用率与状态）、`CategoriesView`（新增分类、删除自定义分类、默认分类只显示“默认”徽标）。预算按 `<80% normal`、`80%≤usage<100% warning`、`≥100% over`、未设置或 0 为 `unset`（不除零）计算。
- **遇到问题**：需保证空月份（如 2000-01）仍返回 6 个月零值与完整当月天数；预算为 0 时不能发生除零；ECharts 需在 DOM 渲染后初始化、窗口变化时 `resize`、组件卸载时 `dispose`。均已按设计实现并通过当时真实接口验证。
- **产出**：历史阶段 `frontend/src/views/` 五个视图与 `main.css`；这些业务规则在 M7 已迁移为 Jinja2 页面 + `app/services.py` + `app/static/js/stats.js`。
- **里程碑**：M3 三图联动与预算 ✅（历史阶段）

### 2026-12-20 ｜ M4 联调测试与截图（历史阶段）

- **用户参与**：要求“必须服务端 SQL 聚合”、真实测试、真实浏览器截图与对账数字，不满足于口头说明。
- **AI 工作**：编写并运行 `tests/test_api.py`（26 个用例）；真实 MySQL 上用临时端口 5056 启动后端做 HTTP 冒烟；使用本机 Edge 无头模式访问页面，登录演示账号后截取登录、账单、统计、预算、分类 5 张 1440px 宽真实截图；收尾阶段逐张人工查看截图。
- **遇到问题**：截图时旧 Flask 进程与截图脚本曾残留，收尾阶段核对命令行后停止；旧版 PDF 生成时间早于最终修复与截图，列入 M5 重新生成。
- **当时实测结果**：`pytest -q` 为 26 passed；HTTP 核对 2026-12 饼图合计 870.05 = 支出汇总，柱图 6 个月，折线 31 天，预算预警 84%；`/assets/*` MIME 正确。**以上均为历史阶段结果，不代表当前。**
- **产出**：`tests/conftest.py`、`tests/test_api.py`（M7 已重写为 `test_web.py`）；历史阶段 5 张截图（后续 M6 / M7 更新为 8 张）。
- **里程碑**：M4 联调测试与截图 ✅（历史阶段）

### 2026-12-20 ｜ M5 文档与交付（历史阶段）

- **用户参与**：要求“如实写、不编造、不夸大”，把文档补到可直接评阅的质量，并清理残留、重新生成最终报告。
- **AI 工作**：收尾阶段做只读审计、检查截图、实跑 pytest、临时端口 HTTP 冒烟；清理工作区根目录 20 个 `pip-*` 目录（合计 8.37 MB）；停止旧 Flask 与旧截图 runner 进程；把文档补强为可直接评阅的版本并重写 README、将 `.env.example` 改为占位符；重新生成含真实截图与实测数据的 `docs/课程设计报告.pdf` 与 `.docx`。
- **遇到问题**：收尾复核发现 `database/schema.sql` 的 `budgets` 建表因 `year_month` 未加反引号报语法错误，且 ORM 模型缺少三个组合索引、两个金额 CHECK 与外键 `ON DELETE CASCADE`（BUG-008）——已修正 `schema.sql` 与 `app/models.py`，重建演示库并核对数据一致；`GET /assets/nope.js` 返回 500 且静态路由无路径边界校验（BUG-009）——已加 `realpath + commonpath + isfile` 校验，返回 404。
- **产出**：历史阶段文档与报告；`docs/设计文档.md`、`docs/DEVELOPMENT_LOG.md`、`docs/DEBUG_LOG.md`、`docs/AI协作记录.md` 等。**注意：这些报告与设计文档描述的是历史 Vue 架构，本次 M7 未重新生成它们。**
- **里程碑**：M5 文档与交付 ✅（历史阶段）

### 2026-12-26 ｜ M6 细节增强、需求澄清与 CSV 导出（历史阶段）

- **用户参与与需求澄清**：用户先发来原网站截图并要求“整体重做前端为蓝绿财务工作台”，随后紧急澄清“不是按照截图风格，截图是原网站的，我要重做”实际是希望**保留原暖橙 / 米色风格、只修改细节**；之后追加 CSV 导出需求。AI 接到澄清后立即停止蓝绿重做方案：当时只做了只读检查，尚未写入任何蓝绿样式或模板，因此不需要回退提交；最终界面仍是原暖橙 / 米色扁平风格（`#fff8f0` 背景、白卡片、`#ffd4ad` 细橙边、`#ff8c42` 主按钮、`#00897b` 青绿链接 / 徽标），只落地用户点名的细节。
- **AI 工作（细节）**：
  1. **登录 / 注册**：保持原居中卡片风格，改为列表式表单行（登录：用户名 / 密码 + 登录 / 注册；注册：用户名 / 密码 / 确认密码 + 注册 / 登录）；删除所有演示账号提示与预填，Enter 可提交，按钮 loading 与中文错误提示；登录后保存 token 与 user 并 `router.replace('/records')`。
  2. **固定分格导航**：新增 `layouts/AppLayout.vue`，`position:fixed` 暖橙顶栏：品牌 + “账单 / 统计 / 预算 / 分类”四个独立边框标签（active 橙底白字）+ 用户名 + 退出；所有登录后页面统一使用，桌面顶部留白 92px、移动 132px；≤700px 时导航换为四等分第二行，当时实测 1440 与 390 宽度不溢出。
  3. **账单页**：新增“记一笔新收支”暖橙高亮盒子，内含大号实心橙色“＋ 新增记账”主按钮与描边“⬇ 导出 CSV”次按钮；筛选栏移除新增入口；汇总卡增加预算卡（中文状态）；保留筛选、分组、表格、分页、空态、加载 / 错误、删除确认；类型变化时清空不匹配分类。
  4. **金额方向键**：新增 `utils/amount.js::stepAmountValue()`；金额输入框使用 `step="any"` + 方向键监听，↑ 个位加 1、↓ 个位减 1（23.58 → 24.58 / 22.58），空值 ↑ → 1.00、↓ → 0.00，保持两位小数且不小于 0；手工输入仍由前端正则与后端 `parse_amount` 双重校验。
  5. **预算中文化与演示比例**：`utils/budget.js` 将 `normal / warning / over / unset` 映射为 正常 / 预算预警 / 已超预算 / 未设置预算；统计页与预算页显示中文状态、进度条（预警琥珀、超支红）、带底色提示条、80% / 100% 规则与触发原因。`database/seed.py` 调整 6 个月支出 / 预算比例约为 60%、68%、76%、105%、86%、72%：当前月约 72% normal、上月约 86% warning、上上月约 105% over。
  6. **统计页**：增加明显的“全部 / 支出 / 收入”分段按钮，点击重新请求 `/api/stats` 并以 `setOption(..., true)` 刷新三图（历史 SPA 阶段不整页刷新）；分类下拉随口径过滤（全部 15 / 支出 8 / 收入 7），切换口径时已选分类不匹配则清空；饼图 / 折线标题动态显示“收入 / 支出分类占比”“收入 / 支出每日趋势”，柱图单类型时只显示对应系列；保留空数据占位、loading / error / retry、resize / dispose。
  7. **默认收入分类扩充**：`app/utils.py::defaults()` 的收入分类增加 **工资、奖金**，支出 8 个不变，共 15 个（8 支出 + 7 收入：生活费、奖学金、兼职、理财、工资、奖金、其他）；新注册用户自动获得。`seed.py` 每月三笔收入依次为工资、奖金、其他非工资类收入，共 72 笔；备注按分类生成。
  8. **退出登录**：`stores/auth.js::endSession()` 清除 localStorage 与 sessionStorage 中认证键，遍历过期全部可读 Cookie；后端 `/api/auth/logout` 返回 5 个过期 `Set-Cookie` 头兜底；401 拦截器执行同样清理与跳转；`router/index.js` 增加 `pageshow` 监听，修复退出后按返回键从 bfcache 恢复受保护页面（BUG-010）。
  9. **追加 CSV 导出**：后端 `GET /api/records/export.csv` 复用 `/api/records` 的筛选与校验口径，导出当前用户全部匹配记录（不分页，`txn_date DESC, id DESC`），响应 `text/csv; charset=utf-8`、UTF-8 BOM、中文表头 `日期,类型,分类,金额,备注`、类型“收入 / 支出”、金额两位小数、`Content-Disposition: attachment; filename="ledger_<月份或all>_<YYYYMMDD>.csv"`；用 Python `csv` 模块转义逗号 / 引号 / 换行，对 `= + - @ \t \r` 开头的备注前置 `'` 防公式注入；非法 `month/type` 或非整数 `category_id` 返回 400 JSON，分类不存在或不属于当前用户 404 JSON，未登录 401。前端用 Axios blob 下载（BUG-011）。测试新增至 36 个。
- **遇到问题**：① 退出后按浏览器返回键命中 bfcache（BUG-010），已在 router 增加 `pageshow` 校验并复测通过；② `responseType:'blob'` 时后端 JSON 错误被包在 Blob 中且默认拦截器拿不到 `Content-Disposition`（BUG-011），已让 `http.js` 解析 Blob 错误并以 `rawResponse` 返回完整响应；③ 需求“整体重做”与用户真实意图不符，已按澄清停止重做、保持原风格（R-001），未留下蓝绿样式。
- **当时实测结果**：`npm run build` 零错误；`pytest -q` 为 **36 passed, 686 warnings in 10.28s**；`seed` 输出 `users=1 categories=15 transactions=72 budgets=6`；真实 HTTP 与 Edge 无头浏览器验证通过；重新生成 8 张截图与 24 页报告。**以上为历史阶段结果，M7 已重新验证并取代。**
- **产出**：历史阶段 Vue 视图、工具、样式、API、seed、测试、截图与报告；这些前端文件与旧测试在 M7 已删除，业务规则被保留并迁移。
- **里程碑**：M6 细节增强、需求澄清与 CSV 导出 ✅（历史阶段）

### 2026-12-27 ｜ M7 Jinja2 服务端渲染重构（本次，当前最终状态）

- **用户参与与需求原话**：
  > 「因为我前期需求不明确，导致该项目没有用jinja2模板，故现在jinja2重构项目，放弃前后端完全分离的方式」
  用户主动承认前期需求不明确造成架构反复，并明确拍板回归 Jinja2 服务端渲染、放弃完全前后端分离；随后追加要求重写三份课程文档，并把 AI 协作记录的提示词写详细，避免被误解为“把文档丢给 AI 什么也不管”。这两次决定都由用户提出，AI 负责执行、验证与如实记录。
- **架构决策**：
  - 页面由 Flask 路由直接 `render_template()` 渲染，模板集中在 `app/templates/`；
  - 认证由 JWT 改为 Flask Session（签名 Cookie，HttpOnly、SameSite=Lax、24 小时有效）；
  - 所有 POST 表单加入 CSRF 令牌校验；表单提交采用 PRG（Post-Redirect-Get），校验失败回填并显示中文提示；
  - 删除 `frontend/`、`app/api.py`、JWT / CORS 依赖与旧 API 测试；不再需要 Node / npm / Vite；
  - ECharts 5.6.0 改为本地静态文件，Jinja2 页面嵌入服务端聚合好的 JSON，由 `stats.js` 渲染三图；
  - 保留 MySQL 四表、SQL `SUM + GROUP BY` 聚合、全部业务规则与暖橙 / 米色风格；保留少量原生 JS 渐进增强（方向键整数步进、分类选项联动、自动提交、删除确认、bfcache 刷新），关闭 JS 时主要表单与链接仍可操作。
- **AI 工作（真实执行）**：
  1. 盘点旧版所有页面、API、模型、工具函数与 36 项测试，列出功能清单与迁移口径；
  2. 新增 `app/services.py`（用户 / 默认分类、分类管理、账单校验与查询、汇总、预算快照与保存、统计聚合），所有查询按 `user_id` 隔离；
  3. 新增 `app/routes.py`（`web` 蓝图），实现登录 / 注册 / 退出、账单列表 / 新增 / 编辑 / 删除、CSV 导出、统计、预算、分类管理、健康检查与登录保护装饰器；
  4. 重写 `app/__init__.py`：应用工厂、Session 配置、用户加载、CSRF 校验、上下文处理器、`money` / `percent` 过滤器、中文错误页、安全响应头、HTML `no-store`、Windows 静态资源 MIME 校正；
  5. 新建 11 个 Jinja2 模板（`base.html`、`_flash.html`、`_macros.html`、`error.html`、`auth/login.html`、`auth/register.html`、`records/list.html`、`records/form.html`、`stats/index.html`、`budget/index.html`、`categories/index.html`）；
  6. 迁移并整理 `app/static/css/main.css`，编写原生 `app/static/js/app.js` 与 `app/static/js/stats.js`，将 ECharts 5.6.0 及 LICENSE 下载到 `app/static/vendor/`；
  7. 删除旧 `frontend/`、`app/api.py`、`tests/test_api.py`；更新 `requirements.txt`（加入 `Jinja2==3.1.6`，移除 Flask-JWT-Extended / Flask-Cors）、`.env.example`（移除 `JWT_SECRET_KEY`，加入 `SESSION_COOKIE_SECURE`）、`.gitignore`；
  8. `app/models.py` 把 `datetime.utcnow` 改为 `datetime.now(timezone.utc).replace(tzinfo=None)`，保持 MySQL DATETIME 的无时区 UTC 口径，减少弃用警告；
  9. 重写 `tests/conftest.py`（每个用例独立内存 SQLite）与 `tests/test_web.py`（65 项），覆盖认证、Session Cookie 属性、CSRF、分类、账单 CRUD 与校验、筛选 / 分页 / 汇总、CSV 6 组导出场景、统计、预算、XSS 自动转义、错误页与工具函数；
  10. 运行测试、真实 MySQL 测试库验证与真实 Chrome 验收，重新生成 8 张截图；重写 README 与三份课程文档。
- **遇到的问题与处理**：
  - **BUG-012 静态 JS MIME**：真实 Chrome 首次验收时统计页等待 `#pie-chart canvas` 超时；检查发现 Windows 下 Flask 默认静态路由把 `.js` 返回 `text/plain; charset=utf-8`，在 `X-Content-Type-Options: nosniff` 下被浏览器拒绝执行。已在 `app/__init__.py` 启动时用 `mimetypes.add_type` 校正 `.js/.mjs/.css/.svg/.json`；重启后 JS 为 `application/javascript; charset=utf-8`，三张 ECharts 图与全部交互验收通过。
  - **BUG-013 退出后返回键 bfcache 风险**：服务端渲染页面包含已渲染账目，退出后返回键可能从 bfcache 恢复旧页面；已对 HTML 响应设置 `Cache-Control: no-store`，并在 `app.js` 监听 `pageshow`，当 `event.persisted` 为真时强制 `window.location.reload()`；真实 Chrome 验证退出后 `go_back()` 最终仍为 `/login` 且不含“账单明细”。
  - **BUG-014 测试环境临时目录权限**：Windows 沙箱下 pytest `tmp_path` / 缓存目录权限失败；改用内存 SQLite 夹具并加 `-p no:cacheprovider`，不是业务代码缺陷，详见 `DEBUG_LOG.md`。
- **实测结果（本次，均来自实际执行）**：
  - **自动化测试**：`.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider` → **65 passed, 236 warnings in 11.12s**；警告为 Python 3.14 + SQLite 日期适配器弃用提示，不影响通过。普通环境可直接 `.\.venv\Scripts\python.exe -m pytest -q`。
  - **真实 MySQL 8.0.42（`sk3017_ledger_test`）**：创建临时用户 `jinja_verify_*` 与 5 笔账单 / 1 条预算，确认 15 个默认分类；`summarize` 收入 5000.5 / 支出 32.3 / 结余 4968.2、预算 100.0 / 使用率 32.3% / normal / 剩余 67.7；`build_stats` 饼图合计 32.3、近 6 月柱图、31 天折线、收入口径工资 4200.5 + 奖金 800.0、分页查询均正确；清理临时数据后测试库 `users` 为 0，未改动演示库 `sk3017_ledger`。
  - **真实 Chrome（无头）+ 临时 Playwright**：输出 `BROWSER_VERIFY_OK`；验证登录错误提示、演示账号登录、账单分页“第 1 / 8 页（共 72 条）”、三张 ECharts 真实 canvas 与 `getOption()` 标题 / 系列 / 数据点、收入口径切换（工资 / 奖金可见）、预算 72% 正常与 86% 预警页面、分类新增删除、账单新增 / 编辑 / 删除、金额方向键 23.58 → 24.58 / 22.58、预算方向键 500.50 → 501.50 与清零、退出后返回键仍在 `/login`、390px 宽度 `/records` `/stats` `/budget` `/categories` 无横向溢出；浏览器控制台除错误密码测试预期 401 外无错误。
  - **截图**：重新生成 `screenshots/` 8 张（1440px 宽）：`login.png` 19,092 B、`register.png` 20,829 B、`records.png` 82,578 B（1440×1115）、`stats.png` 78,186 B（1440×1251）、`stats_income.png` 72,749 B（1440×1251）、`budget.png` 47,578 B、`budget_warning.png` 49,466 B、`categories.png` 40,367 B。
  - **依赖与文档**：`requirements.txt` 已更新；`README.md` 已重写为 Jinja2 架构；`.env.example` / `.gitignore` 已同步；临时验收脚本、演示 SQLite 文件、Playwright 临时产物已清理（Playwright 未加入 requirements）。
- **产出**：`app/__init__.py`、`app/routes.py`、`app/services.py`、`app/utils.py`、`app/models.py`、`app/templates/`、`app/static/`、`tests/conftest.py`、`tests/test_web.py`、`README.md`、`requirements.txt`、`.env.example`、`.gitignore`、`screenshots/` 8 张；备份目录 `docs/AI协作记录.md`、`docs/DEBUG_LOG.md`、`docs/DEVELOPMENT_LOG.md` 重写（并同步工作区 `docs/` 副本）。
- **里程碑**：M7 Jinja2 服务端渲染重构 ✅（当前最终状态）

## 三、当前交付状态小结（M7 最终口径）

- **架构**：Flask 3.1.2 + Jinja2 3.1.6 服务端渲染 + Flask-SQLAlchemy / SQLAlchemy + PyMySQL + MySQL 8 + 本地 ECharts 5.6.0；**无独立前端工程、无 Node / npm 构建、无 REST API / JWT / CORS**。启动只需 `.\.venv\Scripts\python.exe run.py`。
- **功能**：注册登录（Session Cookie、密码哈希）、CSRF 防护、固定分格导航、分类管理（8 支出 + 7 收入，含工资 / 奖金）、账单增删改查 / 组合筛选 / 每页 10 条分页、金额方向键整数步进、按筛选导出 CSV（UTF-8 BOM、不分页、防公式注入）、统计三图与全部 / 支出 / 收入口径切换及分类联动、预算设置与中文预警（正常 / 预算预警 / 已超预算 / 未设置预算，80% / 100% 规则）、退出清 Session 与返回键保护，均已实现并通过 65 项 pytest、真实 MySQL 测试库与真实 Chrome 验证。
- **质量**：pytest **65 passed, 236 warnings in 11.12s**；真实 MySQL 8.0.42 验证 `MYSQL_VERIFY_OK` 并清理临时数据；真实 Chrome 验收 `BROWSER_VERIFY_OK`；8 张新截图；README 与三份课程文档已更新。
- **界面风格**：仍为原暖橙 / 米色扁平风格（`#fff8f0` 背景、白卡片、`#ffd4ad` 细橙边、`#ff8c42` 主按钮、`#00897b` 青绿点缀），无蓝绿重做残留。
- **待用户完成 / 本轮未处理**：
  1. 备份目录中的 `设计文档.md`、`课程设计报告.docx`、`课程设计报告.pdf` 仍是历史 Vue 架构描述，本次只按用户要求重写了三份过程文档；如需提交最新报告，需按 Jinja2 架构更新设计文档并重新生成报告。
  2. 报告封面个人信息（姓名、学号、教学班、递交日期）仍需用户本人填写。
  3. 本次重构改动目前在工作区，尚未收到 Git 提交 / 推送指令；是否提交、是否推送远端由用户决定。
  4. 若要在 HTTPS 生产环境部署，需在 `.env` 设置 `SESSION_COOKIE_SECURE=true`，更换强随机 `SECRET_KEY`，并使用 WSGI 服务器替代 `run.py` 的 Flask 开发服务器。
