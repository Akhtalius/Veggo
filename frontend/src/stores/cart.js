import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as cartApi from '../api/modules/cart'

// 购物车 store：未登录用 localStorage，登录后通过 API 同步后端
const LOCAL_KEY = 'local_cart'

export const useCartStore = defineStore('cart', () => {
  const items = ref([])
  const loading = ref(false)

  const totalCount = computed(() =>
    items.value.reduce((sum, i) => sum + i.quantity, 0),
  )
  const selectedItems = computed(() => items.value.filter((i) => i.selected))
  const totalPrice = computed(() =>
    selectedItems.value.reduce((sum, i) => sum + i.price * i.quantity, 0),
  )

  // 从 localStorage 读取本地购物车
  function loadLocal() {
    const raw = localStorage.getItem(LOCAL_KEY)
    items.value = raw ? JSON.parse(raw) : []
  }

  // 持久化到 localStorage
  function saveLocal() {
    localStorage.setItem(LOCAL_KEY, JSON.stringify(items.value))
  }

  // 登录后从后端拉取购物车
  async function fetchRemote() {
    loading.value = true
    try {
      items.value = await cartApi.getCartList()
    } finally {
      loading.value = false
    }
  }

  // 本地添加（未登录时）
  function addLocal(product, quantity = 1) {
    const existing = items.value.find((i) => i.product_id === product.id)
    if (existing) {
      existing.quantity += quantity
    } else {
      items.value.push({
        product_id: product.id,
        name: product.name,
        price: Number(product.price),
        quantity,
        selected: true,
      })
    }
    saveLocal()
  }

  // 登录后合并本地购物车到后端
  async function mergeLocal() {
    const local = JSON.parse(localStorage.getItem(LOCAL_KEY) || '[]')
    if (local.length === 0) return
    await cartApi.mergeCart(local)
    localStorage.removeItem(LOCAL_KEY)
    await fetchRemote()
  }

  return { items, loading, totalCount, selectedItems, totalPrice,
    loadLocal, saveLocal, fetchRemote, addLocal, mergeLocal }
})
