import axios from "axios";
const http = axios.create({ baseURL: "/api", timeout: 10000 });
http.interceptors.request.use(config => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
http.interceptors.response.use(response => response.data, error => {
  if (error.response?.status === 401) {
    localStorage.removeItem("token"); localStorage.removeItem("user");
    if (location.pathname !== "/login") location.href = "/login";
  }
  return Promise.reject(error.response?.data || { msg: "网络连接失败，请稍后重试" });
});
export default http;
