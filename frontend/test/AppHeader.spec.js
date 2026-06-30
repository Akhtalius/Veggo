import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createMemoryHistory } from 'vue-router'
import AppHeader from '../src/components/AppHeader.vue'

// 为组件依赖的 pinia/router 提供最小化测试环境
function mountWithPlugins(component) {
  setActivePinia(createPinia())
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/', component: { template: '<div/>' } }],
  })
  return mount(component, { global: { plugins: [router] } })
}

describe('AppHeader', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('渲染品牌名称 FreshMall', () => {
    const wrapper = mountWithPlugins(AppHeader)
    expect(wrapper.text()).toContain('FreshMall')
  })

  it('未登录时显示登录/注册按钮', () => {
    const wrapper = mountWithPlugins(AppHeader)
    expect(wrapper.text()).toContain('登录')
    expect(wrapper.text()).toContain('注册')
  })
})
