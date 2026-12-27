# 调试记录（DEBUG_LOG）

> 项目：题目三《个人记账本（收支管理 + 图表统计）》　课程：Python Web 企业级项目开发（SK3017）
> 当前验证环境：Windows　Python 3.14.6　Flask 3.1.2　Jinja2 3.1.6　MySQL 8.0.42　Chrome（无头，Playwright 临时驱动）
> 说明：BUG-001～BUG-011 是历史阶段（初版 Jinja2 混合架构 → Vue 3 SPA + REST API）真实发生并处理的问题，保留编号与经过；BUG-012～BUG-014 是 2026-12-27 Jinja2 服务端渲染重构中实际遇到或主动加固的问题。每条按“现象 → 根因 → 解决 → 预防 / 验证”记录；历史阶段的结果与当前最终状态分开标注。

## 一、历史阶段问题（BUG-001～BUG-011）

### BUG-001 ｜ 子代理越界，把 `app/` 写到工作区根目录
- **阶段**：初版实现阶段（历史）。
- **现象**：并行开发的子代理未严格遵守工作目录，在工作区根目录（与实验目录同级）新建了 `app/`，而不是写入项目目录 `课设/app/`。
- **根因**：委派提示只说了“实现后端”，没有把“只能在项目目录内写入”写成硬性边界；子代理默认工作目录是工作区根目录。
- **解决**：核对目录结构后，把后端代码移回 `课设/app/`，用 `git status` 确认项目目录内文件完整，随后删除根目录下误生成的 `app/`；用户原有的实验目录、压缩包未受影响。
- **预防**：后续委派一律写明绝对项目路径与可写范围；子任务完成后先检查 `git status` 和目录树，再合并结果。
- **结论**：已修复，未留下根目录残留。

### BUG-002 ｜ `database/seed.py` 含字面量 `\n` 导致语法错误
- **阶段**：初版实现阶段（历史）。
- **现象**：执行 `python database/seed.py` 直接报 `SyntaxError`，脚本无法解析，演示数据无法生成。
- **根因**：用 PowerShell 字符串拼接写文件时，换行转义被原样写成字面量 `\n`，没有形成真正换行；整份脚本被压成带转义字符的一行。
- **解决**：用文件写入工具重新生成 `database/seed.py`，恢复逐行 Python 代码；先编译检查通过，再执行并得到 `seeded demo data`。
- **预防**：写脚本统一用 `write` / `edit` 工具而不是 shell 拼接；生成后先做编译检查再运行。
- **结论**：已修复；`seed.py` 可重复执行（每次重建四张表，随机种子固定为 3017）。

### BUG-003 ｜ 前端首次构建失败：系统 TEMP 下 esbuild Access denied
- **阶段**：历史 Vue SPA 阶段（当前已删除前端构建，不再需要 npm / esbuild）。
- **现象**：执行 `npm run build`（Vite 6）时，esbuild 在系统临时目录清理 / 重命名文件报 `Access denied`，构建中断，`frontend/dist` 未生成。
- **根因**：Windows 下系统 TEMP 存在权限 / 安全软件占用，esbuild 子进程无法在默认临时目录完成文件操作。
- **解决**：把 `TEMP`、`TMP` 指向项目内可写的 `frontend/tmp` 后重新构建成功，产出 `dist/index.html`、约 1.2 MB 的 JS 和约 1.95 KB 的 CSS。
- **预防**：Windows 构建前显式设置项目内临时目录；`frontend/tmp/` 已加入 `.gitignore`。
- **结论**：历史阶段已修复；本次 Jinja2 重构后不再存在该构建步骤。

### BUG-004 ｜ MySQL 保留字 `year_month` 导致统计 SQL 语法错误
- **阶段**：历史阶段；该 SQL 口径保留至今。
- **现象**：统计接口使用 `DATE_FORMAT(t.txn_date, '%Y-%m') AS year_month` 作为月份别名，MySQL 报 1064 语法错误；直接执行 `SELECT year_month FROM budgets` 也会报错。
- **根因**：`YEAR_MONTH` 是 MySQL 保留关键字（间隔单位），用作未加反引号的列名 / 别名时被解析成关键字，而不是标识符。
- **解决**：柱状图 SQL 的别名改为 `ym_label`，结果映射键同步修改；`budgets` 表的 `year_month` 列在原生 SQL、`schema.sql` 中统一加反引号 `` `year_month` ``；ORM 查询由 SQLAlchemy 自动加引号，不受影响。
- **预防**：原生 SQL 中避免用保留字做别名；必须使用时加反引号；每次改 SQL 都在真实 MySQL 上跑接口验证，而不是只看 ORM 层。
- **结论**：已修复；本次重构后的 `app/services.py::build_stats` 仍使用 `ym_label`，真实 MySQL 测试库已验证通过。

