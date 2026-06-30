import request from '../request'

// 创建订单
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

// 获取支付宝支付页 URL
export function payOrder(id) {
  return request.post(`/orders/${id}/pay/`)
}
