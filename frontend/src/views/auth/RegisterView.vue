<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../../stores/user'
import { useCartStore } from '../../stores/cart'
import { registerUser, getWeiboAuthorizeUrl, sendSmsCode, smsRegister, getQQAuthorizeUrl } from '../../api/modules/user'

const router = useRouter()
const userStore = useUserStore()
const cartStore = useCartStore()

const activeTab = ref('username')
const loading = ref(false)
const smsSending = ref(false)
const smsCountdown = ref(0)

// 用户名注册表单
const pwdFormRef = ref()
const pwdForm = reactive({ username: '', password: '', nickname: '', phone: '' })
const pwdRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度 3-20 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码至少 8 位，需包含字母和数字', trigger: 'blur' },
  ],
}

// 手机号注册表单（验证码注册，也设密码）
const smsFormRef = ref()
const smsForm = reactive({ phone: '', code: '', password: '', nickname: '' })
const smsRules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
  code: [{ required: true, message: '请输入验证码', trigger: 'blur' }],
  password: [
    { required: true, message: '请设置密码', trigger: 'blur' },
    { min: 8, message: '密码至少 8 位，需包含字母和数字', trigger: 'blur' },
  ],
}

async function afterAuthSuccess() {
  await userStore.fetchUserInfo()
  await cartStore.mergeLocal().catch(() => {})
  ElMessage.success('注册成功')
  router.push('/')
}

async function handleUsernameRegister() {
  await pwdFormRef.value.validate()
  loading.value = true
  try {
    const data = await registerUser(pwdForm)
    userStore.setToken(data.access)
    localStorage.setItem('refresh_token', data.refresh)
    await afterAuthSuccess()
  } catch (e) {
    // 错误已在 axios 拦截器统一提示
  } finally {
    loading.value = false
  }
}

async function handleSendSms() {
  await smsFormRef.value.validateField('phone')
  smsSending.value = true
  try {
    await sendSmsCode(smsForm.phone)
    ElMessage.success('验证码已发送（开发环境固定为 123456）')
    smsCountdown.value = 60
    const timer = setInterval(() => {
      smsCountdown.value--
      if (smsCountdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch (e) {
    // 错误已在 axios 拦截器统一提示
  } finally {
    smsSending.value = false
  }
}

async function handleSmsRegister() {
  await smsFormRef.value.validate()
  loading.value = true
  try {
    const data = await smsRegister(smsForm)
    userStore.setToken(data.access)
    localStorage.setItem('refresh_token', data.refresh)
    await afterAuthSuccess()
  } catch (e) {
    // 错误已在 axios 拦截器统一提示
  } finally {
    loading.value = false
  }
}

async function handleWeiboLogin() {
  try {
    const data = await getWeiboAuthorizeUrl()
    window.location.href = data.authorize_url
  } catch (e) {
    // 错误已在拦截器提示
  }
}

async function handleQQLogin() {
  try {
    const data = await getQQAuthorizeUrl()
    window.location.href = data.authorize_url
  } catch (e) {
    // 错误已在拦截器提示
  }
}
</script>

<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <h2 class="auth-title">注册</h2>
      <el-tabs v-model="activeTab" stretch>
        <!-- 用户名注册 -->
        <el-tab-pane label="用户名注册" name="username">
          <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-position="top" @submit.prevent="handleUsernameRegister">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="pwdForm.username" placeholder="请输入用户名" />
            </el-form-item>
            <el-form-item label="密码" prop="password">
              <el-input v-model="pwdForm.password" type="password" show-password placeholder="至少 8 位，含字母和数字" />
            </el-form-item>
            <el-form-item label="昵称（可选）" prop="nickname">
              <el-input v-model="pwdForm.nickname" placeholder="留空则默认为用户名" />
            </el-form-item>
            <el-form-item label="手机号（可选）" prop="phone">
              <el-input v-model="pwdForm.phone" placeholder="请输入手机号" />
            </el-form-item>
            <el-button type="primary" class="auth-submit" :loading="loading" @click="handleUsernameRegister">注册</el-button>
          </el-form>
        </el-tab-pane>

        <!-- 手机号注册（验证码 + 密码） -->
        <el-tab-pane label="手机号注册" name="sms">
          <el-form ref="smsFormRef" :model="smsForm" :rules="smsRules" label-position="top" @submit.prevent="handleSmsRegister">
            <el-form-item label="手机号" prop="phone">
              <el-input v-model="smsForm.phone" placeholder="请输入手机号" />
            </el-form-item>
            <el-form-item label="验证码" prop="code">
              <div class="sms-row">
                <el-input v-model="smsForm.code" placeholder="请输入验证码" />
                <el-button :disabled="smsCountdown > 0" :loading="smsSending" @click="handleSendSms">
                  {{ smsCountdown > 0 ? `${smsCountdown}s 后重试` : '获取验证码' }}
                </el-button>
              </div>
            </el-form-item>
            <el-form-item label="设置密码" prop="password">
              <el-input v-model="smsForm.password" type="password" show-password placeholder="至少 8 位，含字母和数字" />
            </el-form-item>
            <el-form-item label="昵称（可选）" prop="nickname">
              <el-input v-model="smsForm.nickname" placeholder="留空则默认为用户+后4位" />
            </el-form-item>
            <el-button type="primary" class="auth-submit" :loading="loading" @click="handleSmsRegister">注册</el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <el-divider>或</el-divider>
      <el-button class="weibo-btn" @click="handleWeiboLogin">
        <img src="/weibo-icon.png" class="weibo-icon" alt="" />
        微博登录
      </el-button>
      <el-button class="qq-btn" @click="handleQQLogin">
        <img src="/qq-icon.png" class="qq-icon" alt="" />
        QQ 登录
      </el-button>
      <p class="auth-footer">
        已有账号？<router-link to="/login">去登录</router-link>
      </p>
    </el-card>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  justify-content: center;
  padding-top: 40px;
}
.auth-card {
  width: 100%;
  max-width: 420px;
  margin: 0 16px;
}
.auth-title {
  text-align: center;
  margin: 0 0 24px;
  color: var(--primary);
}
.auth-submit {
  width: 100%;
  background: var(--primary);
  border-color: var(--primary);
}
.sms-row {
  display: flex;
  gap: 8px;
  width: 100%;
}
.sms-row .el-input {
  flex: 1;
}
.weibo-btn {
  width: 100%;
  margin: 10px 0 0;
  background: #e6162d;
  border-color: #e6162d;
  color: #fff;
  display: flex !important;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
}
.weibo-btn:hover {
  background: #c91327;
  border-color: #c91327;
  color: #fff;
}
.weibo-icon {
  width: 20px;
  height: 20px;
  margin-right: 6px;
  flex-shrink: 0;
}
.qq-btn {
  width: 100%;
  margin: 10px 0 0;
  background: #12b7f5;
  border-color: #12b7f5;
  color: #fff;
  display: flex !important;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
}
.qq-btn:hover {
  background: #0d9ed4;
  border-color: #0d9ed4;
  color: #fff;
}
.qq-icon-text {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  color: #12b7f5;
  font-size: 10px;
  font-weight: bold;
  margin-right: 6px;
}
.qq-icon {
  width: 20px;
  height: 20px;
  margin-right: 6px;
  flex-shrink: 0;
  object-fit: contain;
}
.auth-footer {
  text-align: center;
  margin-top: 16px;
  color: var(--text-secondary);
}
.auth-footer a {
  color: var(--primary);
}
</style>
