import request from './request'

// 用户登录
export function login(username, password) {
  return request.post('/auth/login', { username, password })
}

// 用户注册
export function register(userData) {
  return request.post('/auth/register', userData)
}

// 获取当前用户信息
export function getCurrentUser() {
  return request.get('/auth/me')
}

// 刷新 Token
export function refreshToken() {
  return request.post('/auth/refresh')
}

// 登出
export function logout() {
  return request.post('/auth/logout')
}
