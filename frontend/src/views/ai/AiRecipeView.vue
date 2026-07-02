<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { generateRecipe, addRecipeToCart } from '../../api/modules/ai'
import { useUserStore } from '../../stores/user'

const router = useRouter()
const userStore = useUserStore()

const form = ref({ ingredients: '', user_input: '' })
const loading = ref(false)
const addingToCart = ref(false)
const recipe = ref(null)
const error = ref('')

async function handleGenerate() {
  if (!form.value.ingredients && !form.value.user_input) {
    ElMessage.warning('请至少输入食材或需求描述')
    return
  }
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

async function handleAddToCart() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }
  addingToCart.value = true
  try {
    const result = await addRecipeToCart(recipe.value.ingredients)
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

    <!-- 输入区 -->
    <el-card class="input-card">
      <el-form :model="form" label-position="top">
        <el-form-item label="我有的食材（可选）">
          <el-input
            v-model="form.ingredients"
            type="textarea"
            :rows="2"
            placeholder="如：鸡蛋、番茄、葱、豆腐"
          />
        </el-form-item>
        <el-form-item label="需求描述（可选）">
          <el-input
            v-model="form.user_input"
            placeholder="如：我想做一道快手菜 / 清淡减脂餐"
          />
        </el-form-item>
        <el-button
          type="primary"
          :loading="loading"
          @click="handleGenerate"
          style="width: 100%"
        >
          {{ loading ? 'AI 正在思考...' : '生成菜谱' }}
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

        <!-- 食材 -->
        <div class="recipe-section">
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
          <h4>💡 小贴士</h4>
          <p>{{ recipe.tips }}</p>
        </div>

        <!-- 一键加购 -->
        <div class="recipe-actions">
          <el-button
            type="primary"
            size="large"
            :loading="addingToCart"
            @click="handleAddToCart"
          >
            🛒 一键加购，去下单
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
  margin-bottom: 24px;
}
.recipe-section h4 {
  margin: 0 0 12px;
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
}
.recipe-actions {
  text-align: center;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}
</style>
