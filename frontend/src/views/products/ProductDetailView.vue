<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Chart, BarController, CategoryScale, LinearScale, BarElement, RadarController, RadialLinearScale, PointElement, LineElement, Filler, DoughnutController, ArcElement, Tooltip, Legend } from 'chart.js'
import { getProductDetail } from '../../api/modules/product'
import { toggleFavorite, checkFavorite } from '../../api/modules/favorite'
import { getReviews, createReview, deleteReview } from '../../api/modules/review'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { StarFilled, Star } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

Chart.register(BarController, CategoryScale, LinearScale, BarElement, RadarController, RadialLinearScale, PointElement, LineElement, Filler, DoughnutController, ArcElement, Tooltip, Legend)

const route = useRoute()
const router = useRouter()
const cartStore = useCartStore()
const userStore = useUserStore()

const product = ref(null)
const loading = ref(false)
const quantity = ref(1)
const currentImageIndex = ref(0)
const favorited = ref(false)
const favLoading = ref(false)

const reviews = ref([])
const reviewLoading = ref(false)
const reviewForm = ref({ rating: 5, content: '' })
const reviewSubmitting = ref(false)

const donutChartRef = ref(null)
let donutChart = null

const hasNutrition = computed(() => {
  if (!product.value) return false
  const fields = ['calories', 'protein', 'fat', 'carbs', 'fiber']
  return fields.some(f => product.value[f] != null)
})

const NRV = { calories: 2000, protein: 60, fat: 60, carbs: 300, fiber: 25 }
const NRV_LABELS = { calories: '热量', protein: '蛋白质', fat: '脂肪', carbs: '碳水', fiber: '纤维' }
const NRV_UNITS = { calories: 'kcal', protein: 'g', fat: 'g', carbs: 'g', fiber: 'g' }
const NRV_COLORS = { calories: '#f56c6c', protein: '#FF6B6B', fat: '#FFE66D', carbs: '#4ECDC4', fiber: '#95E1D3' }

const nutritionBars = computed(() => {
  if (!product.value) return []
  return ['calories', 'protein', 'fat', 'carbs', 'fiber'].map(k => {
    const val = Number(product.value[k] ?? 0)
    const pct = Math.min(Math.round(val / NRV[k] * 100), 100)
    return { key: k, label: NRV_LABELS[k], value: val, unit: NRV_UNITS[k], pct, color: NRV_COLORS[k] }
  })
})

const hasEnergyRatio = computed(() => {
  if (!product.value) return false
  const p = Number(product.value.protein ?? 0)
  const f = Number(product.value.fat ?? 0)
  const c = Number(product.value.carbs ?? 0)
  return (p + f + c) > 0
})

const energyDonut = computed(() => {
  const p = Number(product.value?.protein ?? 0)
  const f = Number(product.value?.fat ?? 0)
  const c = Number(product.value?.carbs ?? 0)
  return {
    protein: Math.round(p * 4),
    fat: Math.round(f * 9),
    carbs: Math.round(c * 4),
  }
})

function initDonutChart() {
  if (!donutChartRef.value || !hasEnergyRatio.value) return
  if (donutChart) donutChart.destroy()

  const e = energyDonut.value
  donutChart = new Chart(donutChartRef.value, {
    type: 'doughnut',
    data: {
      labels: [`蛋白质 ${e.protein}kcal`, `脂肪 ${e.fat}kcal`, `碳水 ${e.carbs}kcal`],
      datasets: [{
        data: [e.protein, e.fat, e.carbs],
        backgroundColor: ['#FF6B6B', '#FFE66D', '#4ECDC4'],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      cutout: '65%',
      plugins: {
        legend: { position: 'bottom', labels: { padding: 16, font: { size: 12 } } },
        tooltip: { callbacks: { label: (ctx) => `${ctx.label} kcal` } },
      },
    },
  })
}

async function loadProduct() {
  loading.value = true
  try {
    product.value = await getProductDetail(route.params.id)
    if (userStore.isLoggedIn) {
      const result = await checkFavorite(route.params.id)
      favorited.value = result.favorited
    }
    await loadReviews()
    await nextTick()
    initDonutChart()
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    loading.value = false
  }
}

async function loadReviews() {
  reviewLoading.value = true
  try {
    reviews.value = await getReviews(route.params.id)
  } catch (e) {
    reviews.value = []
  } finally {
    reviewLoading.value = false
  }
}

async function handleSubmitReview() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }
  if (!reviewForm.value.content.trim()) {
    ElMessage.warning('请输入评价内容')
    return
  }
  reviewSubmitting.value = true
  try {
    await createReview(route.params.id, {
      rating: reviewForm.value.rating,
      content: reviewForm.value.content,
    })
    ElMessage.success('评价发表成功')
    reviewForm.value.content = ''
    reviewForm.value.rating = 5
    await loadReviews()
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    reviewSubmitting.value = false
  }
}

