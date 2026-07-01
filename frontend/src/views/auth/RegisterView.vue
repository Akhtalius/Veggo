<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../../stores/user'
import { registerUser, getWeiboAuthorizeUrl } from '../../api/modules/user'

const router = useRouter()
const userStore = useUserStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '', nickname: '', phone: '' })

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度 3-20 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码至少 8 位，需包含字母和数字', trigger: 'blur' },
  ],
}

async function handleRegister() {
  await formRef.value.validate()
  loading.value = true
  try {
    const data = await registerUser(form)
    userStore.setToken(data.access)
    localStorage.setItem('refresh_token', data.refresh)
    await userStore.fetchUserInfo()
    ElMessage.success('注册成功')
    router.push('/')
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
    // 错误已在 axios 拦截器统一提示
  }
}
</script>

<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <h2 class="auth-title">注册</h2>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="handleRegister">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="至少 8 位，含字母和数字" />
        </el-form-item>
        <el-form-item label="昵称（可选）" prop="nickname">
          <el-input v-model="form.nickname" placeholder="留空则默认为用户名" />
        </el-form-item>
        <el-form-item label="手机号（可选）" prop="phone">
          <el-input v-model="form.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-button type="primary" class="auth-submit" :loading="loading" @click="handleRegister">注册</el-button>
      </el-form>
      <el-divider>或</el-divider>
      <el-button class="weibo-btn" @click="handleWeiboLogin">微博登录</el-button>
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
  width: 400px;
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
.weibo-btn {
  width: 100%;
  color: #e6162d;
  border-color: #e6162d;
}
.weibo-btn:hover {
  background: #fff5f5;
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
