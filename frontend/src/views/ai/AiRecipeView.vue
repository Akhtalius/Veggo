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
const recipe = ref(null)
const error = ref('')

// 购物车食材（已登录时自动读取）
onMounted(async () => {
  if (userStore.isLoggedIn) {
    await cartStore.fetchRemote()
  }
})

async function handleGenerate() {
  loading.value = true
  error.value = ''
  recipe.value = null
  try {
    recipe.value = await generateRecipe({
      ingredients: form.value.ingredients,
      user_input: form.value.user_input,
    })
  } catch (e) {
    error.value = '生成失败，请重试'
  } finally {
    loading.value = false
  }
}

// 一键加购：只添加 need_ingredients（还需要购买的食材）
async function handleAddToCart() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }
  const items = recipe.value.need_ingredients || recipe.value.ingredients
  if (!items.length) {
    ElMessage.info('无需额外购买')
    return
  }
  addingToCart.value = true
  try {
    const result = await addRecipeToCart(items)
    ElMessage.success(result.detail || `已添加 ${result.added_count} 种食材`)
    router.push('/cart')
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    addingToCart.value = false
  }
}
</script>

<template>
  <div class="ai-page">
    <h2 class="page-title">AI 智能菜谱</h2>

    <!-- 购物车提示 -->
    <el-alert
      v-if="userStore.isLoggedIn && cartStore.totalCount > 0"
      title="AI 已读取你的购物车"
      type="success"
      :closable="false"
      show-icon
      class="cart-tip"
    >
      购物车中有 {{ cartStore.totalCount }} 件商品，AI 会根据已有食材推荐最适合的菜谱
      <template v-if="cartStore.items.length">
        <el-tag
          v-for="item in cartStore.items"
          :key="item.id || item.product_id"
          size="small"
          type="success"
          effect="plain"
          style="margin: 2px 4px"
        >
          {{ item.product?.name || item.name }} x{{ item.quantity }}
        </el-tag>
      </template>
    </el-alert>

    <el-alert
      v-if="!userStore.isLoggedIn"
      title="登录后 AI 将自动读取购物车食材，推荐更精准的菜谱"
      type="info"
      :closable="false"
      show-icon
      class="cart-tip"
    />

    <!-- 输入区 -->
    <el-card class="input-card">
      <el-form :model="form" label-position="top">
        <el-form-item label="额外食材（可选，补充购物车中没有的）">
          <el-input
            v-model="form.ingredients"
            type="textarea"
            :rows="2"
            placeholder="如：番茄、葱、豆腐"
          />
        </el-form-item>
        <el-form-item label="需求描述">
          <el-input
            v-model="form.user_input"
            placeholder="如：我想吃红烧排骨 / 推荐一道清淡的减脂餐 / 随便来一道"
          />
        </el-form-item>
        <el-button
          type="primary"
          :loading="loading"
          @click="handleGenerate"
          style="width: 100%"
        >
          {{ loading ? 'AI 主厨正在思考...' : '生成菜谱' }}
        </el-button>
      </el-form>
    </el-card>

    <!-- 错误 -->
    <el-alert v-if="error" :title="error" type="error" show-icon class="err-alert" />

    <!-- 菜谱卡片 -->
    <div v-if="recipe" class="recipe-card-wrapper">
      <el-card class="recipe-card">
        <!-- 头部 -->
        <div class="recipe-header">
          <h2 class="recipe-name">{{ recipe.name }}</h2>
          <el-tag v-if="recipe.source" type="info" size="small">{{ recipe.source }}</el-tag>
          <div class="recipe-meta">
            <el-tag size="small">{{ recipe.difficulty }}</el-tag>
            <el-tag type="success" size="small">⏱ {{ recipe.time }}</el-tag>
          </div>
        </div>

        <!-- 已有食材 vs 需购买 -->
        <div class="recipe-section" v-if="recipe.have_ingredients && recipe.have_ingredients.length">
          <h4>购物车已有</h4>
          <div class="ingredient-list">
            <el-tag
              v-for="(item, idx) in recipe.have_ingredients"
              :key="'h'+idx"
              type="success"
              size="large"
              effect="plain"
            >
              ✓ {{ item }}
            </el-tag>
          </div>
        </div>

        <div class="recipe-section" v-if="recipe.need_ingredients && recipe.need_ingredients.length">
          <h4>还需要购买</h4>
          <div class="ingredient-list">
            <el-tag
              v-for="(item, idx) in recipe.need_ingredients"
              :key="'n'+idx"
              type="warning"
              size="large"
              effect="plain"
            >
              {{ item }}
            </el-tag>
          </div>
        </div>

        <!-- 全部食材（兜底显示） -->
        <div class="recipe-section" v-if="(!recipe.have_ingredients || !recipe.have_ingredients.length) && (!recipe.need_ingredients || !recipe.need_ingredients.length)">
          <h4>所需食材</h4>
          <div class="ingredient-list">
            <el-tag
              v-for="(item, idx) in recipe.ingredients"
              :key="idx"
              type="warning"
              size="large"
              effect="plain"
            >
              {{ item }}
            </el-tag>
          </div>
        </div>

        <!-- 步骤 -->
        <div class="recipe-section">
          <h4>烹饪步骤</h4>
          <div class="steps-list">
            <div v-for="(step, idx) in recipe.steps" :key="idx" class="step-item">
              <span class="step-num">{{ idx + 1 }}</span>
              <span class="step-text">{{ step }}</span>
            </div>
          </div>
        </div>

        <!-- 贴士 -->
        <div v-if="recipe.tips" class="recipe-section tips-section">
          <h4>💡 烹饪贴士</h4>
          <p>{{ recipe.tips }}</p>
        </div>

        <!-- 搭配建议 -->
        <div v-if="recipe.pairing" class="recipe-section pairing-section">
          <h4>🍽 搭配建议</h4>
          <p>{{ recipe.pairing }}</p>
        </div>

        <!-- 一键加购 -->
        <div class="recipe-actions">
          <el-button
            type="primary"
            size="large"
            :loading="addingToCart"
            :disabled="!userStore.isLoggedIn"
            @click="handleAddToCart"
          >
            🛒 {{ (recipe.need_ingredients && recipe.need_ingredients.length) ? '一键购买所需食材' : '一键加入购物车' }}
          </el-button>
          <el-button v-if="!userStore.isLoggedIn" size="large" @click="router.push('/login')">
            登录后使用
          </el-button>
        </div>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 0 0 24px;
}
.cart-tip {
  max-width: 700px;
  margin-bottom: 16px;
}
.input-card {
  max-width: 600px;
  margin-bottom: 24px;
}
.err-alert {
  max-width: 600px;
  margin-bottom: 24px;
}
.recipe-card-wrapper {
  max-width: 800px;
}
.recipe-header {
  margin-bottom: 20px;
}
.recipe-name {
  margin: 0 0 12px;
  font-size: 24px;
}
.recipe-meta {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}
.recipe-section {
  margin-bottom: 20px;
}
.recipe-section h4 {
  margin: 0 0 10px;
  color: #666;
  font-size: 15px;
}
.ingredient-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.step-item {
  display: flex;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}
.step-num {
  width: 28px;
  height: 28px;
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
.step-text {
  line-height: 28px;
  flex: 1;
}
.tips-section {
  background: #fdf6ec;
  padding: 12px 16px;
  border-radius: 8px;
}
.tips-section h4 {
  margin: 0 0 8px;
}
.tips-section p {
  margin: 0;
  color: #666;
  line-height: 1.7;
}
.pairing-section {
  background: #ecf5ff;
  padding: 12px 16px;
  border-radius: 8px;
}
.pairing-section h4 {
  margin: 0 0 8px;
}
.pairing-section p {
  margin: 0;
  color: #666;
  line-height: 1.7;
}
.recipe-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}
</style>