### BUG-005 ｜ SPA 静态资源 MIME 错误，模块脚本不执行、页面异常
- **阶段**：历史 Vue SPA 阶段；旧 `frontend/` 与自定义 `/assets` 路由已在本次重构中删除。
- **现象**：用 Flask 直接托管已构建的 SPA 时，`/` 能返回 `index.html`，但页面空白 / 异常；浏览器控制台提示 `<script type="module">` 的 MIME 类型为 `text/plain`，模块脚本被拒绝执行。
- **根因**：静态资源路由对打包后的 `.js` / `.css` 未返回正确的 `Content-Type`（Windows 注册表 / 默认猜测把 `.js` 映射为 `text/plain`）；同时异常处理中漏引入 `request`，错误分支无法工作。
- **解决**：历史阶段在 `app/__init__.py` 中新增 `/assets/<path:filename>` 路由，按扩展名用 `send_file(path, mimetype=...)` 显式返回 `application/javascript`、`text/css` 等；补齐 `from flask import request`；保留 history 模式下非 `/api` 路径回退到 `index.html` 的 SPA 路由处理。
- **预防**：部署后必须检查静态资源的 `Content-Type`；修改后端后同时用 `curl` / `Invoke-WebRequest` 与真实浏览器验证。
- **结论**：历史阶段已修复；本次 Jinja2 重构使用 Flask 默认静态路由时又出现同类问题，已作为 **BUG-012** 重新修复并验证。

### BUG-006 ｜ pip 安装长时间卡住并留下临时目录残留
- **阶段**：初版环境搭建（历史）。
- **现象**：依赖安装阶段命令长时间无输出；随后发现工作区根目录下生成 20 个 `pip-*` 临时目录（约 8.37 MB），内含若干 wheel 文件；界面看起来像“安装未完成”。
- **根因**：pip 在下载 / 解包后因环境临时目录权限与输出卡顿未正常收尾；实际依赖已写入 `.venv`，但残留在工作区根目录的临时目录未被自动清理。
- **解决**：确认没有存活的 pip 进程；直接查询 `.venv` 的 `pip list`，核对 Flask、Flask-SQLAlchemy、SQLAlchemy、PyMySQL、cryptography、python-dotenv、pytest 等版本均已安装，随后直接用 venv 运行测试；最终收尾时逐个确认 20 个目录均为 pip 缓存后删除，并复查根目录无 `pip-*` 残留。
- **预防**：依赖状态以 `pip list` 与可执行验证为准，不凭安装日志判断；不在工作区根目录执行会被临时目录污染的安装命令；收尾核对根目录与进程。
- **结论**：已清理并从 venv 实测验证；`requirements.txt` 版本与 venv 一致（本次已移除 JWT / CORS 相关包）。

### BUG-007 ｜ 统计接口曾用 ORM 取数在 Python 聚合，不符合服务端聚合要求
- **阶段**：历史阶段；修复后的 SQL 聚合口径保留至今。
- **现象**：复核统计实现时发现，最初 `/api/stats` 是把账单全部取到 Python 再按月份 / 分类累加，数据量大时内存与网络开销高，也不符合“用 SQL 聚合统计”的课程要求。
- **根因**：先实现功能、后补性能与规范要求；ORM 写法顺手但把聚合放在了应用层。
- **解决**：改为 SQLAlchemy `text()` 原生 SQL，在数据库内完成 `SUM(...)` + `GROUP BY`：饼图按分类分组、柱状图按月份与类型分组、折线按日分组、汇总用 `SUM(CASE WHEN ...)` 一次算出收入与支出；Python 只负责“近 6 个月补零、当月每日补零”。历史阶段提交 `41efc40`，并在真实 MySQL 上核对：2026-12 饼图合计 870.05 = `summary.expense`，柱图 6 个月，折线 31 天合计 870.05。
- **预防**：统计口径由 SQL 负责、展示补零由应用负责，边界写进设计文档；每次改 SQL 都用真实数据做“合计对账”。
- **结论**：已修复并验证；本次重构把该逻辑迁入 `app/services.py::build_stats`，真实 MySQL 8.0.42 测试库再次验证通过（见 BUG-012 后的最终状态）。

