import request from '../request'

// 注册
export function registerUser(data) {
  return request.post('/users/register/', data)
}

// 登录
export function loginUser(data) {
  return request.post('/users/login/', data)
}

// 微博 OAuth 授权跳转 URL（由后端返回）
export function getWeiboAuthorizeUrl() {
  return request.get('/users/weibo/authorize/')
}

// 微博 OAuth 回调
export function weiboCallback(code) {
  return request.get('/users/weibo/callback/', { params: { code } })
}

// 获取当前用户信息
export function getCurrentUser() {
  return request.get('/users/me/')
}
