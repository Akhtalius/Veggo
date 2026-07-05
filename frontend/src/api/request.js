import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 60000,
})

let isRefreshing = false
let failedQueue = []

function processQueue(error, token = null) {
  failedQueue.forEach(({ resolve, reject }) => {
    if (error) {
      reject(error)
    } else {
      resolve(token)
    }
  })
  failedQueue = []
}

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

// 响应拦截：统一错误处理 + JWT 过期刷新 + 网络重试
request.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    const status = error.response?.status
    const requestUrl = error.config?.url || ''
    const message = error.response?.data?.detail || error.message || '请求失败'

    // 网络错误自动重试一次
    if (!error.response && !error.config._retry) {
      error.config._retry = true
      return request(error.config)
    }

    if (status === 401) {
      const isAuthEndpoint = ['/users/login/', '/users/register/', '/users/sms/'].some(
        (path) => requestUrl.includes(path),
      )
      if (isAuthEndpoint) {
        ElMessage.error(message)
      } else {
        const refreshToken = localStorage.getItem('refresh_token')
        if (refreshToken && !error.config._retryRefresh) {
          if (!isRefreshing) {
            isRefreshing = true
            try {
              const { data } = await axios.post(
                `${request.defaults.baseURL}/users/token/refresh/`,
                { refresh: refreshToken },
              )
              localStorage.setItem('token', data.access)
              isRefreshing = false
              processQueue(null, data.access)
              error.config.headers.Authorization = `Bearer ${data.access}`
              error.config._retryRefresh = true
              return request(error.config)
            } catch (refreshError) {
              isRefreshing = false
              processQueue(refreshError, null)
              localStorage.removeItem('token')
              localStorage.removeItem('refresh_token')
              ElMessage.error('登录已过期，请重新登录')
              setTimeout(() => (window.location.href = '/login'), 800)
              return Promise.reject(refreshError)
            }
          } else {
            return new Promise((resolve, reject) => {
              failedQueue.push({ resolve, reject })
            }).then((token) => {
              error.config.headers.Authorization = `Bearer ${token}`
              error.config._retryRefresh = true
              return request(error.config)
            })
          }
        } else {
          localStorage.removeItem('token')
          localStorage.removeItem('refresh_token')
          ElMessage.error('登录已过期，请重新登录')
          setTimeout(() => (window.location.href = '/login'), 800)
        }
      }
    } else {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  },
)

export default request