### BUG-008 ｜ `schema.sql` 的 `budgets` 建表失败，ORM 模型缺少索引 / 检查约束 / 级联
- **阶段**：历史收尾阶段；修复保留至今。
- **现象**：直接执行 `database/schema.sql` 时，`CREATE TABLE budgets (... year_month CHAR(7) ...)` 报 1064 语法错误；对比实际库发现 `seed.py` 用 `db.create_all()` 建表，而模型未声明 `schema.sql` 中的三个组合索引、金额 CHECK 约束与用户外键 `ON DELETE CASCADE`，导致“设计 DDL”与“实际库结构”不一致。
- **根因**：`year_month` 未加反引号；“先写 schema.sql、后用 ORM 建表”时只维护了一处；`amount` 的 CHECK 约束在模型里缺失，外键未写 `ondelete='CASCADE'`。
- **解决**：`schema.sql` 中改为 `` `year_month` `` 并为两个 CHECK 命名（`chk_tx_amount`、`chk_budget_amount`）；`app/models.py` 的 `Transaction`、`Budget` 补上 `CheckConstraint`，`Transaction` 补上 `ix_user_date`、`ix_user_type_date`、`ix_user_cat` 三个索引，三个 `user_id` 外键补 `ondelete='CASCADE'`；重新执行 `seed.py` 重建演示库（随机种子固定，数据与重建前逐项一致）。在 `sk3017_ledger_test` 上完整执行修正后的 `schema.sql`：四张表、索引、外键、CHECK 全部创建成功，插入负金额 / 负预算均被数据库拒绝；验证后已清理测试库表。
- **预防**：DDL 与 ORM 模型同步维护；每次修改模型后用真实 MySQL 重建并核对 `SHOW CREATE TABLE`；收尾阶段把“从未执行的脚本”也纳入验证范围。
- **结论**：已修复；本次重构未改四张表结构与约束。

### BUG-009 ｜ 请求不存在的 `/assets/*` 返回 500，自定义静态路由缺少路径边界校验
- **阶段**：历史 Vue SPA 阶段；旧 `/assets` 自定义路由已随前端删除。
- **现象**：最终 HTTP 冒烟时 `GET /assets/nope.js` 返回 500；同时自定义 `send_file(os.path.join(..., filename))` 未校验路径是否越出资源目录。
- **根因**：`send_file` 直接打开不存在 / 目录外路径抛异常，被兜底 500 handler 捕获；路由只按扩展名决定 MIME，没有先做存在性与规范化路径检查。
- **解决**：历史阶段 `assets()` 先对目标路径 `realpath`，用 `os.path.commonpath([assets_dir, path]) == assets_dir` 限制在 `frontend/dist/assets` 内，并用 `os.path.isfile` 判断存在性；不满足时返回 404 JSON；正常 JS / CSS 仍按扩展名 `send_file(..., mimetype=...)`。
- **预防**：任何拼接用户输入的 `send_file` 都先做规范化与目录包含校验；把不存在资源、越界路径加入冒烟用例。
- **结论**：历史阶段已修复；本次使用 Flask 默认静态路由与 `app/static`，不再托管 `frontend/dist`。

### BUG-010 ｜ 退出后按浏览器返回键，受保护页面从往返缓存恢复，未重新触发路由守卫
- **阶段**：历史 Vue SPA 阶段；前端路由守卫已随 SPA 删除，但同类风险在服务端渲染页面仍存在，已作为 BUG-013 主动加固。
- **现象**：真实 Edge 无头浏览器交互验证中，先访问 `/categories`，再整页导航到 `/records`，点击“退出”后 `router.replace('/login')` 回到登录页，存储与 Cookie 均已清空；随后执行 `history.back()`，地址栏回到 `/categories`，页面仍显示退出前的受保护内容，没有按预期被路由守卫重定向到 `/login`。
- **根因**：跨文档后退命中了 Chromium 的往返缓存（bfcache），浏览器直接恢复旧的页面文档与 Vue 内存状态，没有重新执行应用启动与 `beforeEach` 守卫；单页应用内部的后退守卫无法覆盖这种整页缓存恢复路径。
- **解决**：历史阶段在 `frontend/src/router/index.js` 中为 `window` 增加 `pageshow` 监听：当 `r.currentRoute.value.meta.auth` 为真且 `getToken()` 为空时立即 `r.replace('/login')`；复测退出 → 返回键最终地址为 `/login`，直接请求 `/api/records` 返回 401。
- **预防**：退出登录验证要同时覆盖前端路由守卫、API 401 拦截、浏览器前进 / 后退与 bfcache；涉及登录态的全局副作用要监听 `pageshow`。
- **结论**：历史阶段已修复；当前 Jinja2 版本用服务端 `Cache-Control: no-store` + 原生 JS `pageshow` reload 处理（BUG-013），Chrome 复测通过。

