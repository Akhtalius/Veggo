import request from '../request'

// 获取购物车列表（含总价汇总）
export function getCartList() {
  return request.get('/cart/')
}

// 添加商品到购物车
export function addToCart(productId, quantity = 1) {
  return request.post('/cart/', { product_id: productId, quantity })
}

// 修改购物车条目（数量/选中状态）
export function updateCartItem(id, data) {
  return request.patch(`/cart/${id}/`, data)
}

// 删除购物车条目
export function deleteCartItem(id) {
  return request.delete(`/cart/${id}/`)
}

// 批量清空购物车
export function clearCart() {
  return request.delete('/cart/clear/')
}

// 登录后合并本地购物车到后端
export function mergeCart(items) {
  return request.post('/cart/merge/', { items })
}
