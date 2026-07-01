import request from '../request'

// 商品列表（支持分类筛选、关键词搜索、排序、分页）
export function getProductList(params) {
  return request.get('/products/', { params })
}

// 商品详情
export function getProductDetail(id) {
  return request.get(`/products/${id}/`)
}

// 分类列表
export function getCategoryList() {
  return request.get('/categories/')
}
