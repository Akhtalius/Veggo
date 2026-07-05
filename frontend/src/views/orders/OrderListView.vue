<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getOrderList, cancelOrder, confirmOrder, payOrder, queryPayStatus } from '../../api/modules/order'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const orders = ref([])
const statusCounts = ref({})
const activeStatus = ref('')
const loading = ref(false)

const statusTabs = [
  { label: '全部', value: '' },
  { label: '待付款', value: 'pending' },
  { label: '已付款', value: 'paid' },
  { label: '已发货', value: 'shipped' },
  { label: '已完成', value: 'completed' },
  { label: '已取消', value: 'cancelled' },
]

const statusTagType = {
  pending: 'warning',
  paid: 'primary',
  shipped: 'success',
  completed: 'info',
  cancelled: 'danger',
}

async function loadOrders() {
  loading.value = true
  try {
    const params = {}
    if (activeStatus.value) params.status = activeStatus.value
    const data = await getOrderList(params)
    orders.value = data.results || []
    statusCounts.value = data.status_counts || {}
  } finally {
    loading.value = false
  }
}

function handleTabChange(status) {
  activeStatus.value = status
  loadOrders()
}

async function handleCancel(order) {
  try {
    await ElMessageBox.confirm('确定取消此订单吗？取消后库存将恢复', '提示', { type: 'warning' })
    await cancelOrder(order.id)
    ElMessage.success('订单已取消')
    loadOrders()
  } catch (e) {}
}

async function handleConfirm(order) {
  try {
    await ElMessageBox.confirm('确认收到商品了吗？', '确认收货', { type: 'info' })
    await confirmOrder(order.id)
    ElMessage.success('已确认收货')
    loadOrders()
  } catch (e) {}
}

async function handlePay(order) {
  try {
    const result = await payOrder(order.id)
    if (result.pay_url) {
      window.location.href = result.pay_url
    } else if (result.paid) {
      ElMessage.success('支付成功！')
      loadOrders()
    }
  } catch (e) {}
}

onMounted(loadOrders)
</script>

<template>
  <div class="order-list-page">
    <h2 class="page-title">我的订单</h2>

    <!-- 状态标签栏 -->
    <div class="status-tabs">
      <el-button
        v-for="tab in statusTabs"
        :key="tab.value"
        :type="activeStatus === tab.value ? 'primary' : 'default'"
        @click="handleTabChange(tab.value)"
      >
        {{ tab.label }}
        <el-badge v-if="statusCounts[tab.value]" :value="statusCounts[tab.value]" />
      </el-button>
    </div>

    <!-- 订单列表 -->
    <div v-loading="loading">
      <el-empty v-if="!loading && orders.length === 0" description="暂无订单" />

      <div v-for="order in orders" :key="order.id" class="order-card">
        <div class="order-header">
          <span class="order-no">订单号：{{ order.order_no }}</span>
          <el-tag :type="statusTagType[order.status]" size="small">
            {{ {pending:'待付款',paid:'已付款',shipped:'已发货',completed:'已完成',cancelled:'已取消'}[order.status] }}
          </el-tag>
        </div>
        <div class="order-body">
          <div class="order-info">
            <span>{{ order.item_count }} 件商品</span>
            <span class="order-total">¥{{ order.total_amount }}</span>
          </div>
          <div class="order-address">
            收货：{{ order.address }} · {{ order.phone }}
          </div>
        </div>
        <div class="order-actions">
          <el-button @click="router.push(`/orders/${order.id}`)">查看详情</el-button>
          <el-button v-if="order.status === 'pending'" type="warning" @click="handlePay(order)">
            去支付
          </el-button>
          <el-button v-if="order.status === 'pending'" type="danger" plain @click="handleCancel(order)">
            取消订单
          </el-button>
          <el-button v-if="order.status === 'shipped'" type="success" @click="handleConfirm(order)">
            确认收货
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 0 0 24px;
}
.status-tabs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 20px;
}
.order-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #f0f0f0;
}
.order-no {
  color: #999;
  font-size: 13px;
}
.order-body {
  margin-bottom: 12px;
}
.order-info {
  display: flex;
  gap: 16px;
  align-items: center;
  margin-bottom: 4px;
}
.order-total {
  color: #f56c6c;
  font-weight: bold;
  font-size: 18px;
}
.order-address {
  color: #666;
  font-size: 13px;
}
.order-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}
.order-actions .el-button {
  min-width: 96px;
}

@media (max-width: 768px) {
  .status-tabs { flex-wrap: wrap; gap: 6px; }
  .status-tabs .el-button { font-size: 12px; padding: 6px 10px; }
  .order-card { padding: 12px; }
  .order-header { flex-wrap: wrap; }
  .order-body { flex-direction: column; }
  .order-items { margin-bottom: 10px; }
  .order-actions { justify-content: flex-start; flex-wrap: wrap; }
}
</style>
