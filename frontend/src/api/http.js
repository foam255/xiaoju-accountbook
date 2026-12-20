import axios from "axios";
import { getToken, endSession } from "../stores/auth";

const http = axios.create({ baseURL: "/api", timeout: 10000 });

http.interceptors.request.use(config => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

http.interceptors.response.use(
  response => {
    // 默认解包为 response.data；导出 CSV 等需要读取响应头的请求可传 rawResponse: true 拿完整响应
    if (response.config?.rawResponse) return response;
    return response.data;
  },
  async error => {
    const status = error.response?.status;
    const url = error.config?.url || "";
    // 登录接口自身的 401 表示账号或密码错误，交给登录页展示，不当作会话失效处理
    if (status === 401 && !url.includes("/auth/login")) {
      endSession();
      if (location.pathname !== "/login" && location.pathname !== "/register") location.replace("/login");
    }
    let payload = error.response?.data;
    // responseType 为 blob 时，后端返回的 JSON 错误也被包在 Blob 里，这里解析回统一结构
    if (payload instanceof Blob) {
      try {
        payload = JSON.parse(await payload.text());
      } catch {
        payload = null;
      }
    }
    return Promise.reject(payload || { msg: "网络连接失败，请稍后重试" });
  }
);

export default http;
