import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as cartApi from '../api/modules/cart'
import { useUserStore } from './user'

const LOCAL_KEY = 'local_cart'

export const useCartStore = defineStore('cart', () => {
  const items = ref([])
  const selectedTotal = ref(0)
  const totalCount = ref(0)
  const loading = ref(false)

  // 未登录时从 localStorage 读取
  function loadLocal() {
    const raw = localStorage.getItem(LOCAL_KEY)
    items.value = raw ? JSON.parse(raw) : []
    totalCount.value = items.value.reduce((s, i) => s + i.quantity, 0)
    selectedTotal.value = items.value
      .filter((i) => i.selected)
      .reduce((s, i) => s + i.price * i.quantity, 0)
  }

  function saveLocal() {
    localStorage.setItem(LOCAL_KEY, JSON.stringify(items.value))
  }

  // 登录后从后端拉取
  async function fetchRemote() {
    loading.value = true
    try {
      const data = await cartApi.getCartList()
      items.value = data.items || []
      totalCount.value = data.total_count || 0
      selectedTotal.value = data.selected_total || 0
    } finally {
      loading.value = false
    }
  }

  // 未登录时本地加购
  function addLocal(product, quantity = 1) {
    const existing = items.value.find((i) => i.product_id === product.id)
    if (existing) {
      existing.quantity += quantity
    } else {
      items.value.push({
        product_id: product.id,
        name: product.name,
        price: Number(product.price),
        main_image: product.main_image || '',
        quantity,
        selected: true,
      })
    }
    saveLocal()
    loadLocal()
  }

  // 登录后远端加购
  async function addRemote(productId, quantity = 1) {
    await cartApi.addToCart(productId, quantity)
    await fetchRemote()
  }

  // 统一加购入口：根据登录状态选择本地或远端
  async function addToCart(product, quantity = 1) {
    const userStore = useUserStore()
    if (userStore.isLoggedIn) {
      await addRemote(product.id, quantity)
    } else {
      addLocal(product, quantity)
    }
  }

  // 登录后合并本地购物车
  async function mergeLocal() {
    const local = JSON.parse(localStorage.getItem(LOCAL_KEY) || '[]')
    if (local.length === 0) return
    try {
      await cartApi.mergeCart(local)
    } catch (e) {
      // 静默处理，不阻断登录
    }
    localStorage.removeItem(LOCAL_KEY)
    await fetchRemote()
  }

  // 修改数量（登录态）
  async function updateQuantity(id, quantity) {
    await cartApi.updateCartItem(id, { quantity })
    await fetchRemote()
  }

  // 修改选中状态（登录态）
  async function updateSelected(id, selected) {
    await cartApi.updateCartItem(id, { selected })
    await fetchRemote()
  }

  // 删除条目（登录态）
  async function removeItem(id) {
    await cartApi.deleteCartItem(id)
    await fetchRemote()
  }

  // 清空购物车（登录态）
  async function clear() {
    await cartApi.clearCart()
    await fetchRemote()
  }

  // 查询某商品在购物车中的当前数量（未在购物车返回 0）
  function getProductQuantity(productId) {
    const item = items.value.find((i) => {
      const id = i.product?.id || i.product_id
      return id === productId
    })
    return item ? item.quantity : 0
  }

  // 设置某商品的绝对数量（增/减/移除统一入口）
  // quantity=0 时移除，>0 时新建或更新
  async function setProductQuantity(product, quantity) {
    const userStore = useUserStore()
    if (userStore.isLoggedIn) {
      const existing = items.value.find((i) => {
        const id = i.product?.id || i.product_id
        return id === product.id
      })
      if (existing) {
        if (quantity === 0) {
          await cartApi.deleteCartItem(existing.id)
        } else {
          await cartApi.updateCartItem(existing.id, { quantity })
        }
      } else if (quantity > 0) {
        await cartApi.addToCart(product.id, quantity)
      }
      await fetchRemote()
    } else {
      // 未登录：操作 localStorage
      const local = items.value.find((i) => i.product_id === product.id)
      if (local) {
        if (quantity === 0) {
          items.value = items.value.filter((i) => i.product_id !== product.id)
        } else {
          local.quantity = quantity
        }
      } else if (quantity > 0) {
        items.value.push({
          product_id: product.id,
          name: product.name,
          price: Number(product.price),
          main_image: product.main_image || '',
          quantity,
          selected: true,
        })
      }
      saveLocal()
      loadLocal()
    }
  }

  return {
    items, selectedTotal, totalCount, loading,
    loadLocal, saveLocal, fetchRemote, addToCart, mergeLocal,
    updateQuantity, updateSelected, removeItem, clear,
    getProductQuantity, setProductQuantity,
  }
})
