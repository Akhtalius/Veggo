"""FreshMall 顶层路由：管理后台 + API 入口。

各业务 app 的路由在自身 urls.py 中定义，通过 include 挂载到 /api/ 下。
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    # 业务 API 统一前缀，各 app 后续接入时在此追加 include
    path('api/', include([
        path('users/', include('apps.users.urls')),
        path('', include('apps.products.urls')),
        path('cart/', include('apps.cart.urls')),
        path('orders/', include('apps.orders.urls')),
        path('ai/', include('apps.ai.urls')),
    ])),
]

# 开发环境由 Django 托管上传的媒体文件
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
