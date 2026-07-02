import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import ProfileView from '../ProfileView.vue'
import { useUserStore } from '../../../stores/user'

const mockGetFavorites = vi.fn().mockResolvedValue([])
const mockUpdateAvatar = vi.fn()

vi.mock('../../../api/modules/favorite', () => ({
  getFavorites: () => mockGetFavorites(),
  toggleFavorite: vi.fn(),
}))

vi.mock('../../../api/modules/user', () => ({
  updateAvatar: (file) => mockUpdateAvatar(file),
}))

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: { template: '<div />' } },
    { path: '/orders', name: 'orders', component: { template: '<div />' } },
    { path: '/cart', name: 'cart', component: { template: '<div />' } },
    { path: '/products', name: 'products', component: { template: '<div />' } },
  ],
})

describe('ProfileView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    mockGetFavorites.mockClear()
    mockUpdateAvatar.mockClear()
  })

  function factory() {
    return mount(ProfileView, {
      global: {
        plugins: [router],
      },
    })
  }

  it('显示用户昵称与头像占位', () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')
    userStore.userInfo = { nickname: '小明', username: 'xiaoming', phone: '13800000000' }

    const wrapper = factory()
    expect(wrapper.text()).toContain('小明')
    expect(wrapper.text()).toContain('13800000000')
  })

  it('未设置头像时显示首字母占位', () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')
    userStore.userInfo = { nickname: '小明', username: 'xiaoming' }

    const wrapper = factory()
    expect(wrapper.find('.avatar-placeholder').exists()).toBe(true)
    expect(wrapper.text()).toContain('小')
  })

  it('快捷入口只保留我的订单和购物车', async () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')
    userStore.userInfo = { nickname: '小明', username: 'xiaoming' }

    const wrapper = factory()
    await flushPromises()

    const quickText = wrapper.find('.quick-links').text()
    expect(quickText).toContain('我的订单')
    expect(quickText).toContain('购物车')
    expect(quickText).not.toContain('我的收藏')
  })

  it('选择图片后调用头像上传接口并更新 store', async () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')
    userStore.userInfo = { nickname: '小明', username: 'xiaoming' }

    mockUpdateAvatar.mockResolvedValue({ detail: '头像上传成功', avatar: 'https://example.com/avatar.png' })
    mockGetFavorites.mockResolvedValue([])

    const wrapper = factory()
    await flushPromises()

    const file = new File(['fake-image'], 'avatar.png', { type: 'image/png' })
    const input = wrapper.find('input[type="file"]')
    Object.defineProperty(input.element, 'files', { value: [file] })
    await input.trigger('change')
    await flushPromises()

    expect(mockUpdateAvatar).toHaveBeenCalledWith(file)
    expect(userStore.userInfo.avatar).toBe('https://example.com/avatar.png')
  })
})
