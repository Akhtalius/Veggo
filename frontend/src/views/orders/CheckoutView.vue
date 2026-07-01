<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'
import { createOrder, payOrder, queryPayStatus } from '../../api/modules/order'

const router = useRouter()
const route = useRoute()
const cartStore = useCartStore()
const userStore = useUserStore()

const form = ref({ address: '', phone: '', remark: '' })
const loading = ref(false)

// 选中的购物车条目 ID
const selectedItemIds = computed(() =>
  (route.query.items || '').split(',').filter(Boolean).map(Number),
)

// 选中的商品明细
const selectedItems = computed(() => {
  return cartStore.items.filter((i) => {
    const id = i.id || i.product_id
    return selectedItemIds.value.includes(id) && (i.selected === undefined || i.selected)
  })
})

const totalPrice = computed(() =>
  selectedItems.value.reduce((sum, i) => {
    const price = Number(i.product?.price || i.price || 0)
    return sum + price * i.quantity
  }, 0),
)

onMounted(async () => {
  if (userStore.isLoggedIn) {
    await cartStore.fetchRemote()
  } else {
    cartStore.loadLocal()
  }
  // 预填手机号
  if (userStore.userInfo?.phone) {
    form.value.phone = userStore.userInfo.phone
  }
})

async function handleSubmitOrder() {
  if (!form.value.address.trim()) {
    ElMessage.warning('请填写收货地址')
    return
  }
  if (!form.value.phone.trim()) {
    ElMessage.warning('请填写联系电话')
    return
  }
  loading.value = true
  try {
    // cart_item_ids：登录态用后端 cart 条目 ID
    const cartItemIds = selectedItems.value
      .map((i) => i.id)
      .filter(Boolean)
    if (cartItemIds.length === 0) {
      ElMessage.error('没有可结算的商品')
      loading.value = false
      return
    }

    const order = await createOrder({
      cart_item_ids: cartItemIds,
      address: form.value.address,
      phone: form.value.phone,
      remark: form.value.remark,
    })

    ElMessage.success('订单创建成功，正在支付...')

    // 发起支付
    const payResult = await payOrder(order.id)
    if (payResult.pay_url) {
      // 跳转支付宝收银台
      window.location.href = payResult.pay_url
    } else if (payResult.paid) {
      // 模拟支付成功
      ElMessage.success('支付成功！')
      router.push(`/orders/${order.id}`)
    }
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="checkout-page">
    <h2 class="page-title">确认订单</h2>

    <!-- 商品清单 -->
    <el-card class="section-card">
      <template #header>商品清单</template>
      <div v-for="item in selectedItems" :key="item.id || item.product_id" class="checkout-item">
        <img v-if="item.product?.main_image || item.main_image" :src="item.product?.main_image || item.main_image" class="item-thumb" />
        <div v-else class="item-thumb-placeholder">{{ (item.product?.name || item.name || '?').charAt(0) }}</div>
        <div class="item-info">
          <span class="item-name">{{ item.product?.name || item.name }}</span>
          <span class="item-price">¥{{ item.product?.price || item.price }} × {{ item.quantity }}</span>
        </div>
        <span class="item-subtotal">¥{{ ((Number(item.product?.price || item.price)) * item.quantity).toFixed(2) }}</span>
      </div>
      <div class="total-row">
        合计：<span class="total-price">¥{{ totalPrice.toFixed(2) }}</span>
      </div>
    </el-card>

    <!-- 收货信息 -->
    <el-card class="section-card">
      <template #header>收货信息</template>
      <el-form :model="form" label-position="top">
        <el-form-item label="收货地址" required>
          <el-input v-model="form.address" placeholder="请输入详细收货地址" />
        </el-form-item>
        <el-form-item label="联系电话" required>
          <el-input v-model="form.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" placeholder="选填，如配送时间要求" />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 提交 -->
    <div class="submit-bar">
      <span class="submit-total">应付：<span class="total-price">¥{{ totalPrice.toFixed(2) }}</span></span>
      <el-button type="danger" size="large" :loading="loading" @click="handleSubmitOrder">
        提交订单并支付
      </el-button>
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 0 0 24px;
}
.section-card {
  margin-bottom: 16px;
}
.checkout-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}
.item-thumb, .item-thumb-placeholder {
  width: 50px;
  height: 50px;
  border-radius: 4px;
  object-fit: cover;
  flex-shrink: 0;
}
.item-thumb-placeholder {
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: #ccc;
}
.item-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.item-name {
  font-size: 14px;
}
.item-price {
  color: #999;
  font-size: 13px;
}
.item-subtotal {
  color: #f56c6c;
  font-weight: bold;
}
.total-row {
  text-align: right;
  padding: 12px 0;
  font-size: 16px;
}
.total-price {
  color: #f56c6c;
  font-size: 20px;
  font-weight: bold;
}
.submit-bar {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 20px;
  padding: 16px 0;
}
.submit-total {
  font-size: 16px;
}
</style>
