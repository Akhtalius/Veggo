"""支付宝沙箱支付服务。

使用 python-alipay-sdk 封装：
- 生成支付页 URL（alipay.trade.page.pay）
- 异步通知验签（notify）
- 主动查询订单状态（alipay.trade.query，兜底）

实际密钥从 settings.ALIPAY_CONFIG 读取（由 .env 注入）。
密钥格式容错：自动补全 PEM 头尾，支持纯 base64 或完整 PEM 格式。
"""

from django.conf import settings
from alipay import AliPay


def _normalize_key(raw_key: str, is_private: bool = True) -> str:
    """密钥格式容错：确保包含正确的 PEM 头尾标记。

    支持三种输入：
    - 纯 base64（无头尾）
    - 带 PEM 头尾（标准格式）
    - 带换行的 base64
    """
    key = raw_key.strip()
    if '-----BEGIN' in key:
        return key  # 已有 PEM 头，直接返回
    # 纯 base64：补全头尾
    header = 'RSA PRIVATE KEY' if is_private else 'PUBLIC KEY'
    return f'-----BEGIN {header}-----\n{key}\n-----END {header}-----'


def _get_alipay_client() -> AliPay:
    """构造 AliPay 客户端，密钥来自 settings。"""
    cfg = settings.ALIPAY_CONFIG
    return AliPay(
        appid=cfg['APPID'],
        app_notify_url=cfg['NOTIFY_URL'],
        app_private_key_string=_normalize_key(cfg['APP_PRIVATE_KEY'], is_private=True),
        alipay_public_key_string=_normalize_key(cfg['ALIPAY_PUBLIC_KEY'], is_private=False),
        sign_type=cfg.get('SIGN_TYPE', 'RSA2'),
        debug=cfg.get('DEBUG', True),  # True=沙箱
        verbose=False,
    )


def create_payment(order_no: str, total_amount: str, subject: str) -> str:
    """生成支付宝电脑网站支付页面 HTML 表单。

    返回一段自动提交的 HTML，前端可直接渲染跳转到支付宝收银台。
    """
    client = _get_alipay_client()
    cfg = settings.ALIPAY_CONFIG

    order_string = client.api_alipay_trade_page_pay(
        out_trade_no=order_no,
        total_amount=str(total_amount),
        subject=subject,
        return_url=cfg['RETURN_URL'],
        notify_url=cfg['NOTIFY_URL'],
    )

    # 沙箱网关
    gateway = cfg['GATEWAY']
    pay_url = f'{gateway}?{order_string}'
    return pay_url


def verify_notify(data: dict) -> bool:
    """验签支付宝异步通知，确认是支付宝发来的真实回调。"""
    client = _get_alipay_client()
    # 将 dict 转为 sign 不参与的参数字典
    sign = data.pop('sign', '')
    sign_type = data.pop('sign_type', '')
    # python-alipay-sdk 的 verify 方式
    return client.verify(data, sign)


def query_trade(order_no: str) -> dict:
    """主动查询支付宝订单状态（兜底：异步通知未到达时使用）。

    返回 {'paid': bool, 'trade_status': str, 'detail': dict}
    """
    client = _get_alipay_client()
    result = client.api_alipay_trade_query(out_trade_no=order_no)

    trade_status = result.get('trade_status', '')
    # 已付款的状态：TRADE_SUCCESS / TRADE_FINISHED
    paid = trade_status in ('TRADE_SUCCESS', 'TRADE_FINISHED')

    return {
        'paid': paid,
        'trade_status': trade_status,
        'detail': result,
    }
