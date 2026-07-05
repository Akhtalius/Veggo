<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../../stores/user'
import { weiboCallback } from '../../api/modules/user'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(true)
const errorMsg = ref('')

onMounted(async () => {
  const code = new URLSearchParams(window.location.search).get('code')
  if (!code) {
    errorMsg.value = '未收到微博授权码'
    loading.value = false
    return
  }
  try {
    const data = await weiboCallback(code)
    userStore.setToken(data.access)
    localStorage.setItem('refresh_token', data.refresh)
    await userStore.fetchUserInfo()
    ElMessage.success('微博登录成功')
    router.push('/')
  } catch (e) {
    errorMsg.value = '微博登录失败，请重试'
    loading.value = false
  }
})
</script>

<template>
  <div class="callback-page">
    <el-card class="callback-card">
      <el-skeleton v-if="loading" :rows="2" animated />
      <div v-else>
        <el-result icon="error" :title="errorMsg">
          <template #extra>
            <el-button type="primary" @click="router.push('/login')">返回登录</el-button>
          </template>
        </el-result>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.callback-page {
  display: flex;
  justify-content: center;
  padding-top: 80px;
}
.callback-card {
  width: 100%;
  max-width: 400px;
  margin: 0 16px;
}
</style>
