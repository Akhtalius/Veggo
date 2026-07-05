<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { Chart, BarController, CategoryScale, LinearScale, BarElement, RadarController, RadialLinearScale, PointElement, LineElement, Filler, DoughnutController, ArcElement, Tooltip, Legend } from 'chart.js'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { getCartNutrition } from '../../api/modules/nutrition'
import { ElMessage, ElMessageBox } from 'element-plus'

Chart.register(BarController, CategoryScale, LinearScale, BarElement, RadarController, RadialLinearScale, PointElement, LineElement, Filler, DoughnutController, ArcElement, Tooltip, Legend)

const router = useRouter()
const cartStore = useCartStore()
const userStore = useUserStore()

const loading = ref(false)
const nutrition = ref(null)

// Chart refs
const radarRef = ref(null)
const barRef = ref(null)
const donutRef = ref(null)
let radarChart = null
let barChart = null
let donutChart = null

const C = { protein: '#FF6B6B', fat: '#FFE66D', carbs: '#4ECDC4', fiber: '#95E1D3', calories: '#f56c6c' }
const DIET_GUIDE = { calories: 2000, protein: 60, fat: 60, carbs: 300, fiber: 25 }
const GUIDE_LABELS = { calories: '热量', protein: '蛋白质', fat: '脂肪', carbs: '碳水', fiber: '纤维' }
const GUIDE_UNITS = { calories: 'kcal', protein: 'g', fat: 'g', carbs: 'g', fiber: 'g' }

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

const hasNutrition = computed(() => nutrition.value && nutrition.value.has_nutrition)
const totals = computed(() => nutrition.value?.totals || { calories: 0, protein: 0, fat: 0, carbs: 0, fiber: 0 })

function initCharts() {
  nextTick(() => {
    initRadar()
    initCalorieBar()
    initEnergyDonut()
  })
}

function initRadar() {
  if (!radarRef.value || !hasNutrition.value) return
  if (radarChart) radarChart.destroy()

  const t = totals.value
  const keys = ['calories', 'protein', 'fat', 'carbs', 'fiber']
  const dataPct = keys.map(k => Math.min(Math.round(t[k] / DIET_GUIDE[k] * 100), 100))

  radarChart = new Chart(radarRef.value, {
    type: 'radar',
    data: {
      labels: keys.map((k, i) => `${GUIDE_LABELS[k]} ${dataPct[i]}%`),
      datasets: [{
        label: '本单营养',
        data: dataPct,
        backgroundColor: 'rgba(78, 205, 196, 0.2)',
        borderColor: '#4ECDC4',
        borderWidth: 2,
        pointBackgroundColor: '#4ECDC4',
      }, {
        label: '膳食指南 (100%)',
        data: [100, 100, 100, 100, 100],
        backgroundColor: 'rgba(200,200,200,0.05)',
        borderColor: '#ccc',
        borderWidth: 1,
        borderDash: [5, 5],
        pointRadius: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        tooltip: {
          callbacks: {
            label: (ctx) => {
              if (ctx.datasetIndex === 1) return '膳食指南推荐'
              const k = keys[ctx.dataIndex]
              return `${GUIDE_LABELS[k]}: ${t[k]} ${GUIDE_UNITS[k]} (${dataPct[ctx.dataIndex]}% NRV)`
            },
          },
        },
      },
      scales: { r: { min: 0, max: 100, ticks: { backdropColor: 'transparent', stepSize: 20 } } },
    },
  })
}

function initCalorieBar() {
  if (!barRef.value || !hasNutrition.value) return
  if (barChart) barChart.destroy()

  const items = (nutrition.value?.items || [])
    .filter(item => item.total_calories != null)
    .sort((a, b) => b.total_calories - a.total_calories)

  if (items.length === 0) return

  // 动态高度：每项 40px，最少 100px
  const barWrap = barRef.value?.parentElement
  if (barWrap) {
    barWrap.style.height = Math.max(items.length * 40, 100) + 'px'
  }

  barChart = new Chart(barRef.value, {
    type: 'bar',
    data: {
      labels: items.map(i => (i.name.length > 12 ? i.name.slice(0, 12) + '...' : i.name)),
      datasets: [{
        label: '热量 (kcal)',
        data: items.map(i => i.total_calories),
        backgroundColor: items.map((_, i) => {
          const colors = ['#ff6b6b', '#fe8282', '#f9a8a8', '#f5c0c0', '#f5d0d0']
          return colors[i] || colors[colors.length - 1]
        }),
        borderColor: '#f56c6c',
        borderWidth: 1,
        borderRadius: 4,
        maxBarThickness: 30,
      }],
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const item = items[ctx.dataIndex]
              return `${item.name}: 热量${item.total_calories}kcal (x${item.quantity})`
            },
          },
        },
      },
      scales: {
        x: { beginAtZero: true, title: { display: true, text: '热量 (kcal)' } },
        y: { ticks: { font: { size: 11 } } },
      },
    },
  })
}

