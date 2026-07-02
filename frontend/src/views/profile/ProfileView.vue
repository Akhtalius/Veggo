<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Document, ShoppingCart, Star } from '@element-plus/icons-vue'
import { useUserStore } from '../../stores/user'
import { getFavorites, toggleFavorite } from '../../api/modules/favorite'

const router = useRouter()
const userStore = useUserStore()
const favorites = ref([])
const loading = ref(false)

async function loadFavorites() {
  if (!userStore.isLoggedIn) return
  loading.value = true
  try {
    favorites.value = await getFavorites()
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    loading.value = false
  }
}

async function handleRemoveFav(fav) {
  try {
    await toggleFavorite(fav.product.id)
    ElMessage.success('已取消收藏')
    favorites.value = favorites.value.filter((f) => f.id !== fav.id)
  } catch (e) {
    // 错误已在拦截器提示
  }
}

const quickLinks = [
  { label: '我的订单', icon: Document, to: '/orders' },
  { label: '购物车', icon: ShoppingCart, to: '/cart' },
  { label: '我的收藏', icon: Star, to: '/profile' },
]

onMounted(loadFavorites)
</script>

<template>
  <div class="profile-page">
    <h2 class="page-title">个人中心</h2>

    <!-- 用户信息 -->
    <el-card class="user-card" shadow="hover">
      <div class="user-info">
        <div class="avatar-placeholder">{{ (userStore.userInfo?.nickname || '?').charAt(0) }}</div>
        <div class="user-text">
          <h3>{{ userStore.userInfo?.nickname || userStore.userInfo?.username }}</h3>
          <p class="info-text">{{ userStore.userInfo?.phone || '未绑定手机号' }}</p>
        </div>
      </div>
    </el-card>

    <!-- 快捷入口 -->
    <el-card class="quick-card" shadow="hover">
      <div class="quick-links">
        <div
          v-for="link in quickLinks" :key="link.label"
          class="quick-item" @click="router.push(link.to)"
        >
          <div class="quick-icon">
            <el-icon size="22"><component :is="link.icon" /></el-icon>
          </div>
          <span>{{ link.label }}</span>
        </div>
      </div>
    </el-card>

    <!-- 我的收藏 -->
    <el-card class="fav-card" shadow="hover">
      <template #header>
        <div class="fav-header">
          <span>我的收藏（{{ favorites.length }}）</span>
          <el-button text type="primary" size="small" @click="router.push('/products')">去逛逛</el-button>
        </div>
      </template>
      <div v-loading="loading">
        <el-empty v-if="!loading && favorites.length === 0" description="暂无收藏" />

        <div v-for="fav in favorites" :key="fav.id" class="fav-item">
          <div class="fav-left" @click="router.push(`/products/${fav.product.id}`)">
            <img v-if="fav.product.main_image" :src="fav.product.main_image" class="fav-thumb" />
            <div v-else class="fav-thumb-placeholder">{{ fav.product.name.charAt(0) }}</div>
            <div class="fav-info">
              <span class="fav-name">{{ fav.product.name }}</span>
              <span class="fav-price">¥{{ fav.product.price }}</span>
            </div>
          </div>
          <div class="fav-actions">
            <el-button type="danger" size="small" plain round @click="handleRemoveFav(fav)">取消收藏</el-button>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.page-title {
  margin: 0 0 24px;
  color: var(--text);
  font-size: 22px;
  font-weight: 600;
}
.user-card, .quick-card, .fav-card {
  margin-bottom: 18px;
  border-radius: var(--radius-lg);
}
.user-info {
  display: flex;
  gap: 18px;
  align-items: center;
}
.avatar-placeholder {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary), var(--primary-dark));
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 30px;
  font-weight: bold;
  box-shadow: var(--shadow);
}
.user-text h3 {
  margin: 0 0 6px;
  font-size: 20px;
  color: var(--text);
}
.info-text {
  color: var(--text-secondary);
  margin: 0;
  font-size: 14px;
}
.quick-links {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 16px;
}
.quick-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 18px 10px;
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.2s;
  background: var(--bg);
}
.quick-item:hover {
  background: var(--primary-light);
  transform: translateY(-2px);
}
.quick-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--card);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow);
}
.fav-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}
.fav-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 0;
  border-bottom: 1px solid var(--border);
}
.fav-item:last-child {
  border-bottom: none;
}
.fav-left {
  display: flex;
  align-items: center;
  gap: 14px;
  cursor: pointer;
  flex: 1;
}
.fav-thumb, .fav-thumb-placeholder {
  width: 68px;
  height: 68px;
  border-radius: 10px;
  object-fit: cover;
  flex-shrink: 0;
}
.fav-thumb-placeholder {
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  color: #ccc;
}
.fav-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.fav-name {
  font-size: 15px;
  color: var(--text);
  font-weight: 500;
}
.fav-name:hover {
  color: var(--primary);
}
.fav-price {
  color: #f56c6c;
  font-weight: bold;
  font-size: 16px;
}
.fav-actions {
  flex-shrink: 0;
}
</style>
