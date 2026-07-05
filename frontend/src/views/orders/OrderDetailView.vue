<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getOrderDetail, cancelOrder, confirmOrder, payOrder, queryPayStatus } from '../../api/modules/order'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()

const order = ref(null)
const loading = ref(false)
let pollTimer = null

const statusTagType = {
  pending: 'warning',
  paid: 'primary',
  shipped: 'success',
  completed: 'info',
  cancelled: 'danger',
}

const statusLabel = {
  pending: '待付款', paid: '已付款', shipped: '已发货',
  completed: '已完成', cancelled: '已取消',
}

async function loadOrder() {
  loading.value = true
  try {
    order.value = await getOrderDetail(route.params.id)
    // 待付款时轮询支付状态
    if (order.value.status === 'pending') {
      startPolling()
    }
  } finally {
    loading.value = false
  }
}

function startPolling() {
  stopPolling()
  let elapsed = 0
  pollTimer = setInterval(async () => {
    elapsed += 3
    if (elapsed > 30) {
      stopPolling()
      return
    }
    try {
      const result = await queryPayStatus(route.params.id)
      if (result.paid) {
        stopPolling()
        ElMessage.success('支付成功！')
        loadOrder()
      }
    } catch (e) {}
  }, 3000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

async function handlePay() {
  try {
    const result = await payOrder(order.value.id)
    if (result.pay_url) {
      window.location.href = result.pay_url
    } else if (result.paid) {
      ElMessage.success('支付成功！')
      loadOrder()
    }
  } catch (e) {}
}

async function handleCancel() {
  try {
    await ElMessageBox.confirm('确定取消此订单吗？', '提示', { type: 'warning' })
    await cancelOrder(order.value.id)
    ElMessage.success('订单已取消')
    loadOrder()
  } catch (e) {}
}

async function handleConfirm() {
  try {
    await ElMessageBox.confirm('确认收到商品了吗？', '确认收货', { type: 'info' })
    await confirmOrder(order.value.id)
    ElMessage.success('已确认收货')
    loadOrder()
  } catch (e) {}
}

onMounted(loadOrder)
onUnmounted(stopPolling)
</script>

<template>
  <div class="order-detail-page" v-loading="loading">
    <template v-if="order">
      <!-- 订单状态 -->
      <el-card class="section-card">
        <div class="status-row">
          <el-tag :type="statusTagType[order.status]" size="large">
            {{ statusLabel[order.status] }}
          </el-tag>
          <span class="order-no">订单号：{{ order.order_no }}</span>
        </div>
        <div class="order-actions" v-if="order.status === 'pending' || order.status === 'shipped'">
          <el-button v-if="order.status === 'pending'" type="warning" size="large" @click="handlePay">去支付</el-button>
          <el-button v-if="order.status === 'pending'" type="danger" plain size="large" @click="handleCancel">取消订单</el-button>
          <el-button v-if="order.status === 'shipped'" type="success" size="large" @click="handleConfirm">确认收货</el-button>
        </div>
      </el-card>

      <!-- 收货信息 -->
      <el-card class="section-card">
        <template #header>收货信息</template>
        <div class="info-row"><span>收货地址</span><strong>{{ order.address }}</strong></div>
        <div class="info-row"><span>联系电话</span><strong>{{ order.phone }}</strong></div>
        <div class="info-row" v-if="order.remark"><span>备注</span><strong>{{ order.remark }}</strong></div>
        <div class="info-row"><span>下单时间</span><strong>{{ order.created_at }}</strong></div>
      </el-card>

      <!-- 商品明细 -->
      <el-card class="section-card">
        <template #header>商品明细</template>
        <div v-for="item in order.items" :key="item.id" class="order-item">
          <div class="item-name">{{ item.product_name }}</div>
          <div class="item-price">¥{{ item.unit_price }} × {{ item.quantity }}</div>
          <div class="item-subtotal">¥{{ item.subtotal }}</div>
        </div>
        <div class="total-row">
          订单总额：<span class="total-price">¥{{ order.total_amount }}</span>
        </div>
      </el-card>
    </template>

    <el-empty v-if="!loading && !order" description="订单不存在" />
  </div>
</template>

<style scoped>
.section-card {
  margin-bottom: 16px;
}
.status-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.order-no {
  color: #999;
  font-size: 13px;
}
.order-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}
.order-actions .el-button {
  min-width: 120px;
}
.info-row {
  display: flex;
  gap: 12px;
  padding: 6px 0;
}
.info-row span {
  color: #999;
  width: 80px;
  flex-shrink: 0;
}
.order-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}
.item-name {
  flex: 1;
}
.item-price {
  color: #666;
  font-size: 13px;
}
.item-subtotal {
  color: #f56c6c;
  font-weight: bold;
  width: 80px;
  text-align: right;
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

@media (max-width: 768px) {
  .order-detail { padding: 12px; }
  .order-item { flex-wrap: wrap; gap: 8px; }
  .order-actions .el-button { min-width: 0; }
}
</style>
