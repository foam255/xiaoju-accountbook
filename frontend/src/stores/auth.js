/**
 * 轻量认证会话工具（不引入额外状态库）。
 * 负责 token/user 的读写、退出时清理 localStorage / sessionStorage 以及所有浏览器 Cookie。
 */
const AUTH_KEYS = ['token', 'user', 'access_token', 'refresh_token', 'username'];

export function getToken() {
  try {
    return localStorage.getItem('token') || sessionStorage.getItem('token') || '';
  } catch {
    return '';
  }
}

export function readUser() {
  for (const storage of [localStorage, sessionStorage]) {
    try {
      const raw = storage.getItem('user');
      if (raw) return JSON.parse(raw);
    } catch {
      /* 忽略损坏的缓存，继续尝试下一个存储 */
    }
  }
  return null;
}

export function saveUser(user) {
  try {
    localStorage.setItem('user', JSON.stringify(user));
  } catch {
    /* 存储不可用时忽略，仅影响顶部用户名展示 */
  }
}

export function saveSession(token, user) {
  try {
    localStorage.setItem('token', token);
  } catch {
    /* 忽略 */
  }
  try {
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('user');
  } catch {
    /* 忽略 */
  }
  saveUser(user);
}

export function clearAuthStorage() {
  for (const storage of [localStorage, sessionStorage]) {
    for (const key of AUTH_KEYS) {
      try {
        storage.removeItem(key);
      } catch {
        /* 忽略 */
      }
    }
  }
}

/**
 * 清除当前页面可读的所有 Cookie。
 * 对每个 Cookie 名同时尝试根路径、当前路径各级以及当前域名/父域，尽量覆盖不同作用域的写入方式；
 * HttpOnly Cookie 由后端 /api/auth/logout 返回的过期 Set-Cookie 头清除。
 */
export function clearAllCookies() {
  if (typeof document === 'undefined' || !document.cookie) return;
  const names = document.cookie
    .split(';')
    .map((item) => item.split('=')[0].trim())
    .filter(Boolean);
  if (!names.length) return;

  const paths = ['/'];
  const segments = location.pathname.split('/').filter(Boolean);
  for (let i = 1; i <= segments.length; i += 1) {
    const p = '/' + segments.slice(0, i).join('/');
    if (!paths.includes(p)) paths.push(p);
  }

  const host = location.hostname;
  const domains = [undefined, host];
  if (host && !/^\d+(\.\d+)*$/.test(host) && host.includes('.')) {
    const parts = host.split('.');
    for (let i = 1; i < parts.length - 1; i += 1) {
      domains.push('.' + parts.slice(i).join('.'));
    }
  }

  for (const name of names) {
    for (const path of paths) {
      for (const domain of domains) {
        document.cookie =
          `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; path=${path}` +
          (domain ? `; domain=${domain}` : '');
      }
    }
  }
}

/** 退出登录 / 401 时统一调用：清除认证存储与全部 Cookie */
export function endSession() {
  clearAuthStorage();
  clearAllCookies();
}
