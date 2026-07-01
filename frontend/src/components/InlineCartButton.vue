<script setup>
import { computed } from 'vue'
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
  } catch (e) {}
}

async function handleChange(newVal) {
  if (newVal < 0) return
  try {
    if (newVal === 0) {
      await cartStore.setProductQuantity(props.product, 0)
      ElMessage.success('已从购物车移除')
    } else {
      await cartStore.setProductQuantity(props.product, newVal)
    }
  } catch (e) {}
}
</script>

<template>
  <!-- 未在购物车：显示加入按钮 -->
  <el-button
    v-if="!inCart"
    type="primary"
    size="small"
    round
    @click="handleAdd"
  >
    加入购物车
  </el-button>

  <!-- 已在购物车：显示数量增减器 -->
  <div v-else class="inline-cart-control">
    <el-button
      size="small"
      circle
      @click="handleChange(qty - 1)"
    >−</el-button>
    <span class="qty-display">{{ qty }}</span>
    <el-button
      size="small"
      circle
      type="primary"
      @click="handleChange(qty + 1)"
    >+</el-button>
  </div>
</template>

<style scoped>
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
  color: #333;
}
</style>
