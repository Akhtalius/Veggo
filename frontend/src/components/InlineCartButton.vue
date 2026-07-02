<script setup>
import { computed } from 'vue'
import { Plus, Minus } from '@element-plus/icons-vue'
import { useCartStore } from '../stores/cart'
import { ElMessage } from 'element-plus'

const props = defineProps({
  product: { type: Object, required: true },
})

const cartStore = useCartStore()

// 当前商品在购物车中的数量（0 = 未加购）
const qty = computed(() => cartStore.getProductQuantity(props.product.id))

const inCart = computed(() => qty.value > 0)

async function handleAdd() {
  try {
    await cartStore.setProductQuantity(props.product, 1)
    ElMessage.success('已加入购物车')
  } catch (e) {
    // 错误已在拦截器提示
  }
}

async function handleChange(newVal) {
  if (newVal < 0) return
  try {
    await cartStore.setProductQuantity(props.product, newVal)
    if (newVal === 0) {
      ElMessage.success('已从购物车移除')
    }
  } catch (e) {
    // 错误已在拦截器提示
  }
}
</script>

<template>
  <!-- 未在购物车：显示加入按钮 -->
  <el-button
    v-if="!inCart"
    type="primary"
    size="small"
    round
    class="add-btn"
    @click="handleAdd"
  >
    <el-icon size="14"><Plus /></el-icon>
    加入购物车
  </el-button>

  <!-- 已在购物车：显示数量增减器 -->
  <div v-else class="inline-cart-control">
    <el-button
      size="small"
      circle
      class="qty-btn"
      @click="handleChange(qty - 1)"
    >
      <el-icon size="12"><Minus /></el-icon>
    </el-button>
    <span class="qty-display">{{ qty }}</span>
    <el-button
      size="small"
      circle
      type="primary"
      class="qty-btn"
      @click="handleChange(qty + 1)"
    >
      <el-icon size="12"><Plus /></el-icon>
    </el-button>
  </div>
</template>

<style scoped>
.add-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.inline-cart-control {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.qty-display {
  min-width: 24px;
  text-align: center;
  font-weight: bold;
  font-size: 15px;
  color: var(--text);
}
.qty-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
</style>
