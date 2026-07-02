import request from '../request'

// 生成 AI 菜谱
export function generateRecipe(data) {
  return request.post('/ai/recipe/', data)
}

// 一键加购：根据食材列表批量加入购物车
export function addRecipeToCart(ingredients) {
  return request.post('/ai/add-to-cart/', { ingredients })
}