async function handleDeleteReview() {
  try {
    await deleteReview(route.params.id)
    ElMessage.success('评价已删除')
    await loadReviews()
  } catch (e) {
    // 错误已在拦截器提示
  }
}

async function handleAddCart() {
  try {
    await cartStore.addToCart(product.value, quantity.value)
    ElMessage.success(`已加入购物车 x${quantity.value}`)
  } catch (e) {
    // 错误已在拦截器提示
  }
}

async function handleBuyNow() {
  await handleAddCart()
  router.push('/cart')
}

async function handleFavorite() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }
  favLoading.value = true
  try {
    const result = await toggleFavorite(product.value.id)
    favorited.value = result.status === 'favorited'
    ElMessage.success(result.detail)
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    favLoading.value = false
  }
}

onMounted(loadProduct)
</script>

<template>
  <div class="product-detail" v-loading="loading">
    <template v-if="product">
      <div class="detail-layout">
        <!-- 左侧图片 -->
        <div class="image-section">
          <div class="main-image">
            <img
              v-if="product.images && product.images.length"
              :src="product.images[currentImageIndex]"
              :alt="product.name"
            />
            <div v-else class="image-placeholder">{{ product.name.charAt(0) }}</div>
          </div>
          <div class="thumbnail-list" v-if="product.images && product.images.length > 1">
            <div
              v-for="(img, idx) in product.images"
              :key="idx"
              class="thumbnail"
              :class="{ active: idx === currentImageIndex }"
              @click="currentImageIndex = idx"
            >
              <img :src="img" :alt="`图片${idx + 1}`" />
            </div>
          </div>
        </div>

        <!-- 右侧信息 -->
        <div class="info-section">
          <h1 class="product-name">{{ product.name }}</h1>
          <div class="tags-row">
            <el-tag type="success" size="small" effect="plain">{{ product.category_name }}</el-tag>
            <el-tag v-if="product.stock > 0" type="info" size="small" effect="plain">有货</el-tag>
            <el-tag v-else type="danger" size="small" effect="plain">缺货</el-tag>
          </div>

          <div class="price-box">
            <span class="price-label">价格</span>
            <span class="price-value">¥{{ product.price }}</span>
            <span class="unit">/ {{ product.unit || '份' }}</span>
          </div>

          <div class="meta-info">
            <div><span>库存</span><strong>{{ product.stock }} 件</strong></div>
            <div><span>销量</span><strong>{{ product.sales }} 件</strong></div>
          </div>

          <div class="quantity-section">
            <span>数量</span>
            <el-input-number v-model="quantity" :min="1" :max="product.stock" />
          </div>

          <div class="action-buttons">
            <el-button type="primary" size="large" round @click="handleAddCart">
              加入购物车
            </el-button>
            <el-button type="danger" size="large" round @click="handleBuyNow">立即购买</el-button>
            <el-button
              :type="favorited ? 'warning' : 'default'"
              size="large"
              round
              :loading="favLoading"
              @click="handleFavorite"
            >
              <el-icon><component :is="favorited ? StarFilled : Star" /></el-icon>
              {{ favorited ? '已收藏' : '收藏' }}
            </el-button>
          </div>
        </div>
      </div>

      <!-- 商品描述 -->
      <div class="description-section">
        <h3>商品描述</h3>
        <div class="description-content">
          {{ product.description || '暂无描述' }}
        </div>
      </div>

      <!-- 营养分析 -->
      <div v-if="hasNutrition" class="nutrition-section">
        <h3>营养分析 <span class="unit-hint">（每100g，NRV%：占每日推荐摄入比例）</span></h3>
        <div class="nutrition-layout">
          <div class="nutrition-bars">
            <div v-for="bar in nutritionBars" :key="bar.key" class="nutri-bar">
              <div class="bar-header">
                <span class="bar-label">{{ bar.label }}</span>
                <span class="bar-value">{{ bar.value }}{{ bar.unit }} <small>({{ bar.pct }}% NRV)</small></span>
              </div>
              <div class="bar-track">
                <div class="bar-fill" :style="{ width: bar.pct + '%', background: bar.color }"></div>
              </div>
            </div>
          </div>
          <div v-if="hasEnergyRatio" class="nutrition-donut">
            <h4>供能比例</h4>
            <div class="donut-wrap">
              <canvas ref="donutChartRef"></canvas>
            </div>
            <p class="donut-hint">蛋白质4kcal/g · 脂肪9kcal/g · 碳水4kcal/g</p>
          </div>
        </div>
      </div>

      <!-- 商品评价 -->
      <div class="review-section">
        <h3>商品评价 <span class="review-count">({{ reviews.length }})</span></h3>

        <!-- 发表评价 -->
        <div v-if="userStore.isLoggedIn" class="review-form-card">
          <div class="review-form-header">
            <span class="reviewer-name">{{ userStore.userInfo?.nickname || userStore.userInfo?.username }}</span>
            <span class="rating-label">评分</span>
            <div class="star-selector">
              <span
                v-for="n in 5" :key="n"
                class="star-btn"
                :class="{ active: n <= reviewForm.rating }"
                @click="reviewForm.rating = n"
              >{{ n <= reviewForm.rating ? '★' : '☆' }}</span>
            </div>
          </div>
          <el-input
            v-model="reviewForm.content"
            type="textarea"
            :rows="3"
            placeholder="写下你的评价..."
            maxlength="500"
            show-word-limit
          />
          <div class="review-form-footer">
            <el-button
              type="primary"
              size="small"
              :loading="reviewSubmitting"
              @click="handleSubmitReview"
            >发表评价</el-button>
          </div>
        </div>

        <!-- 评价列表 -->
        <div v-loading="reviewLoading" class="review-list">
          <div v-if="reviews.length === 0 && !reviewLoading" class="review-empty">
            暂无评价，成为第一个评价的人吧
          </div>
          <div v-for="review in reviews" :key="review.id" class="review-card">
            <div class="review-card-top">
              <div class="review-user">
                <img
                  v-if="review.avatar"
                  :src="review.avatar"
                  class="review-avatar"
                  alt=""
                />
                <span v-else class="review-avatar review-avatar-text">
                  {{ review.username?.charAt(0) || '匿' }}
                </span>
                <span class="review-username">{{ review.username || '匿名用户' }}</span>
              </div>
              <div class="review-stars">
                <span v-for="n in 5" :key="n" :class="{ active: n <= review.rating }">{{ n <= review.rating ? '★' : '☆' }}</span>
              </div>
            </div>
            <div class="review-content">{{ review.content }}</div>
            <div class="review-time">
              {{ new Date(review.created_at).toLocaleDateString() }}
              <el-button
                v-if="userStore.isLoggedIn && review.user === userStore.userInfo?.id"
                link type="danger" size="small"
                @click="handleDeleteReview"
              >删除</el-button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <el-empty v-if="!loading && !product" description="商品不存在或已下架" />
  </div>
