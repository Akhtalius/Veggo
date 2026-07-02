import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import InlineCartButton from '../InlineCartButton.vue'
import { useCartStore } from '../../stores/cart'
import { useUserStore } from '../../stores/user'

// 避免真实调用 API
vi.mock('../../api/modules/cart', () => ({
  getCartList: vi.fn(),
  addToCart: vi.fn(),
  updateCartItem: vi.fn(),
  deleteCartItem: vi.fn(),
  clearCart: vi.fn(),
  mergeCart: vi.fn(),
}))

describe('InlineCartButton', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  function factory(props = {}) {
    return mount(InlineCartButton, {
      props: {
        product: { id: 1, name: '测试商品', price: 9.9 },
        ...props,
      },
    })
  }

  it('商品未在购物车时显示“加入购物车”按钮', () => {
    const wrapper = factory()
    expect(wrapper.text()).toContain('加入购物车')
    expect(wrapper.find('.inline-cart-control').exists()).toBe(false)
  })

  it('点击加入购物车按钮后切换到数量控制', async () => {
    const wrapper = factory()
    await wrapper.find('button').trigger('click')
    await flushPromises()
    expect(wrapper.text()).not.toContain('加入购物车')
    expect(wrapper.find('.inline-cart-control').exists()).toBe(true)
    expect(wrapper.text()).toContain('1')
  })

  it('数量加减正确更新', async () => {
    const wrapper = factory()
    await wrapper.find('button').trigger('click')
    await flushPromises()

    const buttons = wrapper.findAll('.qty-btn')
    expect(buttons.length).toBe(2)

    // 减到 0 后按钮恢复为“加入购物车”
    await buttons[0].trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('加入购物车')
  })

  it('登录后调用远端加购', async () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')

    const { addToCart } = await import('../../api/modules/cart')

    const wrapper = factory()
    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(addToCart).toHaveBeenCalledWith(1, 1)
  })
})