function initEnergyDonut() {
  if (!donutRef.value || !hasNutrition.value) return
  if (donutChart) donutChart.destroy()

  const t = totals.value
  const pro = Math.round(t.protein * 4)
  const fa = Math.round(t.fat * 9)
  const ca = Math.round(t.carbs * 4)
  if (pro + fa + ca === 0) return

  donutChart = new Chart(donutRef.value, {
    type: 'doughnut',
    data: {
      labels: [`蛋白质 ${pro}kcal`, `脂肪 ${fa}kcal`, `碳水 ${ca}kcal`],
      datasets: [{ data: [pro, fa, ca], backgroundColor: [C.protein, C.fat, C.carbs], borderWidth: 0 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      cutout: '60%',
      plugins: {
        legend: { position: 'bottom', align: 'center', labels: { usePointStyle: true, boxWidth: 8, boxHeight: 8, padding: 14, font: { size: 11 } } },
      },
    },
  })
}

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
    initCharts()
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

        <!-- 营养看板 -->
        <div v-if="hasNutrition" class="nutrition-dashboard">
          <h3>营养分析 <span class="unit-hint">（每100g × 数量估算）</span></h3>
          <div class="dashboard-grid">
            <div class="dashboard-card">
              <h4>与膳食指南对比</h4>
              <div class="chart-wrap radar-wrap">
                <canvas ref="radarRef"></canvas>
              </div>
            </div>
            <div class="dashboard-card">
              <h4>供能比例</h4>
              <div class="chart-wrap donut-wrap">
                <canvas ref="donutRef"></canvas>
              </div>
            </div>
            <div class="dashboard-card dashboard-card-wide">
              <h4>商品热量排名</h4>
              <div class="chart-wrap bar-wrap">
                <canvas ref="barRef"></canvas>
              </div>
            </div>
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
  overflow-x: auto;
}
.cart-table-card :deep(.el-table__body-wrapper) {
  overflow-x: auto;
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

/* ── 营养看板 ── */
.nutrition-dashboard {
  margin-top: 24px;
  background: var(--card);
  border-radius: var(--radius-lg);
  padding: 24px;
  box-shadow: var(--shadow);
}
.nutrition-dashboard h3 {
  margin: 0 0 16px;
  font-size: 18px;
  color: var(--text);
}
.nutrition-dashboard .unit-hint {
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: normal;
}
.dashboard-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
.dashboard-card {
  background: #f9fafb;
  border-radius: 12px;
  padding: 16px;
}
.dashboard-card h4 {
  margin: 0 0 12px;
  font-size: 14px;
  color: var(--text);
}
.dashboard-card-wide {
  grid-column: 1 / -1;
}
.chart-wrap { display: flex; justify-content: center; align-items: center; }
.radar-wrap { width: 100%; max-width: 340px; height: 300px; margin: 0 auto; }
.donut-wrap { width: 190px; height: 210px; margin: 0 auto; }
.bar-wrap   { width: 100%; height: 200px; }
.chart-hint {
  margin-top: 10px;
  font-size: 11px;
  color: var(--text-secondary);
  text-align: center;
}

@media (max-width: 760px) {
  .dashboard-grid { grid-template-columns: 1fr; }
  .dashboard-card-wide { grid-column: auto; }
  .radar-wrap { height: 260px; }

  .checkout-bar {
    flex-direction: column;
    gap: 12px;
    padding: 12px 16px;
  }
  .left { width: 100%; justify-content: space-between; }
  .right { width: 100%; justify-content: space-between; }
  .total-price { font-size: 20px; }
  .product-cell { gap: 8px; }
  .cart-thumb, .cart-thumb-placeholder { width: 48px; height: 48px; }
}
</style>
