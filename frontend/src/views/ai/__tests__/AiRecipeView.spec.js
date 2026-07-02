import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import AiRecipeView from '../AiRecipeView.vue'
import { useUserStore } from '../../../stores/user'

// 模拟 AI API
const mockGenerateRecipe = vi.fn()
const mockAddRecipeToCart = vi.fn()

vi.mock('../../../api/modules/ai', () => ({
  generateRecipe: (...args) => mockGenerateRecipe(...args),
  addRecipeToCart: (...args) => mockAddRecipeToCart(...args),
}))

// 模拟购物车 API，避免一键加购后刷新购物车时发起真实请求
vi.mock('../../../api/modules/cart', () => ({
  getCartList: vi.fn().mockResolvedValue({ items: [], total_count: 0, selected_total: 0 }),
  addToCart: vi.fn(),
  updateCartItem: vi.fn(),
  deleteCartItem: vi.fn(),
  clearCart: vi.fn(),
  mergeCart: vi.fn(),
}))

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: { template: '<div />' } },
    { path: '/ai', name: 'ai', component: { template: '<div />' } },
    { path: '/cart', name: 'cart', component: { template: '<div />' } },
    { path: '/login', name: 'login', component: { template: '<div />' } },
  ],
})

const sampleMeal = {
  meal_name: '家常四菜一汤',
  total_time: '约50分钟',
  difficulty: '适中',
  have_ingredients: ['鸡蛋'],
  need_ingredients: ['番茄', '土豆'],
  dishes: [
    {
      name: '番茄炒蛋',
      type: '热菜',
      time: '10分钟',
      difficulty: '简单',
      ingredients: ['鸡蛋', '番茄'],
      steps: ['打蛋', '炒番茄', '混合'],
      tips: '番茄要炒出汁',
    },
  ],
  soup: {
    name: '紫菜蛋花汤',
    type: '汤',
    time: '5分钟',
    difficulty: '简单',
    ingredients: ['紫菜', '鸡蛋'],
    steps: ['烧水', '打蛋花'],
  },
  pairing: '荤素搭配，营养均衡',
}

describe('AiRecipeView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    mockGenerateRecipe.mockReset()
    mockAddRecipeToCart.mockReset()
  })

  function factory() {
    return mount(AiRecipeView, {
      global: {
        plugins: [router],
      },
    })
  }

  it('初始状态显示空状态引导', () => {
    const wrapper = factory()
    expect(wrapper.text()).toContain('今天想吃点什么')
  })

  it('点击快捷需求标签会填充输入框', async () => {
    const wrapper = factory()
    wrapper.vm.applyQuickTag('清淡一点')
    await wrapper.vm.$nextTick()
    expect(wrapper.vm.form.user_input).toBe('清淡一点')
  })

  it('生成成功后渲染菜谱卡片', async () => {
    mockGenerateRecipe.mockResolvedValue(sampleMeal)
    const wrapper = factory()

    await wrapper.vm.handleGenerate()
    await flushPromises()

    expect(mockGenerateRecipe).toHaveBeenCalled()
    expect(wrapper.text()).toContain('家常四菜一汤')
    expect(wrapper.text()).toContain('番茄炒蛋')
    expect(wrapper.text()).toContain('购物车已有')
    expect(wrapper.text()).toContain('还需要购买')
  })

  it('生成失败时显示错误提示', async () => {
    mockGenerateRecipe.mockRejectedValue(new Error('网络错误'))
    const wrapper = factory()

    await wrapper.vm.handleGenerate()
    await flushPromises()

    expect(wrapper.text()).toContain('生成失败，请重试')
  })

  it('未登录时一键加购跳转到登录页', async () => {
    mockGenerateRecipe.mockResolvedValue(sampleMeal)
    const pushSpy = vi.spyOn(router, 'push')
    const wrapper = factory()

    await wrapper.vm.handleGenerate()
    await flushPromises()

    await wrapper.vm.handleAddToCart()
    await flushPromises()

    expect(pushSpy).toHaveBeenCalledWith('/login')
  })

  it('登录后一键加购成功并跳转购物车', async () => {
    const userStore = useUserStore()
    userStore.setToken('fake-token')

    mockGenerateRecipe.mockResolvedValue(sampleMeal)
    mockAddRecipeToCart.mockResolvedValue({ detail: '已添加 2 种食材', added_count: 2 })

    const pushSpy = vi.spyOn(router, 'push')
    const wrapper = factory()

    await wrapper.vm.handleGenerate()
    await flushPromises()

    await wrapper.vm.handleAddToCart()
    await flushPromises()

    expect(mockAddRecipeToCart).toHaveBeenCalledWith(sampleMeal.need_ingredients)
    expect(pushSpy).toHaveBeenCalledWith('/cart')
  })
})
