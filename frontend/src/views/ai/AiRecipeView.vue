<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { ElMessage } from 'element-plus'
import { MagicStick, ShoppingCart, RefreshRight, Timer, Food, Opportunity, Clock, Delete } from '@element-plus/icons-vue'
import { addRecipeToCart } from '../../api/modules/ai'
import { useUserStore } from '../../stores/user'
import { useCartStore } from '../../stores/cart'
import { useAiRecipeStore } from '../../stores/aiRecipe'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()
const aiStore = useAiRecipeStore()
const { currentMeal: meal, mealHistory, hasMeal } = storeToRefs(aiStore)

const form = ref({ ingredients: '', user_input: '' })
const loading = ref(false)
const addingToCart = ref(false)
const error = ref('')

const quickTags = [
  { label: '清淡一点', icon: '✨' },
  { label: '快手晚餐', icon: '⏱' },
  { label: '下饭硬菜', icon: '🍚' },
  { label: '纯素食', icon: '🥬' },
  { label: '孩子爱吃', icon: '🧒' },
  { label: '宴客聚餐', icon: '🍻' },
]

onMounted(async () => {
  if (userStore.isLoggedIn) await cartStore.fetchRemote()
})

function applyQuickTag(label) {
  form.value.user_input = form.value.user_input ? `${form.value.user_input}，${label}` : label
}

function clearUserInput() {
  form.value.user_input = ''
}

async function handleGenerate() {
  loading.value = true
  error.value = ''
  try {
    await aiStore.generateMeal(form.value.ingredients, form.value.user_input)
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
    await cartStore.fetchRemote()
    router.push('/cart')
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    addingToCart.value = false
  }
}

const allDishes = computed(() => {
  if (!meal.value) return []
  const list = [...(meal.value.dishes || [])]
  if (meal.value.soup) list.push({ ...meal.value.soup, type: '汤' })
  return list
})

const difficultyStars = (difficulty) => {
  const map = { 简单: 1, 适中: 2, 困难: 3 }
  return '★'.repeat(map[difficulty] || 2) + '☆'.repeat(3 - (map[difficulty] || 2))
}
</script>

