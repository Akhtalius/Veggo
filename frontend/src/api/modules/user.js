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

// 上传用户头像
export function updateAvatar(file) {
  const formData = new FormData()
  formData.append('avatar', file)
  return request.post('/users/me/avatar/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// 发送短信验证码
export function sendSmsCode(phone) {
  return request.post('/users/sms/send/', { phone })
}

// 验证码注册（手机号+验证码+密码，注册即设密码）
export function smsRegister(data) {
  return request.post('/users/sms/register/', data)
}

// 验证码登录
export function smsLogin(data) {
  return request.post('/users/sms/login/', data)
}

// 绑定手机号
export function bindPhone(data) {
  return request.post('/users/me/bind-phone/', data)
}

// QQ OAuth 授权跳转 URL
export function getQQAuthorizeUrl() {
  return request.get('/users/qq/authorize/')
}

// QQ OAuth 回调
export function qqCallback(code) {
  return request.get('/users/qq/callback/', { params: { code } })
}