</template>

<style scoped>
.detail-layout {
  display: flex;
  gap: 32px;
  background: var(--card);
  border-radius: var(--radius-lg);
  padding: 28px;
  box-shadow: var(--shadow);
}
.image-section {
  flex: 0 0 420px;
}
.main-image {
  width: 420px;
  height: 420px;
  border-radius: var(--radius);
  overflow: hidden;
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow);
}
.main-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.image-placeholder {
  font-size: 100px;
  color: #ccc;
}
.thumbnail-list {
  display: flex;
  gap: 10px;
  margin-top: 14px;
}
.thumbnail {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  border: 2px solid transparent;
  transition: all 0.2s;
}
.thumbnail.active {
  border-color: var(--primary);
}
.thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.info-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.product-name {
  font-size: 26px;
  margin: 0;
  color: var(--text);
  line-height: 1.3;
}
.tags-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.price-box {
  background: var(--primary-bg);
  padding: 18px 20px;
  border-radius: var(--radius);
  display: flex;
  align-items: baseline;
  gap: 8px;
}
.price-label {
  color: var(--text-secondary);
  font-size: 14px;
}
.price-value {
  color: #f56c6c;
  font-size: 32px;
  font-weight: bold;
}
.unit {
  color: #999;
  font-size: 14px;
}
.meta-info {
  display: flex;
  gap: 40px;
}
.meta-info div {
  display: flex;
  gap: 8px;
  align-items: center;
}
.meta-info span {
  color: #999;
}
.meta-info strong {
  color: var(--text);
  font-weight: 600;
}
.quantity-section {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--text-secondary);
}
.action-buttons {
  display: flex;
  gap: 12px;
  margin-top: 12px;
  flex-wrap: wrap;
}
.action-buttons .el-button {
  min-width: 140px;
}
.description-section {
  margin-top: 24px;
  background: var(--card);
  border-radius: var(--radius-lg);
  padding: 28px;
  box-shadow: var(--shadow);
}
.description-section h3 {
  margin: 0 0 16px;
  font-size: 18px;
  color: var(--text);
}
.description-content {
  color: var(--text-secondary);
  line-height: 1.9;
  white-space: pre-wrap;
}

