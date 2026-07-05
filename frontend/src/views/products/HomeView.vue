<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getCategoryList, getProductList } from '../../api/modules/product'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import InlineCartButton from '../../components/InlineCartButton.vue'

const router = useRouter()
const cartStore = useCartStore()
const userStore = useUserStore()

const categories = ref([])
const hotProducts = ref([])
const loading = ref(false)

const banners = [
  { title: '新鲜水果 产地直发', subtitle: '当季优选 品质保证', color: 'linear-gradient(90deg, #67c23a, #95d475)' },
  { title: '有机蔬菜 健康生活', subtitle: '无农药 绿色种植', color: 'linear-gradient(90deg, #529b2e, #85ce61)' },
  { title: 'AI 智能菜谱', subtitle: '不知道吃什么？问 AI', color: 'linear-gradient(90deg, #409eff, #79bbff)' },
]

onMounted(async () => {
  loading.value = true
  try {
    const [cats, products] = await Promise.all([
      getCategoryList(),
      getProductList({ ordering: '-sales', page_size: 8 }),
    ])
    categories.value = cats
    hotProducts.value = products.results || []
  } finally {
    loading.value = false
  }
  if (userStore.isLoggedIn) {
    await cartStore.fetchRemote()
  } else {
    cartStore.loadLocal()
  }
})

function goCategory(catId) {
  router.push({ path: '/products', query: { category: catId } })
}
</script>

<template>
  <div class="home">
    <!-- 轮播 Banner -->
    <el-carousel height="300px" class="banner-carousel">
      <el-carousel-item v-for="banner in banners" :key="banner.title">
        <div class="banner-item" :style="{ background: banner.color }">
          <h2>{{ banner.title }}</h2>
          <p>{{ banner.subtitle }}</p>
        </div>
      </el-carousel-item>
    </el-carousel>

    <!-- 分类导航 -->
    <div class="section">
      <h3 class="section-title">商品分类</h3>
      <div class="category-grid" v-loading="loading">
        <div v-for="cat in categories" :key="cat.id" class="category-card" @click="goCategory(cat.id)">
          <div class="category-icon">{{ cat.name.charAt(0) }}</div>
          <span class="category-name">{{ cat.name }}</span>
          <el-tag size="small" type="info" effect="plain">{{ cat.product_count }} 件</el-tag>
        </div>
      </div>
    </div>

    <!-- 热销商品 -->
    <div class="section">
      <div class="section-header">
        <h3 class="section-title">热销商品</h3>
        <el-button text type="primary" @click="router.push('/products')">查看更多 →</el-button>
      </div>
      <div class="product-grid" v-loading="loading">
        <div v-for="product in hotProducts" :key="product.id" class="product-card">
          <div class="product-image" @click="router.push(`/products/${product.id}`)">
            <img v-if="product.main_image" :src="product.main_image" :alt="product.name" />
            <div v-else class="image-placeholder">{{ product.name.charAt(0) }}</div>
          </div>
          <div class="product-info">
            <h4 @click="router.push(`/products/${product.id}`)">{{ product.name }}</h4>
            <div class="product-meta">
              <span class="price">¥{{ product.price }}</span>
              <span class="sales">销量 {{ product.sales }}</span>
            </div>
            <InlineCartButton :product="product" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.banner-carousel {
  border-radius: var(--radius-lg);
  overflow: hidden;
  margin-bottom: 28px;
  box-shadow: var(--shadow);
}
.banner-item {
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  color: #fff;
  text-align: center;
}
.banner-item h2 {
  font-size: 34px;
  margin: 0 0 10px;
  text-shadow: 0 2px 4px rgba(0,0,0,0.15);
}
.banner-item p {
  font-size: 16px;
  opacity: 0.95;
}
.section {
  margin-bottom: 36px;
}
.section-title {
  font-size: 20px;
  margin: 0 0 18px;
  color: var(--text);
  font-weight: 600;
}
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 18px;
}
.category-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 16px;
}
.category-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 18px 12px;
  background: var(--card);
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.25s;
  gap: 10px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}
.category-card:hover {
  box-shadow: var(--shadow-hover);
  transform: translateY(-3px);
  border-color: var(--primary-light);
}
.category-icon {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
}
.category-name {
  font-size: 14px;
  color: var(--text);
  font-weight: 500;
}
.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 18px;
}
.product-card {
  background: var(--card);
  border-radius: var(--radius);
  overflow: hidden;
  transition: all 0.25s;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
}
.product-card:hover {
  box-shadow: var(--shadow-hover);
  transform: translateY(-4px);
}
.product-image {
  height: 180px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f5f5;
  overflow: hidden;
}
.product-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}
.product-card:hover .product-image img {
  transform: scale(1.05);
}
.image-placeholder {
  font-size: 48px;
  color: #ccc;
}
.product-info {
  padding: 14px;
}
.product-info h4 {
  margin: 0 0 10px;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 15px;
  color: var(--text);
}
.product-info h4:hover {
  color: var(--primary);
}
.product-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.price {
  color: #f56c6c;
  font-size: 18px;
  font-weight: bold;
}
.sales {
  color: #999;
  font-size: 12px;
}

@media (max-width: 768px) {
  .banner-carousel { height: 180px; }
  .banner-item h2 { font-size: 24px; }
  .banner-item p { font-size: 14px; }
  .category-grid { gap: 10px; }
  .product-grid { grid-template-columns: repeat(2, 1fr); gap: 12px; }
  .section-header { flex-direction: column; align-items: flex-start; gap: 4px; }
}
</style>
