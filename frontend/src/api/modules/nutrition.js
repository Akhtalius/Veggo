import request from '../request'

export function getCartNutrition() {
  return request.get('/cart/nutrition/')
}

export function searchNutrition(query) {
  return request.get('/nutrition/search/', { params: { q: query } })
}

export function syncProductNutrition(productId, fdcId) {
  return request.post(`/products/${productId}/sync-nutrition/`, { fdc_id: fdcId || '' })
}
