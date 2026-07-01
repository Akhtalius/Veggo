<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getCategoryList, getProductList } from '../../api/modules/product'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { ElMessage } from 'element-plus'
import AddToCartDialog from '../../components/AddToCartDialog.vue'

const router = useRouter()
const cartStore = useCartStore()
const userStore = useUserStore()

const categories = ref([])
const hotProducts = ref([])
const loading = ref(false)

// 加购弹窗状态
const cartDialogVisible = ref(false)
const selectedProduct = ref(null)

const banners = [
  { title: '新鲜水果 产地直发', subtitle: '当季优选 品质保证', color: '#67c23a' },
  { title: '有机蔬菜 健康生活', subtitle: '无农药 绿色种植', color: '#95d475' },
  { title: 'AI 智能菜谱', subtitle: '不知道吃什么？问 AI', color: '#409eff' },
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
  // 加载购物车数量
  if (userStore.isLoggedIn) {
    await cartStore.fetchRemote()
  } else {
    cartStore.loadLocal()
  }
})

async function handleAddCart(product) {
  selectedProduct.value = product
  cartDialogVisible.value = true
}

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
          <span>{{ cat.name }}</span>
          <el-tag size="small" type="info">{{ cat.product_count }} 件</el-tag>
        </div>
      </div>
    </div>

    <!-- 热销商品 -->
    <div class="section">
      <div class="section-header">
        <h3 class="section-title">热销商品</h3>
        <el-button text @click="router.push('/products')">查看更多 →</el-button>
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
            <el-button type="primary" size="small" round @click="handleAddCart(product)">加入购物车</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 加购弹窗 -->
    <AddToCartDialog v-model:visible="cartDialogVisible" :product="selectedProduct" />
  </div>
</template>

<style scoped>
.banner-carousel {
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 24px;
}
.banner-item {
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  color: #fff;
}
.banner-item h2 {
  font-size: 32px;
  margin: 0 0 8px;
}
.banner-item p {
  font-size: 16px;
  opacity: 0.9;
}
.section {
  margin-bottom: 32px;
}
.section-title {
  font-size: 20px;
  margin: 0 0 16px;
  color: #333;
}
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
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
  padding: 16px;
  background: #fff;
  border-radius: 8px;
  cursor: pointer;
  transition: box-shadow 0.2s;
  gap: 8px;
}
.category-card:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}
.category-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
}
.product-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}
.product-card {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  transition: box-shadow 0.2s;
}
.product-card:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.12);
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
}
.image-placeholder {
  font-size: 48px;
  color: #ccc;
}
.product-info {
  padding: 12px;
}
.product-info h4 {
  margin: 0 0 8px;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.product-info h4:hover {
  color: var(--primary);
}
.product-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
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
</style>
