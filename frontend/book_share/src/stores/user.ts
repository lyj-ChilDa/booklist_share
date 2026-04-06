// src/stores/user.ts
import { ref } from 'vue'
import { defineStore } from 'pinia'

export interface UserInfo {
  id: number
  username: string
  nickname?: string
  avatar_url?: string
  is_verified: boolean
  last_login_at?: string
}

export const useUserStore = defineStore('user', () => {
  // 用户信息状态
  const userInfo = ref<UserInfo | null>(null)
  const token = ref<string | null>(null)
  const isAuthenticated = ref<boolean>(false)

  // 设置用户信息
  const setUser = (user: UserInfo) => {
    userInfo.value = user
    isAuthenticated.value = true
  }

  // 设置 token
  const setToken = (userToken: string) => {
    token.value = userToken
  }

  // 清除用户信息（登出）
  const clearUser = () => {
    userInfo.value = null
    token.value = null
    isAuthenticated.value = false
    // 同时清除本地存储
    localStorage.removeItem('token')
    localStorage.removeItem('user_info')
  }

  // 从本地存储恢复用户信息
  const restoreUserFromStorage = () => {
    const storedToken = localStorage.getItem('token')
    const storedUserInfo = localStorage.getItem('user_info')

    if (storedToken && storedUserInfo) {
      try {
        token.value = storedToken
        userInfo.value = JSON.parse(storedUserInfo)
        isAuthenticated.value = true
      } catch (e) {
        console.error('Failed to parse stored user info:', e)
        clearUser()
      }
    }
  }

  return {
    userInfo,
    token,
    isAuthenticated,
    setUser,
    setToken,
    clearUser,
    restoreUserFromStorage
  }
})