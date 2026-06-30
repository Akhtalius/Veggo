import request from '../request'

// 生成 AI 菜谱
export function generateRecipe(data) {
  return request.post('/ai/recipe/', data)
}
