<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ShoppingCart, ArrowDown, House, Goods, MagicStick } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import { useCartStore } from '../stores/cart'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()

const navItems = [
  { label: '首页', to: '/', icon: House },
  { label: '商品', to: '/products', icon: Goods },
  { label: 'AI 菜谱', to: '/ai', icon: MagicStick },
]

const cartCount = computed(() => cartStore.totalCount || 0)
</script>

<template>
  <header class="app-header">
    <div class="header-inner">
      <div class="logo" @click="router.push('/')">
        <span class="logo-icon">🥬</span>
        <span>FreshMall</span>
      </div>
      <nav class="nav">
        <RouterLink v-for="item in navItems" :key="item.to" :to="item.to">
          <el-icon size="16"><component :is="item.icon" /></el-icon>
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="actions">
        <el-badge :value="cartCount" :hidden="cartCount === 0" :max="99" class="cart-badge">
          <el-button text class="action-btn" @click="router.push('/cart')">
            <el-icon size="18"><ShoppingCart /></el-icon>
            购物车
          </el-button>
        </el-badge>
        <template v-if="userStore.isLoggedIn">
          <el-dropdown trigger="click">
            <span class="user-name">
              <img
                v-if="userStore.userInfo?.avatar"
                :src="userStore.userInfo.avatar"
                class="avatar-mini"
                alt=""
              />
              <span v-else class="avatar-mini">{{ (userStore.userInfo?.nickname || userStore.userInfo?.username || '我').charAt(0) }}</span>
              {{ userStore.userInfo?.nickname || userStore.userInfo?.username || '我的' }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="router.push('/orders')">我的订单</el-dropdown-item>
                <el-dropdown-item @click="router.push('/cart')">购物车</el-dropdown-item>
                <el-dropdown-item @click="router.push('/profile')">个人中心</el-dropdown-item>
                <el-dropdown-item divided @click="userStore.clearToken()">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <el-button type="primary" size="small" round @click="router.push('/login')">登录</el-button>
          <el-button text class="action-btn" @click="router.push('/register')">注册</el-button>
        </template>
      </div>
    </div>
  </header>
</template>

<style scoped>
.app-header {
  background: var(--card);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 100;
  box-shadow: var(--shadow);
}
.header-inner {
  max-width: 1200px;
  margin: 0 auto;
  height: 64px;
  display: flex;
  align-items: center;
  padding: 0 20px;
}
.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 22px;
  font-weight: bold;
  color: var(--primary);
  cursor: pointer;
  margin-right: 40px;
}
.logo-icon {
  font-size: 26px;
}
.nav {
  flex: 1;
  display: flex;
  gap: 8px;
}
.nav a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--text);
  text-decoration: none;
  font-size: 15px;
  padding: 8px 14px;
  border-radius: 20px;
  transition: all 0.2s;
}
.nav a:hover {
  color: var(--primary);
  background: var(--primary-light);
}
.nav a.router-link-active {
  color: var(--primary);
  background: var(--primary-light);
  font-weight: 500;
}
.actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--text);
}
.cart-badge :deep(.el-badge__content) {
  background-color: #f56c6c;
}
.user-name {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: var(--text);
  font-size: 14px;
  padding: 4px 8px;
  border-radius: 20px;
  transition: all 0.2s;
}
.user-name:hover {
  color: var(--primary);
  background: var(--primary-light);
}
.avatar-mini {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  object-fit: cover;
  background: var(--primary-light);
  color: var(--primary-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: bold;
}
</style>
