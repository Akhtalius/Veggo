<script setup>
import { ref, watch, computed } from 'vue'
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

// 当前商品在购物车中的已有数量
const existingQty = computed(() => {
  if (!props.product) return 0
  return cartStore.getProductQuantity(props.product.id)
})

// 弹窗打开时：已有数量作为初始值，没有则为 1
watch(() => props.visible, (val) => {
  if (val && props.product) {
    const current = cartStore.getProductQuantity(props.product.id)
    quantity.value = current > 0 ? current : 1
  }
})

async function handleConfirm() {
  if (!props.product) return
  loading.value = true
  try {
    const target = quantity.value
    if (target === 0) {
      // 数量减到 0：从购物车移除
      await cartStore.setProductQuantity(props.product.id, 0)
      ElMessage.success('已从购物车移除')
    } else {
      // 设置为绝对数量
      await cartStore.setProductQuantity(props.product.id, target)
      ElMessage.success(`购物车数量已更新为 ${target}`)
    }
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
    width="380px"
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

      <div v-if="existingQty > 0" class="existing-info">
        <el-tag type="warning" size="small">购物车已有 {{ existingQty }} 件</el-tag>
      </div>

      <div class="quantity-row">
        <span>数量</span>
        <el-input-number v-model="quantity" :min="0" :max="product.stock || 99" />
        <span class="hint" v-if="quantity === 0">数量为 0 将从购物车移除</span>
      </div>
    </div>

    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleConfirm">
        {{ quantity === 0 ? '确认移除' : '确认' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.dialog-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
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
.existing-info {
  padding: 8px 12px;
  background: #fdf6ec;
  border-radius: 6px;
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
