import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { generateRecipe } from '../api/modules/ai'

const STORAGE_KEY = 'freshmall_ai_recipe'
const MAX_HISTORY = 20

export const useAiRecipeStore = defineStore('aiRecipe', () => {
  const currentMeal = ref(null)
  const mealHistory = ref([])

  const hasMeal = computed(() => currentMeal.value !== null)
  const historyCount = computed(() => mealHistory.value.length)

  // 从 localStorage 恢复
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved) {
      const data = JSON.parse(saved)
      if (data.currentMeal) currentMeal.value = data.currentMeal
      if (data.mealHistory) mealHistory.value = data.mealHistory
    }
  } catch (e) { /* ignore */ }

  function _save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        currentMeal: currentMeal.value,
        mealHistory: mealHistory.value,
      }))
    } catch (e) { /* ignore */ }
  }

  async function generateMeal(ingredients, user_input) {
    const meal = await generateRecipe({ ingredients, user_input })
    currentMeal.value = meal

    // 加入历史
    const entry = {
      meal_name: meal.meal_name,
      total_time: meal.total_time || '约45分钟',
      dishCount: (meal.dishes?.length || 0) + (meal.soup ? 1 : 0),
      ingredients: ingredients,
      user_input: user_input,
      createdAt: new Date().toISOString(),
      meal,
    }
    mealHistory.value.unshift(entry)
    if (mealHistory.value.length > MAX_HISTORY) {
      mealHistory.value = mealHistory.value.slice(0, MAX_HISTORY)
    }
    _save()
    return meal
  }

  function restoreMeal(entry) {
    currentMeal.value = entry.meal
    _save()
  }

  function clearHistory() {
    currentMeal.value = null
    mealHistory.value = []
    _save()
  }

  return {
    currentMeal,
    mealHistory,
    hasMeal,
    historyCount,
    generateMeal,
    restoreMeal,
    clearHistory,
  }
})
