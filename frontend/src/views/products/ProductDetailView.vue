<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Chart, RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend } from 'chart.js'
import { getProductDetail } from '../../api/modules/product'
import { toggleFavorite, checkFavorite } from '../../api/modules/favorite'
import { getReviews, createReview, deleteReview } from '../../api/modules/review'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { StarFilled, Star } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

Chart.register(RadarController, RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend)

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

const nutritionChartRef = ref(null)
let nutritionChart = null

const hasNutrition = computed(() => {
  if (!product.value) return false
  const fields = ['calories', 'protein', 'fat', 'carbs', 'fiber']
  return fields.some(f => product.value[f] != null)
})

function initNutritionChart() {
  if (!nutritionChartRef.value || !hasNutrition.value) return
  if (nutritionChart) nutritionChart.destroy()

  const p = product.value
  const items = [
    { label: '热量', value: Number(p.calories ?? 0), unit: 'kcal' },
    { label: '蛋白质', value: Number(p.protein ?? 0), unit: 'g' },
    { label: '脂肪', value: Number(p.fat ?? 0), unit: 'g' },
    { label: '碳水', value: Number(p.carbs ?? 0), unit: 'g' },
    { label: '纤维', value: Number(p.fiber ?? 0), unit: 'g' },
  ]

  // 自适应归一化：以最大值为基准，放大到 80 使雷达图有形状
  const maxVal = Math.max(...items.map(i => i.value), 1)
  const scale = maxVal > 80 ? 1 : 80 / maxVal
  const data = items.map(i => Math.round(i.value * scale))
  const labels = items.map(i => `${i.value}${i.unit}`)

  nutritionChart = new Chart(nutritionChartRef.value, {
    type: 'radar',
    data: {
      labels,
      datasets: [{
        label: '每100g含量',
        data,
        backgroundColor: 'rgba(103, 194, 58, 0.2)',
        borderColor: 'rgba(103, 194, 58, 0.8)',
        borderWidth: 2,
        pointBackgroundColor: 'rgba(103, 194, 58, 1)',
        pointBorderColor: '#fff',
        pointRadius: 4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const item = items[ctx.dataIndex]
              return `${item.label}: ${item.value} ${item.unit}`
            },
          },
        },
      },
      scales: {
        r: {
          min: 0,
          max: Math.ceil(maxVal * scale / 10) * 10,
          ticks: { backdropColor: 'transparent', font: { size: 10 } },
          pointLabels: { font: { size: 11 } },
        },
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
    initNutritionChart()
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
        <h3>营养分析 <span class="unit-hint">（每100g — 雷达图自动缩比以展示差异）</span></h3>
        <div class="nutrition-layout">
          <div class="nutrition-chart">
            <canvas ref="nutritionChartRef"></canvas>
          </div>
          <div class="nutrition-table">
            <div class="nutrition-item">
              <span class="nutrition-label">热量</span>
              <span class="nutrition-value">{{ product.calories }} <small>kcal</small></span>
            </div>
            <div class="nutrition-item">
              <span class="nutrition-label">蛋白质</span>
              <span class="nutrition-value">{{ product.protein }} <small>g</small></span>
            </div>
            <div class="nutrition-item">
              <span class="nutrition-label">脂肪</span>
              <span class="nutrition-value">{{ product.fat }} <small>g</small></span>
            </div>
            <div class="nutrition-item">
              <span class="nutrition-label">碳水</span>
              <span class="nutrition-value">{{ product.carbs }} <small>g</small></span>
            </div>
            <div class="nutrition-item">
              <span class="nutrition-label">膳食纤维</span>
              <span class="nutrition-value">{{ product.fiber }} <small>g</small></span>
            </div>
            <div v-if="product.nutrition_source" class="nutrition-source">
              数据来源：{{ product.nutrition_source }}
            </div>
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
.nutrition-chart {
  flex: 0 0 280px;
  max-width: 280px;
}
.nutrition-chart canvas {
  max-width: 280px;
  max-height: 280px;
}
.nutrition-table {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.nutrition-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  background: #f9fafb;
  border-radius: 8px;
}
.nutrition-label {
  color: var(--text-secondary);
  font-size: 14px;
}
.nutrition-value {
  color: var(--text);
  font-weight: 600;
  font-size: 16px;
}
.nutrition-value small {
  font-weight: normal;
  color: var(--text-secondary);
  font-size: 12px;
}
.nutrition-source {
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-secondary);
  text-align: right;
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
    align-items: center;
  }
  .nutrition-chart {
    flex: auto;
    max-width: 260px;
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