### BUG-011 ｜ CSV 导出使用 blob 响应时，错误 JSON 与文件名响应头读取问题
- **阶段**：历史 Vue SPA 阶段；当前 CSV 改为普通 GET 链接下载，不再使用 Axios blob。
- **现象**：联调 CSV 导出时发现：① `http.js` 的响应拦截器默认把 `response.data` 解包返回，导出请求需要读取 `Content-Disposition` 文件名却拿不到响应头；② 当导出请求失败（如 400 / 401）且 `responseType:'blob'` 时，后端返回的 `{"code":400,"msg":"筛选参数不合法"}` 被包在 Blob 里，拦截器直接把 Blob 抛给页面，`e.msg` 为空，用户只能看到通用失败提示。
- **根因**：统一拦截器按普通 JSON 响应设计，未考虑二进制响应与响应头；浏览器在 `responseType:'blob'` 下不会自动解析 JSON 错误体。
- **解决**：历史阶段 `http.js` 成功拦截器支持 `rawResponse: true` 返回完整 Axios 响应，导出请求据此读取 `content-disposition`；错误拦截器若发现 Blob 先 `await payload.text()` 再 `JSON.parse`；`RecordsView.exportCsv()` 优先解析响应头文件名，缺失时按 `ledger_<月份或all>_<YYYYMMDD>.csv` 生成，下载后释放 ObjectURL。
- **预防**：带 `responseType` 的请求要单独核对成功与失败链路；拦截器改动后用真实浏览器点击导出并检查下载 Blob 的 BOM、表头与行数。
- **结论**：历史阶段已修复；本次重构后导出由 Jinja2 页面中的普通 `<a>` GET 链接直接触发浏览器下载，服务端仍返回 UTF-8 BOM、标准 CSV 与 `Content-Disposition`，由 pytest 6 组导出场景覆盖。

---

## 二、Jinja2 重构阶段问题（BUG-012～BUG-014，本次 2026-12-27）

### BUG-012 ｜ Windows 下 Flask 默认静态路由把 `.js` 返回为 `text/plain`，ECharts 与页面脚本不执行
- **阶段**：Jinja2 服务端渲染重构，真实 Chrome 验收。
- **现象**：使用真实 Chrome 打开 `/stats` 后，等待 `#pie-chart canvas` 超时（30 秒），页面看不到三张统计图；检查静态资源响应头发现：
  - `/static/vendor/echarts.min.js` → `200 text/plain; charset=utf-8`（1,034,102 字节）
  - `/static/js/stats.js` → `200 text/plain; charset=utf-8`
  - `/static/js/app.js` → `200 text/plain; charset=utf-8`
  - `/static/css/main.css` → `200 text/css; charset=utf-8`
  - `node --check app/static/js/app.js` 与 `node --check app/static/js/stats.js` 语法检查均通过，说明不是 JS 语法错误。
- **根因**：Windows 注册表 / 系统默认 MIME 映射把 `.js` 识别为 `text/plain`，Flask 默认静态路由沿用系统 `mimetypes` 猜测；同时应用为安全设置了 `X-Content-Type-Options: nosniff`，浏览器严格按响应头执行，拒绝把 `text/plain` 当作脚本执行。因此 ECharts 未加载、`stats.js` 未初始化，`app.js` 的方向键 / 分类联动 / 确认弹窗也未生效。这与历史 BUG-005 同类，但发生在 Jinja2 版本的 Flask 默认静态路由。
- **解决**：在 `app/__init__.py` 启动时显式校正常见静态资源 MIME：
  ```python
  import mimetypes
  mimetypes.add_type('application/javascript', '.js')
  mimetypes.add_type('application/javascript', '.mjs')
  mimetypes.add_type('text/css', '.css')
  mimetypes.add_type('image/svg+xml', '.svg')
  mimetypes.add_type('application/json', '.json')
  ```
  重启应用后重新请求静态资源，JS 均为 `application/javascript; charset=utf-8`，CSS 为 `text/css; charset=utf-8`；真实 Chrome 中三张 ECharts canvas 正常出现，`getOption()` 标题、系列数与数据点数断言通过，方向键、分类联动、删除确认等交互也通过。