<template>
  <div class="ai-page">
    <!-- 顶部视觉区 -->
    <div class="hero-section">
      <div class="hero-icon"><el-icon size="40"><MagicStick /></el-icon></div>
      <div class="hero-text">
        <h2 class="page-title">AI 智能菜谱</h2>
        <p class="page-subtitle">输入食材和口味偏好，AI 主厨为你定制家常套餐</p>
      </div>
    </div>

    <!-- 购物车提示 -->
    <el-alert
      v-if="userStore.isLoggedIn && cartStore.totalCount > 0"
      title="AI 已读取你的购物车"
      type="success" :closable="false" show-icon class="cart-tip"
    >
      购物车已有 {{ cartStore.totalCount }} 件商品，AI 会根据已有食材规划套餐
      <span
        v-for="item in cartStore.items.slice(0, 5)" :key="item.id || item.product_id"
        class="cart-item-name"
      >{{ item.product?.name || item.name }}</span>
      <span v-if="cartStore.items.length > 5" class="cart-item-name">…</span>
    </el-alert>

    <el-alert
      v-if="!userStore.isLoggedIn" title="登录后 AI 将自动读取购物车食材"
      type="info" :closable="false" show-icon class="cart-tip"
    />

    <!-- 输入区 -->
    <el-card class="input-card" shadow="hover">
      <el-form :model="form" label-position="top">
        <el-form-item label="手头有哪些食材（可选）">
          <el-input
            v-model="form.ingredients" type="textarea" :rows="2"
            placeholder="如：鸡蛋、番茄、土豆、五花肉"
          />
        </el-form-item>

        <el-form-item label="想吃什么口味 / 场景">
          <el-input
            v-model="form.user_input"
            placeholder="如：随便推荐 / 清淡一点 / 要有排骨 / 纯素"
          />
        </el-form-item>

        <div class="quick-tags">
          <span class="quick-label">快捷需求：</span>
          <el-tag
            v-for="tag in quickTags" :key="tag.label"
            effect="plain" class="quick-tag" @click="applyQuickTag(tag.label)"
          >{{ tag.icon }} {{ tag.label }}</el-tag>
          <el-button
            v-if="form.user_input"
            size="small" type="danger" plain class="clear-tags-btn"
            @click="clearUserInput"
          >一键清除</el-button>
        </div>

        <el-button
          type="primary" size="large" :loading="loading"
          class="generate-btn" @click="handleGenerate"
        >
          <el-icon v-if="!loading"><Opportunity /></el-icon>
          {{ loading ? 'AI 主厨正在配菜…' : '生成家常套餐' }}
        </el-button>
      </el-form>
    </el-card>

    <!-- 历史记录 -->
    <div v-if="mealHistory.length > 0 && !loading" class="history-section">
      <div class="history-header">
        <h4><el-icon><Clock /></el-icon>历史记录</h4>
        <el-button text size="small" type="danger" @click="aiStore.clearHistory()">
          <el-icon><Delete /></el-icon>清空
        </el-button>
      </div>
      <div class="history-list">
        <div
          v-for="(item, idx) in mealHistory"
          :key="idx"
          class="history-item"
          :class="{ active: meal && meal.meal_name === item.meal_name }"
          @click="aiStore.restoreMeal(item)"
        >
          <span class="hist-name">{{ item.meal_name }}</span>
          <span class="hist-meta">{{ item.dishCount }}道菜 · {{ item.total_time }}</span>
          <span class="hist-date">{{ new Date(item.createdAt).toLocaleDateString() }}</span>
        </div>
      </div>
    </div>

    <!-- 错误提示 -->
    <el-alert v-if="error" :title="error" type="error" show-icon class="err-alert" closable @close="error = ''">
      <template #default>
        <el-button text type="primary" size="small" @click="handleGenerate">
          <el-icon><RefreshRight /></el-icon> 重试
        </el-button>
      </template>
    </el-alert>

    <!-- 加载骨架屏 -->
    <div v-if="loading && !meal" class="skeleton-wrap">
      <el-skeleton :rows="3" animated />
      <div class="skeleton-cards">
        <el-skeleton-item v-for="n in 4" :key="n" variant="image" class="skeleton-card" />
      </div>
    </div>

    <!-- 套餐结果 -->
    <div v-if="meal" class="meal-container">
      <!-- 套餐头部 -->
      <el-card class="meal-header-card" shadow="hover">
        <div class="meal-top">
          <h2>{{ meal.meal_name }}</h2>
          <el-tag v-if="meal._source" type="info" size="small" effect="plain">{{ meal._source }}</el-tag>
        </div>
        <div class="meal-meta">
          <div class="meta-item"><el-icon><Timer /></el-icon>{{ meal.total_time || '约45分钟' }}</div>
          <div class="meta-item"><el-icon><Food /></el-icon>{{ allDishes.length }} 道菜</div>
          <div class="meta-item">难度 {{ meal.difficulty || '适中' }}</div>
        </div>
      </el-card>

      <!-- 食材状态 -->
      <el-card v-if="meal.have_ingredients?.length || meal.need_ingredients?.length" class="ingredient-card" shadow="hover">
        <div v-if="meal.have_ingredients?.length" class="ing-group">
          <h4><span class="dot have" />购物车已有</h4>
          <div class="tag-row">
            <el-tag
              v-for="(it, i) in meal.have_ingredients" :key="'h'+i"
              type="success" size="large" effect="plain" class="ing-tag"
            >{{ it }}</el-tag>
          </div>
        </div>
        <div v-if="meal.need_ingredients?.length" class="ing-group">
          <h4><span class="dot need" />还需要购买</h4>
          <div class="tag-row">
            <el-tag
              v-for="(it, i) in meal.need_ingredients" :key="'n'+i"
              type="warning" size="large" effect="plain" class="ing-tag"
            >{{ it }}</el-tag>
          </div>
        </div>
      </el-card>

      <!-- 菜品卡片 -->
      <div class="dish-grid">
        <el-card v-for="(dish, idx) in allDishes" :key="idx" class="dish-card" shadow="hover">
          <template #header>
            <div class="dish-header">
              <span class="dish-idx">{{ idx + 1 }}</span>
              <div class="dish-title">
                <span class="dish-name">{{ dish.name }}</span>
                <el-tag :type="dish.type === '汤' ? 'danger' : 'success'" size="small">
                  {{ dish.type || '热菜' }}
                </el-tag>
              </div>
              <div class="dish-meta">
                <span>⏱ {{ dish.time }}</span>
                <span class="stars" :title="dish.difficulty">{{ difficultyStars(dish.difficulty) }}</span>
              </div>
            </div>
          </template>
          <div class="dish-body">
            <div class="dish-section">
              <span class="section-label">食材</span>
              <div class="tag-row">
                <el-tag v-for="(ing, j) in dish.ingredients" :key="j" size="small" effect="plain" type="info">
                  {{ ing }}
                </el-tag>
              </div>
            </div>
            <div class="dish-section">
              <span class="section-label">步骤</span>
              <div class="step-list">
                <div v-for="(s, j) in dish.steps" :key="j" class="step-row">
                  <span class="step-num-sm">{{ j + 1 }}</span>
                  <span class="step-text">{{ s }}</span>
                </div>
              </div>
            </div>
            <div v-if="dish.tips" class="dish-tips">
              <span class="tips-icon">💡</span>{{ dish.tips }}
            </div>
            <el-tag v-if="dish.source" type="info" size="small" effect="plain">{{ dish.source }}</el-tag>
          </div>
        </el-card>
      </div>

      <!-- 搭配建议 -->
      <el-card v-if="meal.pairing" class="pairing-card" shadow="hover">
        <h4><span class="pairing-icon">🍽</span>搭配建议</h4>
        <p>{{ meal.pairing }}</p>
      </el-card>

      <!-- 操作按钮 -->
      <div class="meal-actions">
        <el-button type="primary" size="large" :loading="addingToCart" @click="handleAddToCart">
          <el-icon><ShoppingCart /></el-icon>
          {{ meal.need_ingredients?.length ? `一键购买 ${meal.need_ingredients.length} 种所需食材` : '一键加购' }}
        </el-button>
        <el-button v-if="!userStore.isLoggedIn" size="large" @click="router.push('/login')">登录后使用</el-button>
        <el-button size="large" @click="handleGenerate">
          <el-icon><RefreshRight /></el-icon>重新生成
        </el-button>
      </div>
    </div>

    <!-- 空状态引导 -->
    <div v-if="!loading && !meal && !error" class="empty-guide">
      <div class="empty-icon">👨‍🍳</div>
      <h3>今天想吃点什么？</h3>
      <p>输入食材或口味，让 AI 帮你搭配一套营养均衡的家常菜。</p>
    </div>
  </div>
