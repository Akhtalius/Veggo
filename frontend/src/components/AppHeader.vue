<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ShoppingCart, ArrowDown, House, Goods, MagicStick } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import { useCartStore } from '../stores/cart'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()

const mobileMenuOpen = ref(false)

function closeMenu() { mobileMenuOpen.value = false }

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
      <div class="logo" @click="router.push('/'); closeMenu()">
        <img src="/favicon.png" class="logo-icon" alt="Veggo" />
        <span>Veggo</span>
      </div>

      <!-- 桌面导航 -->
      <nav class="nav desktop-nav">
        <RouterLink v-for="item in navItems" :key="item.to" :to="item.to">
          <el-icon size="16"><component :is="item.icon" /></el-icon>
          {{ item.label }}
        </RouterLink>
      </nav>

      <div class="actions desktop-actions">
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

      <!-- 移动端汉堡按钮 -->
      <div class="mobile-toggle" :class="{ open: mobileMenuOpen }" @click="mobileMenuOpen = !mobileMenuOpen">
        <el-badge :value="cartCount" :hidden="cartCount === 0" :max="99" class="cart-badge">
          <el-icon size="20"><ShoppingCart /></el-icon>
        </el-badge>
        <span class="hamburger"><span></span><span></span><span></span></span>
      </div>
    </div>

    <!-- 移动端侧滑菜单 -->
    <Transition name="slide">
      <div v-if="mobileMenuOpen" class="mobile-menu" @click.self="closeMenu">
        <nav class="mobile-nav">
          <RouterLink
            v-for="item in navItems" :key="item.to" :to="item.to"
            class="mobile-nav-link" @click="closeMenu"
          >
            <el-icon size="18"><component :is="item.icon" /></el-icon>
            {{ item.label }}
          </RouterLink>
        </nav>
        <div class="mobile-actions">
          <template v-if="!userStore.isLoggedIn">
            <el-button type="primary" round block @click="router.push('/login'); closeMenu()">登录</el-button>
            <el-button round block @click="router.push('/register'); closeMenu()">注册</el-button>
          </template>
          <template v-else>
            <el-button round block @click="router.push('/orders'); closeMenu()">我的订单</el-button>
            <el-button round block @click="router.push('/profile'); closeMenu()">个人中心</el-button>
            <el-button type="danger" round block @click="userStore.clearToken(); closeMenu()">退出登录</el-button>
          </template>
        </div>
      </div>
    </Transition>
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
  width: 30px;
  height: 30px;
  object-fit: contain;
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

/* ── 移动端 ── */
.mobile-toggle {
  display: none;
  align-items: center;
  gap: 10px;
}
.hamburger {
  display: flex;
  flex-direction: column;
  gap: 4px;
  cursor: pointer;
  padding: 4px;
}
.hamburger span {
  display: block;
  width: 22px;
  height: 2px;
  background: var(--text);
  border-radius: 2px;
  transition: all 0.3s;
}
.mobile-toggle.open .hamburger span:nth-child(1) { transform: rotate(45deg) translate(4px, 4px); }
.mobile-toggle.open .hamburger span:nth-child(2) { opacity: 0; }
.mobile-toggle.open .hamburger span:nth-child(3) { transform: rotate(-45deg) translate(4px, -4px); }

.mobile-menu {
  position: fixed;
  top: 65px;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--card);
  z-index: 99;
  padding: 16px 20px;
  overflow-y: auto;
}
.mobile-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 24px;
}
.mobile-nav-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  border-radius: 12px;
  color: var(--text);
  text-decoration: none;
  font-size: 16px;
  transition: background 0.2s;
}
.mobile-nav-link:hover,
.mobile-nav-link.router-link-active {
  background: var(--primary-light);
  color: var(--primary);
}
.mobile-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.slide-enter-active,
.slide-leave-active {
  transition: transform 0.3s ease, opacity 0.3s ease;
}
.slide-enter-from,
.slide-leave-to {
  transform: translateX(-20px);
  opacity: 0;
}

@media (max-width: 768px) {
  .desktop-nav,
  .desktop-actions {
    display: none;
  }
  .mobile-toggle {
    display: flex;
  }
  .header-inner {
    padding: 0 12px;
  }
  .logo {
    margin-right: 0;
    font-size: 18px;
  }
  .logo-icon {
    font-size: 22px;
  }
}
</style>
