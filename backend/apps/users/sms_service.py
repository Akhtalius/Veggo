"""短信验证码服务：发送 + 校验。

开发环境（SMS_CONFIG['DEBUG']=True）：
- 不调用真实短信网关，验证码固定为 123456 并打印到控制台
- 便于本地联调，前端输入 123456 即可

生产环境：
- DEBUG=False 时应接入真实短信网关（阿里云/腾讯云）
- 当前仅留接口抽象，待接入时实现 _send_real_sms
"""

import random
import string

from django.core.cache import cache
from django.conf import settings


def _cache_key(phone: str) -> str:
    """验证码缓存键。"""
    return f'sms:code:{phone}'


def _lock_key(phone: str) -> str:
    """发送频率锁键，防止 60s 内重复发送。"""
    return f'sms:lock:{phone}'


def generate_code(length: int = 6) -> str:
    """生成纯数字验证码。"""
    return ''.join(random.choices(string.digits, k=length))


def send_code(phone: str) -> dict:
    """发送验证码到指定手机号。

    返回 {'sent': True/False, 'detail': str}
    - 60s 内重复发送：返回 sent=False
    - DEBUG 模式：固定 123456，打印到控制台
    """
    cfg = settings.SMS_CONFIG
    lock_key = _lock_key(phone)

    # 频率限制：60s 内不可重复发送
    if cache.get(lock_key):
        return {'sent': False, 'detail': f"发送过于频繁，请{cfg['RESEND_INTERVAL_SECONDS']}秒后重试"}

    # 生成验证码
    if cfg['DEBUG']:
        code = cfg['TEST_CODE']
        # 开发环境打印到控制台，便于本地测试
        print(f'[SMS DEBUG] 验证码已发送至 {phone}：{code}')
    else:
        code = generate_code(cfg['CODE_LENGTH'])
        _send_real_sms(phone, code)

    # 缓存验证码（5 分钟有效）
    cache.set(_cache_key(phone), code, cfg['CODE_TTL_SECONDS'])
    # 设置发送频率锁
    cache.set(lock_key, True, cfg['RESEND_INTERVAL_SECONDS'])

    return {'sent': True, 'detail': '验证码已发送'}


def verify_code(phone: str, code: str) -> bool:
    """校验验证码：匹配且未过期返回 True，校验后立即失效（一次性）。"""
    cached = cache.get(_cache_key(phone))
    if cached is None:
        return False
    if cached != code:
        return False
    # 校验成功后清除，防止复用
    cache.delete(_cache_key(phone))
    return True


def _send_real_sms(phone: str, code: str) -> None:
    """生产环境真实短信发送，待接入网关时实现。"""
    raise NotImplementedError('生产环境短信网关未配置，请在 SMS_CONFIG DEBUG=False 时实现 _send_real_sms')
