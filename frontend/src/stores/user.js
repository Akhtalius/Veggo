import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as userApi from '../api/modules/user'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref(null)

  const isLoggedIn = computed(() => !!token.value)

  function setToken(t) {
    token.value = t
    localStorage.setItem('token', t)
  }

  function clearToken() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('refresh_token')
  }

  async function fetchUserInfo() {
    if (!token.value) return null
    try {
      const data = await userApi.getCurrentUser()
      userInfo.value = data
      return data
    } catch (e) {
      clearToken()
      return null
    }
  }

  function updateUserAvatar(avatarUrl) {
    if (userInfo.value) {
      userInfo.value = { ...userInfo.value, avatar: avatarUrl }
    }
  }

  return { token, userInfo, isLoggedIn, setToken, clearToken, fetchUserInfo, updateUserAvatar }
})
