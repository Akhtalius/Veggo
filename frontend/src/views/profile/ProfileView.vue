<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Document, ShoppingCart, Camera, Loading } from '@element-plus/icons-vue'
import { useUserStore } from '../../stores/user'
import { getFavorites, toggleFavorite } from '../../api/modules/favorite'
import { updateAvatar, sendSmsCode, bindPhone } from '../../api/modules/user'

const router = useRouter()
const userStore = useUserStore()
const favorites = ref([])
const loading = ref(false)
const uploading = ref(false)
const fileInput = ref(null)

const showBindDialog = ref(false)
const bindPhoneNo = ref('')
const bindCode = ref('')
const smsSending = ref(false)
const smsCountdown = ref(0)
const bindSubmitting = ref(false)

const avatarUrl = computed(() => {
  return userStore.userInfo?.avatar || ''
})

async function loadFavorites() {
  if (!userStore.isLoggedIn) return
  loading.value = true
  try {
    favorites.value = await getFavorites()
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    loading.value = false
  }
}

async function handleRemoveFav(fav) {
  try {
    await toggleFavorite(fav.product.id)
    ElMessage.success('已取消收藏')
    favorites.value = favorites.value.filter((f) => f.id !== fav.id)
  } catch (e) {
    // 错误已在拦截器提示
  }
}

function triggerFileInput() {
  fileInput.value?.click()
}

async function handleFileChange(event) {
  const file = event.target.files?.[0]
  if (!file) return

  // 前端简单校验
  const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!allowedTypes.includes(file.type)) {
    ElMessage.warning('仅支持 JPG/PNG/GIF/WebP 图片')
    return
  }
  if (file.size > 2 * 1024 * 1024) {
    ElMessage.warning('图片大小不能超过 2MB')
    return
  }

  uploading.value = true
  try {
    const result = await updateAvatar(file)
    userStore.updateUserAvatar(result.avatar)
    ElMessage.success(result.detail || '头像上传成功')
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    uploading.value = false
    if (fileInput.value) {
      fileInput.value.value = ''
    }
  }
}

const quickLinks = [
  { label: '我的订单', icon: Document, to: '/orders' },
  { label: '购物车', icon: ShoppingCart, to: '/cart' },
]

async function handleSendSms() {
  if (!/^1[3-9]\d{9}$/.test(bindPhoneNo.value)) {
    ElMessage.warning('请输入正确的手机号')
    return
  }
  smsSending.value = true
  try {
    await sendSmsCode(bindPhoneNo.value)
    ElMessage.success('验证码已发送')
    smsCountdown.value = 60
    const timer = setInterval(() => {
      smsCountdown.value--
      if (smsCountdown.value <= 0) {
        clearInterval(timer)
      }
    }, 1000)
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    smsSending.value = false
  }
}

async function handleBindPhone() {
  if (!bindCode.value) {
    ElMessage.warning('请输入验证码')
    return
  }
  bindSubmitting.value = true
  try {
    await bindPhone({ phone: bindPhoneNo.value, code: bindCode.value })
    ElMessage.success('手机号绑定成功')
    showBindDialog.value = false
    bindPhoneNo.value = ''
    bindCode.value = ''
    smsCountdown.value = 0
    await userStore.fetchUserInfo()
  } catch (e) {
    // 错误已在拦截器提示
  } finally {
    bindSubmitting.value = false
  }
}

function openBindDialog() {
  bindPhoneNo.value = ''
  bindCode.value = ''
  smsCountdown.value = 0
  showBindDialog.value = true
}

onMounted(loadFavorites)
</script>

