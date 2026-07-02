<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { generateRecipe, addRecipeToCart } from '../../api/modules/ai'
import { useUserStore } from '../../stores/user'
import { useCartStore } from '../../stores/cart'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()

const form = ref({ ingredients: '', user_input: '' })
const loading = ref(false)
const addingToCart = ref(false)
const meal = ref(null)
const error = ref('')

onMounted(async () => {
  if (userStore.isLoggedIn) await cartStore.fetchRemote()
})

async function handleGenerate() {
  loading.value = true
  error.value = ''
  meal.value = null
  try {
    meal.value = await generateRecipe({
      ingredients: form.value.ingredients,
      user_input: form.value.user_input,
    })
  } catch (e) {
    error.value = '生成失败，请重试'
  } finally {
    loading.value = false
  }
}

async function handleAddToCart() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }
  // 优先用 need_ingredients，没有则汇总所有菜品食材
  let items = meal.value.need_ingredients || []
  if (!items.length && meal.value.dishes) {
    const allIngs = new Set()
    meal.value.dishes.forEach((d) => (d.ingredients || []).forEach((i) => allIngs.add(i)))
    if (meal.value.soup) (meal.value.soup.ingredients || []).forEach((i) => allIngs.add(i))
    items = [...allIngs]
  }
  if (!items.length) {
    ElMessage.info('没有可添加的食材')
    return
  }
  addingToCart.value = true
  try {
    const result = await addRecipeToCart(items)
    ElMessage.success(result.detail || `已添加 ${result.added_count} 种食材`)
    router.push('/cart')
  } catch (e) {} finally {
    addingToCart.value = false
  }
}

// 所有菜品（菜 + 汤）
const allDishes = () => {
  if (!meal.value) return []
  const list = [...(meal.value.dishes || [])]
  if (meal.value.soup) list.push({ ...meal.value.soup, type: '汤' })
  return list
}
</script>

<template>
  <div class="ai-page">
    <h2 class="page-title">AI 家常套餐</h2>

    <!-- 购物车提示 -->
    <el-alert
      v-if="userStore.isLoggedIn && cartStore.totalCount > 0"
      title="AI 已读取你的购物车"
      type="success" :closable="false" show-icon class="cart-tip"
    >
      购物车中有 {{ cartStore.totalCount }} 件商品，AI 会根据已有食材规划套餐
      <span v-for="item in cartStore.items" :key="item.id || item.product_id"
        style="margin-left:6px;color:var(--primary);font-size:13px"
      >{{ item.product?.name || item.name }}</span>
    </el-alert>

    <el-alert
      v-if="!userStore.isLoggedIn" title="登录后 AI 将自动读取购物车食材"
      type="info" :closable="false" show-icon class="cart-tip"
    />

    <!-- 输入区 -->
    <el-card class="input-card">
      <el-form :model="form" label-position="top">
        <el-form-item label="手头有食材（可选）">
          <el-input v-model="form.ingredients" type="textarea" :rows="2"
            placeholder="如：鸡蛋、番茄、土豆、五花肉" />
        </el-form-item>
        <el-form-item label="想吃点什么">
          <el-input v-model="form.user_input"
            placeholder="如：随便推荐 / 清淡一点 / 要有排骨 / 纯素" />
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="handleGenerate" style="width:100%">
          {{ loading ? 'AI 主厨正在配菜...' : '生成家常套餐' }}
        </el-button>
      </el-form>
    </el-card>

    <el-alert v-if="error" :title="error" type="error" show-icon class="err-alert" />

    <!-- 套餐结果 -->
    <div v-if="meal" class="meal-container">
      <!-- 套餐头部 -->
      <el-card class="meal-header-card">
        <div class="meal-top">
          <h2>📋 {{ meal.meal_name }}</h2>
          <el-tag v-if="meal._source" type="info" size="small">{{ meal._source }}</el-tag>
        </div>
        <div class="meal-info">
          <el-tag type="success">⏱ {{ meal.total_time || '约45分钟' }}</el-tag>
          <span class="dish-count">{{ allDishes().length }} 道菜</span>
        </div>
      </el-card>

      <!-- 食材状态 -->
      <el-card class="ingredient-card" v-if="meal.have_ingredients?.length || meal.need_ingredients?.length">
        <div v-if="meal.have_ingredients?.length" class="ing-group">
          <h4>✓ 购物车已有</h4>
          <el-tag v-for="(it, i) in meal.have_ingredients" :key="'h'+i"
            type="success" size="large" effect="plain" class="ing-tag">{{ it }}</el-tag>
        </div>
        <div v-if="meal.need_ingredients?.length" class="ing-group">
          <h4>🛒 还需要购买</h4>
          <el-tag v-for="(it, i) in meal.need_ingredients" :key="'n'+i"
            type="warning" size="large" effect="plain" class="ing-tag">{{ it }}</el-tag>
        </div>
      </el-card>

      <!-- 每道菜的卡片 -->
      <div class="dish-grid">
        <el-card v-for="(dish, idx) in allDishes()" :key="idx" class="dish-card">
          <template #header>
            <div class="dish-header">
              <span class="dish-idx">{{ idx + 1 }}</span>
              <div>
                <span class="dish-name">{{ dish.name }}</span>
                <el-tag :type="dish.type === '汤' ? 'danger' : ''"
                  size="small" style="margin-left:6px">{{ dish.type || '热菜' }}</el-tag>
              </div>
              <div class="dish-meta">
                <span>⏱ {{ dish.time }}</span>
                <span>{{ dish.difficulty === '简单' ? '★' : '★★' }} {{ dish.difficulty }}</span>
              </div>
            </div>
          </template>
          <div class="dish-body">
            <div class="dish-section">
              <span class="label">食材</span>
              <div class="tag-row">
                <el-tag v-for="(ing, j) in dish.ingredients" :key="j" size="small" effect="plain">{{ ing }}</el-tag>
              </div>
            </div>
            <div class="dish-section">
              <span class="label">步骤</span>
              <div class="step-list">
                <div v-for="(s, j) in dish.steps" :key="j" class="step-row">
                  <span class="step-num-sm">{{ j + 1 }}</span>
                  {{ s }}
                </div>
              </div>
            </div>
            <div v-if="dish.tips" class="dish-tips">💡 {{ dish.tips }}</div>
            <el-tag v-if="dish.source" type="info" size="small">{{ dish.source }}</el-tag>
          </div>
        </el-card>
      </div>

      <!-- 搭配建议 -->
      <el-card v-if="meal.pairing" class="pairing-card">
        <h4>🍽 搭配建议</h4>
        <p>{{ meal.pairing }}</p>
      </el-card>

      <!-- 操作按钮 -->
      <div class="meal-actions">
        <el-button type="primary" size="large" :loading="addingToCart"
          :disabled="!userStore.isLoggedIn" @click="handleAddToCart">
          🛒 {{ meal.need_ingredients?.length ? `一键购买 ${meal.need_ingredients.length} 种所需食材` : '一键加购' }}
        </el-button>
        <el-button v-if="!userStore.isLoggedIn" size="large" @click="router.push('/login')">登录后使用</el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page-title { margin: 0 0 24px; }