</template>

<style scoped>
.ai-page {
  max-width: 960px;
  margin: 0 auto;
}

.hero-section {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
}
.hero-icon {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary), var(--primary-dark));
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.page-title {
  margin: 0 0 6px;
  font-size: 26px;
  color: var(--text);
}
.page-subtitle {
  margin: 0;
  color: var(--text-secondary);
  font-size: 14px;
}

.cart-tip {
  margin-bottom: 20px;
  border-radius: 10px;
}
.cart-item-name {
  margin-left: 6px;
  color: var(--primary);
  font-size: 13px;
}

.input-card {
  border-radius: 16px;
  margin-bottom: 24px;
}
.input-card :deep(.el-card__body) {
  padding: 28px;
}

.quick-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 20px;
}
.quick-label {
  color: var(--text-secondary);
  font-size: 13px;
}
.quick-tag {
  cursor: pointer;
  border-radius: 16px;
  transition: all 0.2s;
}
.quick-tag:hover {
  color: var(--primary);
  border-color: var(--primary);
  background: var(--primary-light);
}
.clear-tags-btn {
  margin-left: 4px;
}

/* ── 历史记录 ── */
.history-section {
  margin-bottom: 24px;
}
.history-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.history-header h4 {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 6px;
}
.history-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.history-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid var(--border);
  border-radius: 20px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  background: var(--card);
}
.history-item:hover {
  border-color: var(--primary);
  background: var(--primary-light);
}
.history-item.active {
  border-color: var(--primary);
  background: var(--primary-light);
  color: var(--primary);
}
.hist-name {
  font-weight: 600;
  color: var(--text);
}
.hist-meta {
  color: var(--text-secondary);
}
.hist-date {
  color: #bbb;
  font-size: 12px;
}

