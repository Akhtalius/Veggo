<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ShoppingCart, ArrowDown } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import { useCartStore } from '../stores/cart'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()

const navItems = [
  { label: '首页', to: '/' },
  { label: '商品', to: '/products' },
  { label: 'AI 菜谱', to: '/ai' },
]

const cartCount = computed(() => cartStore.totalCount || 0)
</script>

<template>
  <header class="app-header">
    <div class="header-inner">
      <div class="logo" @click="router.push('/')">FreshMall</div>
      <nav class="nav">
        <RouterLink v-for="item in navItems" :key="item.to" :to="item.to">{{ item.label }}</RouterLink>
      </nav>
      <div class="actions">
        <el-badge :value="cartCount" :hidden="cartCount === 0" :max="99">
          <el-button text @click="router.push('/cart')">
            <el-icon size="18"><ShoppingCart /></el-icon>
            购物车
          </el-button>
        </el-badge>
        <template v-if="userStore.isLoggedIn">
          <el-dropdown trigger="click">
            <span class="user-name">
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
          <el-button text @click="router.push('/login')">登录</el-button>
          <el-button text @click="router.push('/register')">注册</el-button>
        </template>
      </div>
    </div>
  </header>
</template>

<style scoped>
.app-header {
  background: #fff;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  z-index: 100;
}
.header-inner {
  max-width: 1200px;
  margin: 0 auto;
  height: 60px;
  display: flex;
  align-items: center;
  padding: 0 20px;
}
.logo {
  font-size: 22px;
  font-weight: bold;
  color: #67c23a;
  cursor: pointer;
  margin-right: 40px;
}
.nav {
  flex: 1;
  display: flex;
  gap: 24px;
}
.nav a {
  color: #333;
  text-decoration: none;
  font-size: 15px;
}
.nav a.router-link-active {
  color: #67c23a;
  font-weight: 500;
}
.actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.user-name {
  display: flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  color: #333;
  font-size: 14px;
}
.user-name:hover {
  color: var(--primary);
}
</style>
