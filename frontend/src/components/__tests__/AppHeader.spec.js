import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import AppHeader from '../AppHeader.vue'
import { useUserStore } from '../../stores/user'
import { useCartStore } from '../../stores/cart'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: { template: '<div />' } },
    { path: '/products', name: 'products', component: { template: '<div />' } },
    { path: '/ai', name: 'ai', component: { template: '<div />' } },
    { path: '/cart', name: 'cart', component: { template: '<div />' } },
    { path: '/login', name: 'login', component: { template: '<div />' } },
    { path: '/register', name: 'register', component: { template: '<div />' } },
  ],
})

describe('AppHeader', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  function factory() {
    return mount(AppHeader, {
      global: {
        plugins: [router],
      },
    })
  }

  it('渲染品牌名称 FreshMall', () => {
    const wrapper = factory()
    expect(wrapper.text()).toContain('FreshMall')
  })

  it('未登录时显示登录/注册按钮', () => {
    const wrapper = factory()
    expect(wrapper.text()).toContain('登录')
    expect(wrapper.text()).toContain('注册')
    expect(wrapper.text()).not.toContain('退出登录')
  })

  it('登录后显示用户名', () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')
    userStore.userInfo = { nickname: '小明', username: 'xiaoming' }

    const wrapper = factory()
    expect(wrapper.text()).toContain('小明')
  })

  it('购物车数量为 0 时不显示角标', () => {
    const cartStore = useCartStore()
    cartStore.totalCount = 0
    const wrapper = factory()
    expect(wrapper.find('.el-badge__content').exists()).toBe(false)
  })

  it('购物车数量大于 0 时显示角标', async () => {
    const cartStore = useCartStore()
    cartStore.totalCount = 3
    const wrapper = factory()
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.el-badge__content').exists()).toBe(true)
  })
})
