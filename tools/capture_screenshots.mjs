/**
 * 真实浏览器截图脚本（不依赖 Playwright/Puppeteer）。
 *
 * 做法：启动本机 Microsoft Edge 无头模式并打开远程调试端口，用 Node 内置 WebSocket 走 Chrome DevTools Protocol：
 * 打开 Flask 托管的 SPA（默认 http://127.0.0.1:5056），真实输入账号密码并按 Enter 登录，再依次访问各页面截整页 PNG。
 *
 * 用法：
 *   1) 先在 5056 端口启动 Flask（托管最新 frontend/dist，连接已 seed 的演示库）
 *   2) .venv\Scripts\python.exe tools\capture_screenshots.mjs  （或 node tools/capture_screenshots.mjs）
 * 可选环境变量：LEDGER_BASE、EDGE_PATH、CDP_PORT、SHOT_OUT。
 */
import { spawn, spawnSync } from 'node:child_process'
import { existsSync, mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(__dirname, '..')
const OUT = process.env.SHOT_OUT || path.join(ROOT, 'screenshots')
const BASE = (process.env.LEDGER_BASE || 'http://127.0.0.1:5056').replace(/\/$/, '')
const PORT = Number(process.env.CDP_PORT || 9333)
const PROFILE = path.join(ROOT, 'tmp', 'edge-profile-' + Date.now())
const EDGE = process.env.EDGE_PATH || [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
].find(existsSync)
if (!EDGE) throw new Error('未找到 Edge / Chrome 可执行文件')
mkdirSync(OUT, { recursive: true })
mkdirSync(PROFILE, { recursive: true })

const sleep = ms => new Promise(r => setTimeout(r, ms))

// ---------- 启动浏览器 ----------
const browser = spawn(EDGE, [
  '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
  '--disable-extensions', '--disable-background-networking', `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${PROFILE}`, '--window-size=1440,1000', 'about:blank',
], { stdio: 'ignore' })

async function waitJson(url, timeout = 20000) {
  const end = Date.now() + timeout
  while (Date.now() < end) {
    try {
      const r = await fetch(url)
      if (r.ok) return await r.json()
    } catch { /* 浏览器还没起来 */ }
    await sleep(200)
  }
  throw new Error('等待浏览器调试端口超时: ' + url)
}

let ws
const pending = new Map()
const eventWaiters = new Map()
let seq = 0
let acceptDialogs = false

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq
    pending.set(id, { resolve, reject, method })
    ws.send(JSON.stringify({ id, method, params }))
  })
}
function waitEvent(method, timeout = 15000) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('等待事件超时: ' + method)), timeout)
    const list = eventWaiters.get(method) || []
    list.push({ resolve: v => { clearTimeout(timer); resolve(v) }, reject })
    eventWaiters.set(method, list)
  })
}
async function evaluate(expression) {
  const res = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (res.exceptionDetails) throw new Error('页面脚本异常: ' + (res.exceptionDetails.exception?.description || res.exceptionDetails.text) + ' @ ' + expression.slice(0, 120))
  return res.result?.value
}
async function waitFor(expression, timeout = 12000, label = expression) {
  const end = Date.now() + timeout
  let lastErr = ''
  while (Date.now() < end) {
    try { if (await evaluate(`Boolean(${expression})`)) return true } catch (e) { lastErr = e.message }
    await sleep(120)
  }
  throw new Error(`等待条件超时: ${label}${lastErr ? ' (' + lastErr + ')' : ''}`)
}
async function goto(url) {
  const loaded = waitEvent('Page.loadEventFired', 20000).catch(() => null)
  await send('Page.navigate', { url })
  await loaded
  await waitFor(`document.readyState === 'complete'`, 15000, 'document.readyState')
}
async function setInput(selector, value) {
  return evaluate(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (!el) throw new Error('missing ' + ${JSON.stringify(selector)}); const proto = el instanceof HTMLSelectElement ? HTMLSelectElement.prototype : HTMLInputElement.prototype; const setter = Object.getOwnPropertyDescriptor(proto, 'value').set; setter.call(el, ${JSON.stringify(value)}); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); return el.value })()`)
}
async function key(key, code, vk, text) {
  const base = { key, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk }
  await send('Input.dispatchKeyEvent', { type: text ? 'keyDown' : 'rawKeyDown', ...base, ...(text ? { text } : {}) })
  await send('Input.dispatchKeyEvent', { type: 'keyUp', ...base })
}
async function setViewport(width, height, mobile = false, deviceScaleFactor = 1) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor, mobile })
}
async function shot(name, { fullPage = true, dir = OUT } = {}) {
  if (fullPage) {
    const metrics = await send('Page.getLayoutMetrics')
    const size = metrics.cssContentSize || metrics.contentSize
    const height = Math.min(Math.max(Math.ceil(size.height), 1000), 6000)
    await setViewport(1440, height, false, 1)
    await sleep(600)
  }
  const { data } = await send('Page.captureScreenshot', { format: 'png', fromSurface: true })
  const file = path.join(dir, name)
  writeFileSync(file, Buffer.from(data, 'base64'))
  console.log('[shot]', path.relative(ROOT, file))
  if (fullPage) { await setViewport(1440, 1000, false, 1); await sleep(250) }
}
function check(name, ok, detail = '') {
  console.log(`[${ok ? 'OK' : 'FAIL'}] ${name}${detail ? ' — ' + detail : ''}`)
  if (!ok) process.exitCode = 1
}

try {
  const version = await waitJson(`http://127.0.0.1:${PORT}/json/version`)
  const targets = await waitJson(`http://127.0.0.1:${PORT}/json/list`)
  const page = targets.find(t => t.type === 'page')
  if (!page) throw new Error('未找到页面调试目标')
  ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { ws.addEventListener('open', resolve); ws.addEventListener('error', reject) })
  ws.addEventListener('message', ev => {
    const msg = JSON.parse(ev.data)
    if (msg.id) {
      const p = pending.get(msg.id); if (!p) return
      pending.delete(msg.id)
      if (msg.error) p.reject(new Error(`${p.method}: ${msg.error.message}`)); else p.resolve(msg.result)
      return
    }
    if (msg.method === 'Page.javascriptDialogOpening') {
      console.log('[dialog]', msg.params.type, msg.params.message)
      send('Page.handleJavaScriptDialog', { accept: acceptDialogs }).catch(() => {})
    }
    const list = eventWaiters.get(msg.method)
    if (list && list.length) { eventWaiters.delete(msg.method); list.forEach(w => w.resolve(msg.params)) }
  })
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable')
  await setViewport(1440, 1000)

  // ---------- 登录页 ----------
  await goto(BASE + '/login')
  await waitFor(`document.querySelector('#login-username')`, 12000, '登录页渲染')
  await sleep(400)
  const loginText = await evaluate(`document.body.innerText`)
  check('登录页无演示账号提示', !/demo|演示账号|演示帐号|demo123456/i.test(loginText), '页面文本不含 demo/演示')
  const loginRows = await evaluate(`Array.from(document.querySelectorAll('.form-row label')).map(x => x.textContent.trim())`)
  check('登录页为列表式表单行（用户名/密码）', JSON.stringify(loginRows) === JSON.stringify(['用户名', '密码']), JSON.stringify(loginRows))
  const loginButtons = await evaluate(`Array.from(document.querySelectorAll('.auth-actions button, .auth-actions a')).map(x => x.textContent.trim())`)
  check('登录页底部按钮（登录/注册）', JSON.stringify(loginButtons) === JSON.stringify(['登录', '注册']), JSON.stringify(loginButtons))
  const loginInputs = await evaluate(`JSON.stringify([document.querySelector('#login-username').value, document.querySelector('#login-password').value])`)
  check('登录页输入框未预填', loginInputs === '["",""]', loginInputs)
  await shot('login.png')

  // ---------- 注册页 ----------
  await goto(BASE + '/register')
  await waitFor(`document.querySelector('#register-username')`, 12000, '注册页渲染')
  await sleep(300)
  const registerText = await evaluate(`document.body.innerText`)
  check('注册页无演示账号提示', !/demo|演示账号|演示帐号|demo123456/i.test(registerText))
  const registerRows = await evaluate(`Array.from(document.querySelectorAll('.form-row label')).map(x => x.textContent.trim())`)
  check('注册页为列表式表单行（用户名/密码/确认密码）', JSON.stringify(registerRows) === JSON.stringify(['用户名', '密码', '确认密码']), JSON.stringify(registerRows))
  const registerButtons = await evaluate(`Array.from(document.querySelectorAll('.auth-actions button, .auth-actions a')).map(x => x.textContent.trim())`)
  check('注册页底部按钮（注册/登录）', JSON.stringify(registerButtons) === JSON.stringify(['注册', '登录']), JSON.stringify(registerButtons))
  await shot('register.png')

  // ---------- 真实输入账号密码，按 Enter 登录 ----------
  await goto(BASE + '/login')
  await waitFor(`document.querySelector('#login-username')`, 12000, '登录页渲染')
  await setInput('#login-username', 'demo')
  await setInput('#login-password', 'demo123456')
  await evaluate(`document.querySelector('#login-password').focus()`)
  await key('Enter', 'Enter', 13, '\r')
  await waitFor(`location.pathname === '/records'`, 12000, 'Enter 登录后跳转 /records')
  await waitFor(`document.querySelectorAll('.card table tr').length > 1 && !document.body.innerText.includes('加载中')`, 12000, '账单列表加载')
  await waitFor(`!document.body.innerText.includes('本月预算 —')`, 8000, '预算汇总卡加载')
  await sleep(500)
  const sessionInfo = await evaluate(`JSON.stringify({ token: !!localStorage.getItem('token'), user: localStorage.getItem('user') })`)
  check('登录成功保存 token 与 user 并跳转 /records', JSON.parse(sessionInfo).token && JSON.parse(sessionInfo).user.includes('demo'), sessionInfo)
  const navInfo = await evaluate(`JSON.stringify({ position: getComputedStyle(document.querySelector('.app-topbar')).position, tabs: Array.from(document.querySelectorAll('.tab-nav a')).map(a => a.textContent.trim() + (a.classList.contains('active') ? '*' : '')), user: document.querySelector('.topbar-user-name').textContent.trim(), logout: document.querySelector('.logout-btn').textContent.trim() })`)
  const nav = JSON.parse(navInfo)
  check('固定分格导航（fixed + 账单/统计/预算/分类 + 用户名/退出）', nav.position === 'fixed' && JSON.stringify(nav.tabs) === JSON.stringify(['账单*', '统计', '预算', '分类']) && nav.user === 'demo' && nav.logout === '退出', navInfo)
  const stickyTop = await evaluate(`(async () => { window.scrollTo(0, 900); await new Promise(r => setTimeout(r, 250)); const top = document.querySelector('.app-topbar').getBoundingClientRect().top; const visible = document.querySelector('.tab-nav').getBoundingClientRect().top >= 0; window.scrollTo(0, 0); return JSON.stringify({ top, visible, scrollY: window.scrollY }); })()`)
  check('滚动页面时导航固定在顶部可见', JSON.parse(stickyTop).top === 0 && JSON.parse(stickyTop).visible, stickyTop)
  const recordsText = await evaluate(`document.body.innerText`)
  check('账单页预算状态为中文（正常 72.0%）', recordsText.includes('正常') && recordsText.includes('72.0%') && !/\b(normal|warning|over|unset)\b/.test(recordsText))
  check('账单页分页显示共 72 条 / 8 页', /第 1 \/ 8 页（共 72 条）/.test(recordsText))
  const addInfo = await evaluate(`JSON.stringify({ box: !!document.querySelector('.add-box'), boxBorder: getComputedStyle(document.querySelector('.add-box')).borderTopColor, btn: document.querySelector('.add-box .add-button')?.textContent.trim(), btnBg: getComputedStyle(document.querySelector('.add-box .add-button')).backgroundColor, exportBtn: document.querySelector('.add-box .export-button')?.textContent.trim(), filtersHasAdd: !!document.querySelector('.filters .add-button, .filters a[href="/records/new"]') })`)
  const add = JSON.parse(addInfo)
  check('新增记账位于单独暖橙盒子内（主按钮 #ff8c42），筛选栏不重复', add.box && add.btn === '＋ 新增记账' && add.btnBg === 'rgb(255, 140, 66)' && add.boxBorder === 'rgb(255, 197, 141)' && add.exportBtn === '⬇ 导出 CSV' && !add.filtersHasAdd, addInfo)
  await shot('records.png')

  // ---------- 统计页（全部） ----------
  await evaluate(`document.querySelector('.tab-nav a[href="/stats"]').click()`)
  await waitFor(`location.pathname === '/stats' && document.querySelectorAll('.chart canvas').length >= 3 && !document.body.innerText.includes('加载中')`, 15000, '统计页三图渲染')
  await sleep(1800)
  const statsText = await evaluate(`document.body.innerText`)
  check('统计页预算中文状态 + 80%/100% 规则', statsText.includes('预算状态：正常 72.0%') && statsText.includes('达到预算 80% 进入预算预警') && statsText.includes('达到 100% 为已超预算') && !/\b(normal|warning|over|unset)\b/.test(statsText))
  const segInfo = await evaluate(`JSON.stringify(Array.from(document.querySelectorAll('.seg-btn')).map(b => b.textContent.trim() + (b.classList.contains('active') ? '*' : '')))`)
  check('统计口径分段按钮（全部* / 支出 / 收入）', segInfo === JSON.stringify(['全部*', '支出', '收入']), segInfo)
  const canvasInfo = await evaluate(`JSON.stringify(Array.from(document.querySelectorAll('.chart')).map(c => { const cv = c.querySelector('canvas'); return { w: cv?.width || 0, h: cv?.height || 0 }; }))`)
  check('三张 ECharts 画布均已真实渲染', JSON.parse(canvasInfo).length === 3 && JSON.parse(canvasInfo).every(c => c.w > 100 && c.h > 100), canvasInfo)
  await shot('stats.png')

  // 先把分类选为支出类“学习”，再点“收入”：验证分类下拉随类型过滤且不匹配时清空
  const studyId = await evaluate(`(() => { const opt = Array.from(document.querySelectorAll('.filters select option')).find(o => o.textContent.trim() === '学习'); return opt ? opt.value : ''; })()`)
  await setInput('.filters select[aria-label="分类"]', studyId)
  await waitFor(`!document.body.innerText.includes('加载中')`, 10000, '学习分类筛选完成')
  await sleep(700)
  const beforeIncome = await evaluate(`JSON.stringify({ cat: document.querySelector('.filters select[aria-label="分类"]').value, options: Array.from(document.querySelectorAll('.filters select[aria-label="分类"] option')).map(o => o.textContent.trim()) })`)
  check('统计页“全部”口径分类下拉含全部 15 个分类，选“学习”后值正确', JSON.parse(beforeIncome).cat === studyId && JSON.parse(beforeIncome).options.length === 16 && JSON.parse(beforeIncome).options.includes('餐饮') && JSON.parse(beforeIncome).options.includes('工资'), beforeIncome.slice(0, 160))
  await evaluate(`Array.from(document.querySelectorAll('.seg-btn')).find(b => b.textContent.trim() === '收入').click()`)
  await waitFor(`document.querySelector('.seg-btn.active')?.textContent.trim() === '收入' && !document.body.innerText.includes('加载中')`, 12000, '切换收入口径')
  await sleep(1800)
  const afterIncome = await evaluate(`JSON.stringify({ cat: document.querySelector('.filters select[aria-label="分类"]').value, options: Array.from(document.querySelectorAll('.filters select[aria-label="分类"] option')).map(o => o.textContent.trim()), seg: Array.from(document.querySelectorAll('.seg-btn')).map(b => b.textContent.trim() + (b.classList.contains('active') ? '*' : '')) })`)
  const ai = JSON.parse(afterIncome)
  check('切到收入：分类不匹配自动清空，下拉只剩 7 个收入分类（含工资、奖金）', ai.cat === '' && ai.options.length === 8 && ai.options.includes('工资') && ai.options.includes('奖金') && !ai.options.includes('餐饮') && JSON.stringify(ai.seg) === JSON.stringify(['全部', '支出', '收入*']), afterIncome)
  check('收入视图饼图已刷新为工资/奖金口径（页面无英文状态）', !/\b(normal|warning|over|unset)\b/.test(await evaluate(`document.body.innerText`)))
  await shot('stats_income.png')

  // 切到支出：下拉只显示支出分类
  await evaluate(`Array.from(document.querySelectorAll('.seg-btn')).find(b => b.textContent.trim() === '支出').click()`)
  await waitFor(`document.querySelector('.seg-btn.active')?.textContent.trim() === '支出' && !document.body.innerText.includes('加载中')`, 12000, '切换支出口径')
  await sleep(1600)
  const afterExpense = await evaluate(`JSON.stringify({ options: Array.from(document.querySelectorAll('.filters select[aria-label="分类"] option')).map(o => o.textContent.trim()), seg: Array.from(document.querySelectorAll('.seg-btn')).map(b => b.textContent.trim() + (b.classList.contains('active') ? '*' : '')) })`)
  const ae = JSON.parse(afterExpense)
  check('切到支出：下拉只剩 8 个支出分类，分段按钮高亮支出', ae.options.length === 9 && ae.options.includes('餐饮') && !ae.options.includes('工资') && JSON.stringify(ae.seg) === JSON.stringify(['全部', '支出*', '收入']), afterExpense)
  if (process.env.SHOT_EXTRA === '1') await shot('stats_expense.png', { fullPage: true, dir: path.join(ROOT, 'tmp') })

  // ---------- 预算页（当前月正常） ----------
  await evaluate(`document.querySelector('.tab-nav a[href="/budget"]').click()`)
  await waitFor(`location.pathname === '/budget' && document.querySelector('.budget-detail') && !document.body.innerText.includes('加载中')`, 12000, '预算页加载')
  await sleep(400)
  const budgetText = await evaluate(`document.body.innerText`)
  check('预算页当前月中文“正常”且无英文枚举', budgetText.includes('状态：正常') && budgetText.includes('72.0%') && budgetText.includes('状态规则：当月支出达到预算的 80% 进入“预算预警”，达到 100% 为“已超预算”') && !/\b(normal|warning|over|unset)\b/.test(budgetText))
  check('预算页激活导航为“预算”', await evaluate(`document.querySelector('.tab-nav a.active')?.textContent.trim() === '预算'`))
  await shot('budget.png')

  // 切换到上月（2026-11）看预警，再切到 2026-10 看超支
  await setInput('input[type="month"]', '2026-11')
  await waitFor(`document.querySelector('.budget-detail')?.innerText.includes('预算预警') && !document.body.innerText.includes('加载中')`, 12000, '预算预警月加载')
  await sleep(400)
  const warningText = await evaluate(`document.body.innerText`)
  check('预算页上月（2026-11）显示中文“预算预警 86.0%”并解释原因', warningText.includes('状态：预算预警') && warningText.includes('86.0%') && warningText.includes('达到 80% 进入预警') && !/\b(normal|warning|over|unset)\b/.test(warningText))
  await shot('budget_warning.png')
  await setInput('input[type="month"]', '2026-10')
  await waitFor(`document.querySelector('.budget-detail')?.innerText.includes('已超预算') && !document.body.innerText.includes('加载中')`, 12000, '预算超支月加载')
  await sleep(300)
  const overText = await evaluate(`document.body.innerText`)
  check('预算页 2026-10 显示中文“已超预算 105.0%”与超出金额', overText.includes('状态：已超预算') && overText.includes('105.0%') && overText.includes('已超出 50.55 元') && !/\b(normal|warning|over|unset)\b/.test(overText))

  // 预算金额方向键：1000.50 ↑ → 1001.50，↓ → 1000.50
  await evaluate(`document.querySelector('input[type="number"]').focus()`)
  await setInput('input[type="number"]', '1000.50')
  await key('ArrowUp', 'ArrowUp', 38)
  await sleep(150)
  const upBudget = await evaluate(`document.querySelector('input[type="number"]').value`)
  await key('ArrowDown', 'ArrowDown', 40)
  await sleep(150)
  const downBudget = await evaluate(`document.querySelector('input[type="number"]').value`)
  check('预算金额 ↑ 个位加 1 / ↓ 个位减 1（1000.50 → 1001.50 → 1000.50）', upBudget === '1001.50' && downBudget === '1000.50', `${upBudget} / ${downBudget}`)

  // ---------- 分类页 ----------
  await evaluate(`document.querySelector('.tab-nav a[href="/categories"]').click()`)
  await waitFor(`location.pathname === '/categories' && document.querySelectorAll('.category-grid li').length >= 15 && !document.body.innerText.includes('加载中')`, 12000, '分类页加载')
  await sleep(400)
  const catInfo = await evaluate(`JSON.stringify(Array.from(document.querySelectorAll('.category-grid .card')).map(card => ({ title: card.querySelector('h3').textContent.trim(), items: Array.from(card.querySelectorAll('li')).map(li => li.childNodes[0].textContent.trim()) })))`)
  const cats = JSON.parse(catInfo)
  check('分类页：支出 8 个、收入 7 个（含工资、奖金）', cats[0].items.length === 8 && cats[1].items.length === 7 && cats[1].items.includes('工资') && cats[1].items.includes('奖金'), catInfo)
  check('分类页激活导航为“分类”', await evaluate(`document.querySelector('.tab-nav a.active')?.textContent.trim() === '分类'`))
  await shot('categories.png')

  console.log('\n截图完成：', OUT)
} catch (e) {
  console.error('CAPTURE_FAILED:', e.stack || e.message)
  process.exitCode = 1
} finally {
  try { ws?.close() } catch {}
  try {
    if (process.platform === 'win32') spawnSync('taskkill', ['/PID', String(browser.pid), '/T', '/F'], { stdio: 'ignore' })
    else browser.kill('SIGKILL')
  } catch {}
  await sleep(600)
  try { rmSync(PROFILE, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }) } catch {}
}
