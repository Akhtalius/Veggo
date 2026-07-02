import request from '../request'

// 切换收藏状态
export function toggleFavorite(productId) {
  return request.post('/favorites/toggle/', { product_id: productId })
}

// 检查是否已收藏
export function checkFavorite(productId) {
  return request.get('/favorites/check/', { params: { product_id: productId } })
}

// 收藏列表
export function getFavorites() {
  return request.get('/favorites/')
}