<template>
  <div class="profile-page">
    <h2 class="page-title">个人中心</h2>

    <!-- 用户信息 -->
    <el-card class="user-card" shadow="hover">
      <div class="user-info">
        <div class="avatar-wrap" @click="triggerFileInput">
          <img v-if="avatarUrl" :src="avatarUrl" class="avatar-img" alt="头像" />
          <div v-else class="avatar-placeholder">{{ (userStore.userInfo?.nickname || '?').charAt(0) }}</div>
          <div class="avatar-mask">
            <el-icon><Camera /></el-icon>
            <span>更换头像</span>
          </div>
          <el-icon v-if="uploading" class="upload-loading"><Loading /></el-icon>
        </div>
        <input
          ref="fileInput"
          type="file"
          accept="image/jpeg,image/png,image/gif,image/webp"
          class="hidden-input"
          @change="handleFileChange"
        />
        <div class="user-text">
          <h3>{{ userStore.userInfo?.nickname || userStore.userInfo?.username }}</h3>
          <p class="info-text">
            {{ userStore.userInfo?.phone || '未绑定手机号' }}
            <el-button
              v-if="userStore.isLoggedIn"
              link type="primary" size="small"
              @click="openBindDialog"
            >{{ userStore.userInfo?.phone ? '换绑' : '绑定' }}</el-button>
          </p>
        </div>
      </div>
    </el-card>

    <!-- 快捷入口 -->
    <el-card class="quick-card" shadow="hover">
      <div class="quick-links">
        <div
          v-for="link in quickLinks" :key="link.label"
          class="quick-item" @click="router.push(link.to)"
        >
          <div class="quick-icon">
            <el-icon size="22"><component :is="link.icon" /></el-icon>
          </div>
          <span>{{ link.label }}</span>
        </div>
      </div>
    </el-card>

    <!-- 我的收藏 -->
    <el-card class="fav-card" shadow="hover">
      <template #header>
        <div class="fav-header">
          <span>我的收藏（{{ favorites.length }}）</span>
          <el-button text type="primary" size="small" @click="router.push('/products')">去逛逛</el-button>
        </div>
      </template>
      <div v-loading="loading">
        <el-empty v-if="!loading && favorites.length === 0" description="暂无收藏" />

        <div v-for="fav in favorites" :key="fav.id" class="fav-item">
          <div class="fav-left" @click="router.push(`/products/${fav.product.id}`)">
            <img v-if="fav.product.main_image" :src="fav.product.main_image" class="fav-thumb" />
            <div v-else class="fav-thumb-placeholder">{{ fav.product.name.charAt(0) }}</div>
            <div class="fav-info">
              <span class="fav-name">{{ fav.product.name }}</span>
              <span class="fav-price">¥{{ fav.product.price }}</span>
            </div>
          </div>
          <div class="fav-actions">
            <el-button type="danger" size="small" plain round @click="handleRemoveFav(fav)">取消收藏</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 绑定手机号弹窗 -->
    <el-dialog v-model="showBindDialog" title="绑定手机号" width="380px" :close-on-click-modal="false">
      <el-form label-position="top">
        <el-form-item label="手机号">
          <el-input v-model="bindPhoneNo" placeholder="请输入手机号" maxlength="11" />
        </el-form-item>
        <el-form-item label="验证码">
          <div class="sms-row">
            <el-input v-model="bindCode" placeholder="输入验证码" maxlength="6" />
            <el-button
              type="primary" :loading="smsSending" :disabled="smsCountdown > 0"
              @click="handleSendSms"
            >{{ smsCountdown > 0 ? `${smsCountdown}s` : '发送验证码' }}</el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBindDialog = false">取消</el-button>
        <el-button type="primary" :loading="bindSubmitting" @click="handleBindPhone">确认绑定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.page-title {
  margin: 0 0 24px;
  color: var(--text);
  font-size: 22px;
  font-weight: 600;
}
.user-card, .quick-card, .fav-card {
  margin-bottom: 18px;
  border-radius: var(--radius-lg);
}
.user-info {
  display: flex;
  gap: 18px;
  align-items: center;
}
.avatar-wrap {
  position: relative;
  width: 80px;
  height: 80px;
  border-radius: 50%;
  cursor: pointer;
  overflow: hidden;
  flex-shrink: 0;
  box-shadow: var(--shadow);
}
.avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.avatar-placeholder {
  width: 100%;
  height: 100%;
  background: linear-gradient(135deg, var(--primary), var(--primary-dark));
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  font-weight: bold;
}
.avatar-mask {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  color: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.2s;
  font-size: 12px;
}
.avatar-wrap:hover .avatar-mask {
  opacity: 1;
}
.upload-loading {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.7);
  color: var(--primary);
  font-size: 24px;
}
.hidden-input {
  display: none;
}
.user-text h3 {
  margin: 0 0 6px;
  font-size: 20px;
  color: var(--text);
}
.info-text {
  color: var(--text-secondary);
  margin: 0;
  font-size: 14px;
}
.quick-links {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 16px;
}
.quick-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 18px 10px;
  border-radius: var(--radius);
  cursor: pointer;
  transition: all 0.2s;
  background: var(--bg);
}
.quick-item:hover {
  background: var(--primary-light);
  transform: translateY(-2px);
}
.quick-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--card);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow);
}
.fav-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}
.fav-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 0;
  border-bottom: 1px solid var(--border);
}
.fav-item:last-child {
  border-bottom: none;
}
.fav-left {
  display: flex;
  align-items: center;
  gap: 14px;
  cursor: pointer;
  flex: 1;
}
.fav-thumb, .fav-thumb-placeholder {
  width: 68px;
  height: 68px;
  border-radius: 10px;
  object-fit: cover;
  flex-shrink: 0;
}
.fav-thumb-placeholder {
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  color: #ccc;
}
.fav-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.fav-name {
  font-size: 15px;
  color: var(--text);
  font-weight: 500;
}
.fav-name:hover {
  color: var(--primary);
}
.fav-price {
  color: #f56c6c;
  font-weight: bold;
  font-size: 16px;
}
.fav-actions {
  flex-shrink: 0;
}
.sms-row {
  display: flex;
  gap: 10px;
}
.sms-row .el-input {
  flex: 1;
}
.sms-row .el-button {
  flex-shrink: 0;
}

@media (max-width: 768px) {
  .profile-page { padding: 0; }
  .user-card { flex-direction: column; text-align: center; }
  .quick-links { grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .fav-item { flex-direction: column; align-items: flex-start; gap: 8px; }
}
</style>