- **预防**：把“静态资源 `Content-Type`”纳入每次部署 / 重构后的冒烟清单；在 Windows 上不依赖注册表 MIME 猜测，关键资源类型显式注册；保留 `nosniff` 安全头，不通过关闭安全头掩盖问题。
- **结论**：已修复并通过真实 Chrome 验收（`BROWSER_VERIFY_OK`）。

### BUG-013 ｜ 服务端渲染页面退出后，浏览器返回键可能从 bfcache 恢复旧账目页面（风险排查与加固）
- **阶段**：Jinja2 重构，验收前的主动排查。
- **现象 / 风险**：旧版 BUG-010 是 Vue 路由守卫在 bfcache 恢复时不执行；改为服务端渲染后，账目 HTML 已经包含真实数据，如果浏览器从往返缓存恢复退出前的页面，用户即使 Session 已被服务端清空，仍可能在屏幕上看到旧账目内容。本次在编写浏览器验收脚本时主动把“退出 → `history.back()`”列为必测项，而不是等出现事故。
- **根因**：Jinja2 页面是完整 HTML，没有前端路由守卫可拦截 bfcache 恢复；仅清 Cookie 不能阻止浏览器直接展示缓存快照。
- **解决**：
  1. 在 `app/__init__.py` 的 `after_request` 中，对 `text/html` 响应设置 `Cache-Control: no-store`，降低页面被缓存 / 恢复的可能；
  2. 在 `app/static/js/app.js` 中监听 `pageshow`：当 `event.persisted` 为真（从 bfcache 恢复）时执行 `window.location.reload()`，让浏览器重新请求服务端，由服务端按当前 Session 决定渲染还是重定向 `/login`；
  3. 在真实 Chrome 验收中，退出登录后执行 `page.go_back()`，最终 URL 仍为 `/login`，页面文本不含“账单明细”，确认未恢复受保护页面。
- **预防**：认证后 HTML 默认 `no-store`；任何认证方式调整都重新验证“退出 + 返回键”；如未来引入更复杂的前端局部渲染，再同步检查 bfcache 行为。
- **结论**：已加固并通过真实浏览器验证；不是等用户报告后才补的修复，而是验收时主动发现并消除的风险。

### BUG-014 ｜ Windows 沙箱环境下 pytest 临时目录 / 缓存目录权限失败（环境事项，非业务缺陷）
- **阶段**：Jinja2 重构，首次运行重写后的测试套件。
- **现象**：运行 pytest 时，60 余个使用 `tmp_path` 的用例在 setup 阶段报 `PermissionError: [WinError 5] ... pytest-of-...`，指向系统临时目录下的 pytest 目录；随后使用项目内 `--basetemp=tmp\pytest` 也报扫描 `tmp\pytest` 权限不足；pytest cacheprovider 在项目根生成的 `pytest-cache-files-*` 目录同样无法读取 / 删除。测试断言本身尚未执行，因此不是业务代码失败。
- **根因**：当前 Windows 会话的沙箱 / 临时目录文件权限限制，使 pytest 默认的 `tmp_path` 与缓存目录无法被正常扫描 / 清理；与 Flask、SQLAlchemy 或业务代码无关。
- **解决**：
  1. 把 `tests/conftest.py` 的 `app` fixture 改为每个用例一个独立的**内存 SQLite** 数据库（`sqlite:///:memory:`），不依赖 `tmp_path`，也不读写 MySQL；测试隔离性不变；
  2. 运行测试时加 `-p no:cacheprovider`，避免在受限环境写 pytest 缓存；README 的测试命令补充说明；
  3. 清理残留的 `pytest-cache-files-*` 与 `tmp` 目录后，使用 `.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider` 实跑得到 **65 passed, 236 warnings in 11.12s**；
  4. 在普通不受限环境，直接 `pytest -q` 即可；如需在受限环境保留临时文件，可用 `--basetemp` 指向有权限的项目内目录。
- **预防**：受限环境优先选择无文件依赖的测试夹具；不要把环境权限错误误判为业务失败；最终以真实断言输出与真实 MySQL 验证为准。
- **结论**：环境限制已绕过，测试真实通过；该事项不改变应用代码与业务行为。

---

## 三、复盘小结

