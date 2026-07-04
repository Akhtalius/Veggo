from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """会员表：在 Django 内置 User 基础上扩展微博字段与昵称/头像。"""

    # 用户名继承自 AbstractUser（username, password, is_staff, created_at 即 date_joined）
    phone = models.CharField('手机号', max_length=20, blank=True, default='')
    weibo_uid = models.CharField('微博 UID', max_length=64, blank=True, default='', db_index=True)
    qq_openid = models.CharField('QQ OpenID', max_length=64, blank=True, default='', db_index=True)
    nickname = models.CharField('昵称', max_length=50, blank=True, default='')
    avatar = models.URLField('头像 URL', max_length=500, blank=True, default='')

    class Meta:
        verbose_name = '用户'
        verbose_name_plural = '用户'

    def __str__(self) -> str:
        return self.nickname or self.username

    def save(self, *args, **kwargs):
        # 昵称为空时回退到用户名，保证显示自解释
        if not self.nickname:
            self.nickname = self.username
        super().save(*args, **kwargs)