.generate-btn {
  width: 100%;
  border-radius: 10px;
  font-size: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.generate-btn :deep(.el-icon) {
  margin-right: 4px;
}

.err-alert {
  margin-bottom: 24px;
  border-radius: 10px;
}

.skeleton-wrap {
  margin-bottom: 24px;
}
.skeleton-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 16px;
  margin-top: 20px;
}
.skeleton-card {
  height: 160px;
  border-radius: 12px;
}

.meal-container {
  animation: fadeIn 0.4s ease;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.meal-header-card {
  border-radius: 16px;
  margin-bottom: 16px;
  background: linear-gradient(90deg, #fff 0%, var(--primary-light) 100%);
}
.meal-top {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.meal-top h2 {
  margin: 0;
  font-size: 22px;
  color: var(--text);
}
.meal-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}
.meta-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
  color: var(--text-secondary);
}

.ingredient-card {
  border-radius: 16px;
  margin-bottom: 16px;
}
.ing-group {
  margin-bottom: 16px;
}
.ing-group:last-child {
  margin-bottom: 0;
}
.ing-group h4 {
  margin: 0 0 10px;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}
.dot.have { background: var(--primary); }
.dot.need { background: #e6a23c; }
.ing-tag {
  margin: 2px 6px 2px 0;
  border-radius: 14px;
}

.dish-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(420px, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}
.dish-card {
  border-radius: 16px;
  transition: transform 0.2s, box-shadow 0.2s;
}
.dish-card:hover {
  transform: translateY(-2px);
}
.dish-header {
  display: flex;
  align-items: center;
  gap: 10px;
}
.dish-idx {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: bold;
  flex-shrink: 0;
}
.dish-title {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.dish-name {
  font-size: 17px;
  font-weight: 600;
  color: var(--text);
}
.dish-meta {
  display: flex;
  gap: 10px;
  font-size: 13px;
  color: var(--text-secondary);
  margin-left: auto;
}
.stars {
  color: #f7ba2a;
  letter-spacing: -2px;
}

.dish-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.section-label {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.step-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.step-row {
  display: flex;
  gap: 10px;
  font-size: 14px;
  line-height: 1.6;
}
.step-num-sm {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: bold;
  flex-shrink: 0;
}
.step-text {
  color: var(--text);
}
.dish-tips {
  font-size: 13px;
  color: #e6a23c;
  background: #fdf6ec;
  padding: 10px 14px;
  border-radius: 10px;
  line-height: 1.6;
  display: flex;
  gap: 6px;
}
.tips-icon {
  flex-shrink: 0;
}

.pairing-card {
  margin-bottom: 16px;
  border-radius: 16px;
  background: #ecf5ff;
  border: none;
}
.pairing-card h4 {
  margin: 0 0 10px;
  font-size: 15px;
  color: #409eff;
}
.pairing-card p {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.7;
}
.pairing-icon {
  margin-right: 6px;
}

.meal-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  padding: 8px 0 32px;
  flex-wrap: wrap;
}

.empty-guide {
  text-align: center;
  padding: 48px 20px;
  color: var(--text-secondary);
}
.empty-icon {
  font-size: 56px;
  margin-bottom: 12px;
}
.empty-guide h3 {
  margin: 0 0 8px;
  color: var(--text);
  font-size: 18px;
}
.empty-guide p {
  margin: 0;
  font-size: 14px;
}

@media (max-width: 768px) {
  .dish-grid {
    grid-template-columns: 1fr;
  }
  .meal-actions {
    flex-direction: column;
  }
  .meal-actions .el-button {
    width: 100%;
  }
}
</style>
