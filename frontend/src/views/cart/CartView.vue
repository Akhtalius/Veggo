<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { getCartNutrition } from '../../api/modules/nutrition'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const cartStore = useCartStore()
const userStore = useUserStore()

const loading = ref(false)
const nutrition = ref(null)

const NUTRITION_LABELS = { calories: '热量', protein: '蛋白质', fat: '脂肪', carbs: '碳水', fiber: '纤维' }
const NUTRITION_UNITS = { calories: 'kcal', protein: 'g', fat: 'g', carbs: 'g', fiber: 'g' }

// 购物车条目（统一格式：登录态来自后端，未登录来自 localStorage）
const displayItems = computed(() => {
  if (userStore.isLoggedIn) {
    return cartStore.items.map((item) => ({
      id: item.id,
      cart_id: item.id,
      product_id: item.product?.id || item.product_id,
      name: item.product?.name || item.name,
      price: Number(item.product?.price || item.price),
      main_image: item.product?.main_image || item.main_image || '',
      quantity: item.quantity,
      selected: item.selected,
      subtotal: item.subtotal || Number(item.product?.price || item.price) * item.quantity,
    }))
  }
  return cartStore.items.map((item) => ({
    id: item.product_id,
    cart_id: null,
    product_id: item.product_id,
    name: item.name,
    price: item.price,
    main_image: item.main_image || '',
    quantity: item.quantity,
    selected: item.selected,
    subtotal: item.price * item.quantity,
  }))
})

const allSelected = computed({
  get: () => displayItems.value.length > 0 && displayItems.value.every((i) => i.selected),
  set: (val) => {
    if (userStore.isLoggedIn) {
      displayItems.value.forEach((i) => cartStore.updateSelected(i.cart_id, val))
    } else {
      cartStore.items.forEach((i) => { i.selected = val })
      cartStore.saveLocal()
      cartStore.loadLocal()
    }
  },
})

const selectedTotalPrice = computed(() =>
  displayItems.value
    .filter((i) => i.selected)
    .reduce((sum, i) => sum + Number(i.subtotal), 0),
)

const selectedCount = computed(() =>
  displayItems.value.filter((i) => i.selected).length,
)

async function loadCart() {
  loading.value = true
  try {
    if (userStore.isLoggedIn) {
      await cartStore.fetchRemote()
      try { nutrition.value = await getCartNutrition() } catch (e) { nutrition.value = null }
    } else {
      cartStore.loadLocal()
      nutrition.value = null
    }
  } finally {
    loading.value = false
  }
}

async function handleChangeQuantity(item, newQty) {
  if (newQty < 1) return
  if (userStore.isLoggedIn) {
    try {
      await cartStore.updateQuantity(item.cart_id, newQty)
    } catch (e) {
      // 错误已在拦截器提示
    }
  } else {
    const local = cartStore.items.find((i) => i.product_id === item.product_id)
    if (local) {
      local.quantity = newQty
      cartStore.saveLocal()
      cartStore.loadLocal()
    }
  }
}

async function handleToggleSelected(item) {
  if (userStore.isLoggedIn) {
    try {
      await cartStore.updateSelected(item.cart_id, !item.selected)
    } catch (e) {
      // 错误已在拦截器提示
    }
  } else {
    const local = cartStore.items.find((i) => i.product_id === item.product_id)
    if (local) {
      local.selected = !local.selected
      cartStore.saveLocal()
      cartStore.loadLocal()
    }
  }
}

async function handleRemove(item) {
  try {
    await ElMessageBox.confirm(`确定从购物车中删除"${item.name}"吗？`, '提示', {
      type: 'warning',
    })
    if (userStore.isLoggedIn) {
      await cartStore.removeItem(item.cart_id)
    } else {
      cartStore.items = cartStore.items.filter((i) => i.product_id !== item.product_id)
      cartStore.saveLocal()
      cartStore.loadLocal()
    }
    ElMessage.success('已删除')
  } catch (e) {
    // 用户取消
  }
}

async function handleClear() {
  try {
    await ElMessageBox.confirm('确定清空购物车吗？', '警告', { type: 'warning' })
    if (userStore.isLoggedIn) {
      await cartStore.clear()
    } else {
      cartStore.items = []
      cartStore.saveLocal()
      cartStore.loadLocal()
    }
    ElMessage.success('已清空')
  } catch (e) {
    // 用户取消
  }
}

function handleCheckout() {
  if (selectedCount.value === 0) {
    ElMessage.warning('请选择要结算的商品')
    return
  }
  const selectedIds = displayItems.value
    .filter((i) => i.selected)
    .map((i) => i.cart_id || i.id)
  router.push({ name: 'checkout', query: { items: selectedIds.join(',') } })
}