| 类别 | 编号 | 共同教训 |
| --- | --- | --- |
| 目录与权限 | BUG-001、BUG-003、BUG-006、BUG-014 | 多代理 / Windows / 沙箱环境下，先约定可写边界与临时目录；以 `git status`、`pip list`、真实测试输出为准；环境权限问题与业务缺陷要分开记录。 |
| 脚本与语法 | BUG-002、BUG-004、BUG-008 | 文本写入要避免转义污染；MySQL 保留字要加反引号；写过的脚本（含 seed、schema）必须实际执行一遍。 |
| 接口与静态资源 | BUG-005、BUG-009、BUG-012 | 静态资源不仅要 200，还要检查 `Content-Type`；`nosniff` 下 Windows 的 `.js` MIME 猜测必须显式校正；路径边界与不存在资源也要覆盖。 |
| 数据聚合 | BUG-007 | 统计聚合在数据库端完成，Python 只补零；用真实 MySQL 对账汇总与图表合计，SQLite 测试通过不等于 MySQL 方言已验证。 |
| 认证与浏览器行为 | BUG-010、BUG-013 | 退出登录要验证“清 Session + 返回键”；历史 Vue 用路由守卫 + `pageshow`，当前 Jinja2 用 `no-store` + `pageshow` reload；真实浏览器验收不可省。 |
| 前端数据传递 | BUG-011 | 历史 Axios blob 场景需处理错误体与响应头；当前改为服务端 GET 下载后，仍要验证 BOM、转义、文件名与越权分类 404。 |
| 流程改进 | 全部 | ① 小步提交、每次修复可回溯；② 修复后用真实 MySQL / HTTP / 浏览器复核；③ 交付前做“文档—代码—数据库—截图”四方一致性检查；④ 提示词、原话与整理稿分开标注，避免文档失真。 |

## 四、最终状态与复验方式

- **历史阶段状态**：BUG-001～BUG-011 均已在当时修复或随架构调整移除；当时最终回归为 36 passed（Vue SPA 阶段），该数字不再代表当前项目。
- **当前最终状态（2026-12-27 Jinja2 重构后）**：BUG-012 已修复并通过真实 Chrome 验证；BUG-013 已加固并通过退出后返回键验证；BUG-014 已作为环境事项绕过。最终回归：
  - `pytest tests -q -p no:cacheprovider` → **65 passed, 236 warnings in 11.12s**（警告为 Python 3.14 + SQLite 日期适配器弃用提示，不影响通过）；
  - 真实 MySQL 8.0.42 测试库 `sk3017_ledger_test`：临时用户验证 15 个默认分类、5 笔账单汇总收入 5000.50 / 支出 32.30 / 结余 4968.20、预算 100.00 / 使用率 32.30% / normal、饼图合计 32.30、近 6 月柱图、31 天折线、收入口径工资 4200.50 + 奖金 800.00、分页查询均正确；清理后测试库用户数为 0，未改动演示库 `sk3017_ledger`；
  - 真实 Chrome（无头）+ 临时 Playwright：`BROWSER_VERIFY_OK`，验证登录错误提示、演示账号登录、账单分页 72 条、三张 ECharts 真实 canvas 与 option、收入口径切换、预算 72% / 86% 页面、分类新增删除、账单新增 / 编辑 / 删除、金额方向键 23.58 → 24.58 / 22.58、预算方向键 500.50 → 501.50 与清零、退出后返回键仍在 `/login`、390px 四个页面无横向溢出；重新生成 8 张 1440px 截图。
- **已移除的旧验证方式**：`npm run build`、`frontend/dist` 静态托管、JWT / API 冒烟与 `tests/test_api.py` 不再适用；当前只需 Flask 单服务 + Python 依赖。
- **复验方式**：
  1. 后端测试：`.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider`（受限环境）；普通环境可 `.\.venv\Scripts\python.exe -m pytest -q`。
  2. 本地运行：配置 `.env`（`DATABASE_URL` 指向 MySQL）后 `.\.venv\Scripts\python.exe run.py`，浏览器访问 `http://127.0.0.1:5000`。
  3. 真实 MySQL 验证：使用 `DATABASE_URL=mysql+pymysql://.../sk3017_ledger_test?charset=utf8mb4`，创建临时用户、写入账单 / 预算，调用 `app.services` 对账后按“账单 → 预算 → 分类 → 用户”顺序清理，避免误伤演示库。
  4. 真实浏览器验证：Chrome 登录 `demo / demo123456`，依次检查 `/records`、`/stats`（含收入口径）、`/budget`（含上月预警）、`/categories`、`/records/new`，并验证退出后返回键与 390px 宽度；本次临时验收脚本与截图生成工具在验收后已从 `tmp/` 清理，未纳入运行时依赖。
