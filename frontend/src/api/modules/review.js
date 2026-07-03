import request from '../request'

export function getReviews(productId) {
  return request.get(`/products/${productId}/reviews/`)
}

export function createReview(productId, data) {
  return request.post(`/products/${productId}/reviews/`, data)
}