onMounted(loadCart)
</script>

<template>
  <div class="cart-page">
    <h2 class="page-title">购物车</h2>

    <div v-loading="loading">
      <!-- 空购物车 -->
      <el-empty v-if="displayItems.length === 0" description="购物车空空如也">
        <el-button type="primary" round @click="router.push('/products')">去逛逛</el-button>
      </el-empty>

      <!-- 购物车列表 -->
      <template v-else>
        <el-card class="cart-table-card" shadow="hover">
          <el-table :data="displayItems" style="width: 100%" row-key="id">
            <el-table-column width="50">
              <template #default="{ row }">
                <el-checkbox :model-value="row.selected" @change="handleToggleSelected(row)" />
              </template>
            </el-table-column>

            <el-table-column label="商品" min-width="300">
              <template #default="{ row }">
                <div class="product-cell" @click="router.push(`/products/${row.product_id}`)">
                  <img v-if="row.main_image" :src="row.main_image" :alt="row.name" class="cart-thumb" />
                  <div v-else class="cart-thumb-placeholder">{{ row.name.charAt(0) }}</div>
                  <span class="product-name">{{ row.name }}</span>
                </div>
              </template>
            </el-table-column>

            <el-table-column label="单价" width="100">
              <template #default="{ row }">
                <span class="price">¥{{ row.price }}</span>
              </template>
            </el-table-column>

            <el-table-column label="数量" width="140">
              <template #default="{ row }">
                <el-input-number
                  :model-value="row.quantity"
                  :min="1"
                  size="small"
                  @change="(val) => handleChangeQuantity(row, val)"
                />
              </template>
            </el-table-column>

            <el-table-column label="小计" width="100">
              <template #default="{ row }">
                <span class="price">¥{{ Number(row.subtotal).toFixed(2) }}</span>
              </template>
            </el-table-column>

            <el-table-column label="操作" width="80">
              <template #default="{ row }">
                <el-button text type="danger" @click="handleRemove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 营养汇总 -->
        <div v-if="nutrition && nutrition.has_nutrition" class="nutrition-bar">
          <h4>营养分析 <span class="unit-hint">（每100g × 数量估算）</span></h4>
          <div class="nutrition-tags">
            <span v-for="(val, key) in nutrition.totals" :key="key" class="nutri-tag">
              {{ NUTRITION_LABELS[key] }} <strong>{{ val }}</strong> {{ NUTRITION_UNITS[key] }}
            </span>
          </div>
        </div>

        <!-- 结算栏 -->
        <div class="checkout-bar">
          <div class="left">
            <el-checkbox v-model="allSelected">全选</el-checkbox>
            <el-button text type="danger" @click="handleClear">清空购物车</el-button>
          </div>
          <div class="right">
            <span class="summary">
              已选 <strong>{{ selectedCount }}</strong> 件，合计：
              <span class="total-price">¥{{ selectedTotalPrice.toFixed(2) }}</span>
            </span>
            <el-button type="danger" size="large" round :disabled="selectedCount === 0" @click="handleCheckout">
              去结算
            </el-button>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 0 0 24px;
  color: var(--text);
  font-size: 22px;
  font-weight: 600;
}
.cart-table-card {
  border-radius: var(--radius-lg);
}
.product-cell {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
}
.cart-thumb {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  object-fit: cover;
}
.cart-thumb-placeholder {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #ccc;
}
.product-name:hover {
  color: var(--primary);
}
.price {
  color: #f56c6c;
  font-weight: bold;
}
.checkout-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  background: var(--card);
  border-radius: var(--radius);
  margin-top: 16px;
  position: sticky;
  bottom: 12px;
  box-shadow: var(--shadow-hover);
}
.left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.right {
  display: flex;
  align-items: center;
  gap: 20px;
}
.summary strong {
  color: var(--primary);
}
.total-price {
  color: #f56c6c;
  font-size: 24px;
  font-weight: bold;
}

/* ── 营养汇总 ── */
.nutrition-bar {
  margin-top: 16px;
  background: var(--card);
  border-radius: var(--radius);
  padding: 16px 24px;
  box-shadow: var(--shadow);
}
.nutrition-bar h4 {
  margin: 0 0 12px;
  font-size: 15px;
  color: var(--text);
}
.nutrition-bar .unit-hint {
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: normal;
}
.nutrition-tags {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.nutri-tag {
  padding: 6px 14px;
  background: #f0f9eb;
  border-radius: 20px;
  font-size: 13px;
  color: var(--text);
}
.nutri-tag strong {
  color: var(--primary);
}
</style>
