<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getProductDetail } from '../../api/modules/product'
import { toggleFavorite, checkFavorite } from '../../api/modules/favorite'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { StarFilled, Star } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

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

async function loadProduct() {
  loading.value = true
  try {
    product.value = await getProductDetail(route.params.id)
    if (userStore.isLoggedIn) {
      const result = await checkFavorite(route.params.id)
      favorited.value = result.favorited
    }
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    loading.value = false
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
}
</style>
