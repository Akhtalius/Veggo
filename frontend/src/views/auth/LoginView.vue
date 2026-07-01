<script setup>
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../../stores/user'
import { useCartStore } from '../../stores/cart'
import { loginUser, getWeiboAuthorizeUrl } from '../../api/modules/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const cartStore = useCartStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  await formRef.value.validate()
  loading.value = true
  try {
    const data = await loginUser(form)
    userStore.setToken(data.access)
    localStorage.setItem('refresh_token', data.refresh)
    await userStore.fetchUserInfo()
    // 登录后合并本地购物车
    await cartStore.mergeLocal()
    ElMessage.success('登录成功')
    router.push(route.query.redirect || '/')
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
    // 后端返回 400（未配置）时错误已在 axios 拦截器统一提示
  }
}
</script>

<template>
  <div class="auth-page">
    <el-card class="auth-card">
      <h2 class="auth-title">登录</h2>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="handleLogin">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>
        <el-button type="primary" class="auth-submit" :loading="loading" @click="handleLogin">登录</el-button>
      </el-form>
      <el-divider>或</el-divider>
      <el-button class="weibo-btn" @click="handleWeiboLogin">微博登录</el-button>
      <p class="auth-footer">
        还没有账号？<router-link to="/register">立即注册</router-link>
      </p>
    </el-card>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  justify-content: center;
  padding-top: 60px;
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
