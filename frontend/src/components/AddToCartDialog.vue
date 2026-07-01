<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useCartStore } from '../stores/cart'

const props = defineProps({
  visible: Boolean,
  product: { type: Object, default: null },
})
const emit = defineEmits(['update:visible'])

const cartStore = useCartStore()
const quantity = ref(1)
const loading = ref(false)

// 弹窗打开时重置数量
watch(() => props.visible, (val) => {
  if (val) quantity.value = 1
})

async function handleConfirm() {
  // 数量为 0 视为取消加购
  if (quantity.value === 0) {
    emit('update:visible', false)
    return
  }
  loading.value = true
  try {
    await cartStore.addToCart(props.product, quantity.value)
    ElMessage.success(`已加入购物车 x${quantity.value}`)
    emit('update:visible', false)
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="emit('update:visible', $event)"
    title="加入购物车"
    width="360px"
    :show-close="true"
  >
    <div v-if="product" class="dialog-content">
      <div class="product-preview">
        <img v-if="product.main_image" :src="product.main_image" :alt="product.name" />
        <div v-else class="img-placeholder">{{ product.name.charAt(0) }}</div>
        <div class="product-meta">
          <h4>{{ product.name }}</h4>
          <span class="price">¥{{ product.price }}</span>
        </div>
      </div>
      <div class="quantity-row">
        <span>数量</span>
        <el-input-number v-model="quantity" :min="0" :max="product.stock || 99" />
        <span class="hint" v-if="quantity === 0">数量为 0 将取消加购</span>
      </div>
    </div>
    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleConfirm">
        {{ quantity === 0 ? '确认取消' : '确认加购' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.dialog-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.product-preview {
  display: flex;
  gap: 12px;
  align-items: center;
}
.product-preview img,
.img-placeholder {
  width: 60px;
  height: 60px;
  border-radius: 6px;
  object-fit: cover;
  flex-shrink: 0;
}
.img-placeholder {
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #ccc;
}
.product-meta h4 {
  margin: 0 0 4px;
}
.price {
  color: #f56c6c;
  font-weight: bold;
  font-size: 16px;
}
.quantity-row {
  display: flex;
  align-items: center;
  gap: 16px;
}
.hint {
  color: #e6a23c;
  font-size: 13px;
}
</style>
