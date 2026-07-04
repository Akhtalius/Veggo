import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  { path: '/', name: 'home', component: () => import('../views/products/HomeView.vue') },
  { path: '/login', name: 'login', component: () => import('../views/auth/LoginView.vue'), meta: { guestOnly: true } },
  { path: '/register', name: 'register', component: () => import('../views/auth/RegisterView.vue'), meta: { guestOnly: true } },
  { path: '/weibo/callback', name: 'weibo-callback', component: () => import('../views/auth/WeiboCallbackView.vue') },
  { path: '/qq/callback', name: 'qq-callback', component: () => import('../views/auth/QQCallbackView.vue') },
  { path: '/products', name: 'products', component: () => import('../views/products/ProductListView.vue') },
  { path: '/products/:id', name: 'product-detail', component: () => import('../views/products/ProductDetailView.vue') },
  { path: '/cart', name: 'cart', component: () => import('../views/cart/CartView.vue'), meta: { requiresAuth: true } },
  { path: '/checkout', name: 'checkout', component: () => import('../views/orders/CheckoutView.vue'), meta: { requiresAuth: true } },
  { path: '/orders', name: 'orders', component: () => import('../views/orders/OrderListView.vue'), meta: { requiresAuth: true } },
  { path: '/orders/:id', name: 'order-detail', component: () => import('../views/orders/OrderDetailView.vue'), meta: { requiresAuth: true } },
  { path: '/ai', name: 'ai', component: () => import('../views/ai/AiRecipeView.vue') },
  { path: '/profile', name: 'profile', component: () => import('../views/profile/ProfileView.vue'), meta: { requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫：鉴权与 guest-only 页面保护
router.beforeEach((to) => {
  const userStore = useUserStore()
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && userStore.isLoggedIn) {
    return { name: 'home' }
  }
})

export default router
