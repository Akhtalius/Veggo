import axios from 'axios'
import { ElMessage } from 'element-plus'

// 后端 API 基础地址，通过 Vite 环境变量注入
const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 15000,
})

// 请求拦截：自动携带 JWT
request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

// 响应拦截：统一错误处理 + JWT 过期引导
request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const requestUrl = error.config?.url || ''
    const message = error.response?.data?.detail || error.message || '请求失败'

    if (status === 401) {
      // 登录/注册/验证码接口的 401 是凭证错误，不是 JWT 过期
      const isAuthEndpoint = ['/users/login/', '/users/register/', '/users/sms/'].some(
        (path) => requestUrl.includes(path),
      )
      if (isAuthEndpoint) {
        // 仅提示错误，不清理 token、不跳转
        ElMessage.error(message)
      } else {
        // JWT 过期或无效：清理登录态，引导重新登录
        localStorage.removeItem('token')
        ElMessage.error('登录已过期，请重新登录')
        setTimeout(() => (window.location.href = '/login'), 800)
      }
    } else {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  },
)

export default request
