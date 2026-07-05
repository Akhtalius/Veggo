import request from '../request'

export function getCartNutrition() {
  return request.get('/cart/nutrition/')
}
