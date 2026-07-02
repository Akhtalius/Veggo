<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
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
  } finally {
    loading.value = false
  }
}

async function handleRemoveFav(fav) {
  try {
    await toggleFavorite(fav.product.id)
    ElMessage.success('已取消收藏')
    favorites.value = favorites.value.filter((f) => f.id !== fav.id)
  } catch (e) {}
}

onMounted(loadFavorites)
</script>

<template>
  <div class="profile-page">
    <h2 class="page-title">个人中心</h2>

    <!-- 用户信息 -->
    <el-card class="section-card">
      <div class="user-info">
        <div class="avatar-placeholder">{{ (userStore.userInfo?.nickname || '?').charAt(0) }}</div>
        <div>
          <h3>{{ userStore.userInfo?.nickname || userStore.userInfo?.username }}</h3>
          <p class="info-text">{{ userStore.userInfo?.phone || '未绑定手机号' }}</p>
        </div>
      </div>
    </el-card>

    <!-- 快捷入口 -->
    <el-card class="section-card">
      <template #header>快捷入口</template>
      <div class="quick-links">
        <el-button @click="router.push('/orders')">我的订单</el-button>
        <el-button @click="router.push('/cart')">购物车</el-button>
      </div>
    </el-card>

    <!-- 我的收藏 -->
    <el-card class="section-card">
      <template #header>我的收藏（{{ favorites.length }}）</template>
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
            <el-button type="danger" size="small" plain @click="handleRemoveFav(fav)">取消收藏</el-button>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.page-title { margin: 0 0 24px; }
.section-card { margin-bottom: 16px; max-width: 700px; }
.user-info { display: flex; gap: 16px; align-items: center; }
.avatar-placeholder { width: 56px; height: 56px; border-radius: 50%; background: var(--primary);
  color: #fff; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: bold; }
.info-text { color: #999; margin: 4px 0 0; font-size: 13px; }
.quick-links { display: flex; gap: 8px; }

.fav-item { display: flex; align-items: center; justify-content: space-between;
  padding: 12px 0; border-bottom: 1px solid #f0f0f0; }
.fav-item:last-child { border-bottom: none; }
.fav-left { display: flex; align-items: center; gap: 12px; cursor: pointer; flex: 1; }
.fav-thumb, .fav-thumb-placeholder { width: 60px; height: 60px; border-radius: 6px; object-fit: cover; flex-shrink: 0; }
.fav-thumb-placeholder { background: #f5f5f5; display: flex; align-items: center; justify-content: center;
  font-size: 24px; color: #ccc; }
.fav-info { display: flex; flex-direction: column; gap: 4px; }
.fav-name { font-size: 15px; }
.fav-name:hover { color: var(--primary); }
.fav-price { color: #f56c6c; font-weight: bold; }
.fav-actions { flex-shrink: 0; }
</style>
