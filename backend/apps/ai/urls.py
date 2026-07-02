"""AI 菜谱路由。"""

from django.urls import path

from .views import AddToCartView, RecipeGenerateView

app_name = 'ai'

urlpatterns = [
    path('recipe/', RecipeGenerateView.as_view(), name='recipe-generate'),
    path('add-to-cart/', AddToCartView.as_view(), name='add-to-cart'),
]