/* ── 营养分析 ── */
.nutrition-section {
  margin-top: 24px;
  background: var(--card);
  border-radius: var(--radius-lg);
  padding: 28px;
  box-shadow: var(--shadow);
}
.nutrition-section h3 {
  margin: 0 0 20px;
  font-size: 18px;
  color: var(--text);
}
.nutrition-section .unit-hint {
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: normal;
}
.nutrition-layout {
  display: flex;
  gap: 40px;
  align-items: flex-start;
}
.nutrition-bars {
  flex: 1;
  min-width: 0;
}
.nutri-bar {
  margin-bottom: 16px;
}
.bar-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 6px;
}
.bar-label {
  font-size: 14px;
  color: var(--text);
  font-weight: 500;
}
.bar-value {
  font-size: 14px;
  color: var(--text);
}
.bar-value small {
  color: var(--text-secondary);
  font-size: 12px;
}
.bar-track {
  height: 10px;
  background: #f0f0f0;
  border-radius: 5px;
  overflow: hidden;
}
.bar-fill {
  height: 100%;
  border-radius: 5px;
  transition: width 0.6s ease;
}
.nutrition-donut {
  flex: 0 0 220px;
  text-align: center;
}
.nutrition-donut h4 {
  margin: 0 0 8px;
  font-size: 14px;
  color: var(--text);
}
.donut-wrap {
  width: 180px;
  height: 180px;
  margin: 0 auto;
}
.donut-hint {
  margin-top: 8px;
  font-size: 11px;
  color: var(--text-secondary);
  line-height: 1.5;
}

@media (max-width: 900px) {
  .detail-layout {
    flex-direction: column;
    align-items: center;
  }
  .image-section {
    flex: auto;
  }
  .main-image {
    width: 100%;
    max-width: 420px;
    height: auto;
    aspect-ratio: 1 / 1;
  }
  .nutrition-layout {
    flex-direction: column;
    align-items: stretch;
  }
  .nutrition-donut {
    flex: auto;
    margin-top: 12px;
  }
}

/* ── 评价区域 ── */
.review-section {
  margin-top: 24px;
  background: var(--card);
  border-radius: var(--radius-lg);
  padding: 28px;
  box-shadow: var(--shadow);
}
.review-section h3 {
  margin: 0 0 20px;
  font-size: 18px;
  color: var(--text);
}
.review-count {
  font-size: 14px;
  color: var(--text-secondary);
  font-weight: normal;
}
.review-form-card {
  background: #f9fafb;
  border-radius: 12px;
  padding: 18px;
  margin-bottom: 24px;
}
.review-form-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.reviewer-name {
  font-weight: 600;
  color: var(--text);
  font-size: 14px;
}
.rating-label {
  font-size: 13px;
  color: var(--text-secondary);
}
.star-selector {
  display: flex;
  gap: 2px;
}
.star-btn {
  font-size: 22px;
  color: #ccc;
  cursor: pointer;
  transition: color 0.15s;
  user-select: none;
}
.star-btn.active {
  color: #f7ba2a;
}
.star-btn:hover {
  color: #f7ba2a;
}
.review-form-footer {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}
.review-list {
  min-height: 60px;
}
.review-empty {
  text-align: center;
  color: var(--text-secondary);
  font-size: 14px;
  padding: 24px 0;
}
.review-card {
  border-bottom: 1px solid var(--border);
  padding: 16px 0;
}
.review-card:last-child {
  border-bottom: none;
}
.review-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.review-user {
  display: flex;
  align-items: center;
  gap: 10px;
}
.review-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  object-fit: cover;
}
.review-avatar-text {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--primary-light);
  color: var(--primary-dark);
  font-size: 14px;
  font-weight: bold;
}
.review-username {
  font-weight: 600;
  color: var(--text);
  font-size: 14px;
}
.review-stars {
  font-size: 15px;
  color: #ccc;
  letter-spacing: -1px;
}
.review-stars .active {
  color: #f7ba2a;
}
.review-content {
  color: var(--text);
  line-height: 1.7;
  font-size: 14px;
  margin-bottom: 6px;
}
.review-time {
  color: var(--text-secondary);
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
}
</style>