.cart-tip { max-width: 700px; margin-bottom: 16px; }
.input-card { max-width: 600px; margin-bottom: 24px; }
.err-alert { max-width: 600px; margin-bottom: 24px; }

.meal-container { max-width: 900px; }
.meal-header-card { margin-bottom: 16px; }
.meal-top { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
.meal-top h2 { margin: 0; font-size: 22px; }
.meal-info { display: flex; align-items: center; gap: 16px; }
.dish-count { color: #999; font-size: 14px; }

.ingredient-card { margin-bottom: 16px; }
.ing-group { margin-bottom: 12px; }
.ing-group:last-child { margin-bottom: 0; }
.ing-group h4 { margin: 0 0 8px; font-size: 14px; }
.ing-tag { margin: 2px 4px 2px 0; }

.dish-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(400px, 1fr)); gap: 16px; margin-bottom: 16px; }
.dish-card { break-inside: avoid; }
.dish-header { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.dish-idx { width: 28px; height: 28px; border-radius: 50%; background: var(--primary); color: #fff;
  display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: bold; flex-shrink: 0; }
.dish-name { font-size: 16px; font-weight: 600; }
.dish-meta { margin-left: auto; display: flex; gap: 8px; font-size: 13px; color: #999; }

.dish-body { display: flex; flex-direction: column; gap: 12px; }
.dish-section { }
.label { display: block; font-size: 12px; color: #999; margin-bottom: 4px; }
.tag-row { display: flex; flex-wrap: wrap; gap: 4px; }
.step-list { display: flex; flex-direction: column; gap: 6px; }
.step-row { display: flex; gap: 8px; font-size: 14px; line-height: 1.5; }
.step-num-sm { width: 20px; height: 20px; border-radius: 50%; background: #f0f0f0; color: #666;
  display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: bold; flex-shrink: 0; }
.dish-tips { font-size: 13px; color: #e6a23c; background: #fdf6ec; padding: 8px 12px; border-radius: 6px; line-height: 1.6; }

.pairing-card { margin-bottom: 16px; background: #ecf5ff; }
.pairing-card h4 { margin: 0 0 8px; }
.pairing-card p { margin: 0; color: #666; line-height: 1.6; }

.meal-actions { display: flex; gap: 12px; justify-content: center; padding: 8px 0 32px; }
</style>
