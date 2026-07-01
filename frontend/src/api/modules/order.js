import request from '../request'

// 创建订单（从购物车选中条目）
export function createOrder(data) {
  return request.post('/orders/', data)
}

// 订单列表（支持状态筛选）
export function getOrderList(params) {
  return request.get('/orders/', { params })
}

// 订单详情
export function getOrderDetail(id) {
  return request.get(`/orders/${id}/`)
}

// 取消订单
export function cancelOrder(id) {
  return request.post(`/orders/${id}/cancel/`)
}

// 确认收货
export function confirmOrder(id) {
  return request.post(`/orders/${id}/confirm/`)
}

// 发起支付（返回支付页 URL 或模拟支付结果）
export function payOrder(id) {
  return request.post(`/orders/${id}/pay/`)
}

// 查询支付状态（前端轮询用）
export function queryPayStatus(id) {
  return request.get(`/orders/${id}/query-pay/`)
}
