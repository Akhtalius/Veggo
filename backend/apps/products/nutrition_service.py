"""USDA FoodData Central 营养数据服务。

通过 FDC ID 查询食物的每100克营养信息，使用 Django 缓存减少 API 调用。
支持 API 不可用时的降级处理。
"""

import logging
from typing import Optional

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

USD_CFG = settings.USDA_CONFIG
API_KEY = USD_CFG.get('API_KEY', '')
BASE_URL = USD_CFG['BASE_URL']
CACHE_TTL = USD_CFG['CACHE_TTL_SECONDS']
TIMEOUT = USD_CFG['REQUEST_TIMEOUT']

# 关心的营养素名称映射（USDA 内部 ID → 简称）
NUTRIENT_ID_MAP = {
    '1008': 'calories',   # Energy (kcal)
    '1003': 'protein',    # Protein
    '1004': 'fat',        # Total lipid (fat)
    '1005': 'carbs',      # Carbohydrate, by difference
    '1079': 'fiber',      # Fiber, total dietary
}

# 每100克参考值（用于营养标签）
STANDARD_WEIGHT = 100.0


def _fetch_from_usda(fdc_id: str) -> Optional[dict]:
    """调用 USDA API 获取食物的营养数据（原始返回）。"""
    if not API_KEY:
        logger.warning('USDA_API_KEY 未配置，无法调用 API')
        return None

    url = f'{BASE_URL}/food/{fdc_id}'
    try:
        resp = requests.get(url, params={'api_key': API_KEY}, timeout=TIMEOUT)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 429:
            logger.warning('USDA API 限流 (429)，稍后再试')
        else:
            logger.warning(f'USDA API 返回 {resp.status_code}: {resp.text[:200]}')
    except requests.RequestException as e:
        logger.warning(f'USDA API 请求失败: {e}')
    return None


def _parse_food_nutrients(api_data: dict) -> dict:
    """从 USDA API 返回数据中提取每100克营养值。

    Returns:
        dict: {calories, protein, fat, carbs, fiber}，值为 float 或 0
    """
    nutrients = {'calories': 0.0, 'protein': 0.0, 'fat': 0.0, 'carbs': 0.0, 'fiber': 0.0}

    food_nutrients = api_data.get('foodNutrients', [])
    if not food_nutrients:
        return nutrients

    for fn in food_nutrients:
        nutrient_id = str(fn.get('nutrientId', ''))
        if nutrient_id in NUTRIENT_ID_MAP:
            amount = fn.get('amount', 0) or 0
            # USDA 返回的是基于 foodNutrientConversionFactor 的值，通常是每100g
            # 部分食物返回的是其他基准量，需要换算到100g
            serving_size = api_data.get('servingSize', 100)
            if serving_size and serving_size != 100:
                amount = amount * STANDARD_WEIGHT / serving_size
            nutrients[NUTRIENT_ID_MAP[nutrient_id]] = round(float(amount), 1)

    return nutrients


def _search_usda(query: str, page_size: int = 5) -> list[dict]:
    """搜索 USDA 食物数据库。

    Returns:
        [{fdc_id, description, brand_name, nutrients}, ...]
    """
    if not API_KEY:
        return []

    url = f'{BASE_URL}/foods/search'
    try:
        resp = requests.get(url, params={
            'api_key': API_KEY,
            'query': query,
            'pageSize': page_size,
            'dataType': 'Foundation,SR Legacy',
        }, timeout=TIMEOUT)
        if resp.status_code == 200:
            data = resp.json()
            results = []
            for food in data.get('foods', []):
                nutrients = _parse_food_nutrients(food)
                results.append({
                    'fdc_id': str(food.get('fdcId', '')),
                    'description': food.get('description', ''),
                    'brand_name': food.get('brandName', ''),
                    'calories': nutrients['calories'],
                    'protein': nutrients['protein'],
                    'fat': nutrients['fat'],
                    'carbs': nutrients['carbs'],
                    'fiber': nutrients['fiber'],
                })
            return results
    except requests.RequestException as e:
        logger.warning(f'USDA 搜索请求失败: {e}')
    return []


def get_food_nutrition(fdc_id: str) -> Optional[dict]:
    """获取指定 FDC ID 的营养数据（优先读缓存）。

    Returns:
        成功: {calories, protein, fat, carbs, fiber, source}
        失败: None
    """
    if not fdc_id:
        return None

    cache_key = f'usda:food:{fdc_id}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    api_data = _fetch_from_usda(fdc_id)
    if api_data is None:
        return None

    nutrients = _parse_food_nutrients(api_data)
    nutrients['source'] = f'USDA FDC #{fdc_id}'
    cache.set(cache_key, nutrients, CACHE_TTL)
    return nutrients


def get_batch_nutrition(fdc_ids: list[str]) -> dict[str, Optional[dict]]:
    """批量获取多个 FDC ID 的营养数据。

    Returns:
        {fdc_id: {calories, protein, ...} | None}
    """
    result = {}
    for fdc_id in fdc_ids:
        result[fdc_id] = get_food_nutrition(fdc_id) if fdc_id else None
    return result


def search_food(query: str) -> list[dict]:
    """搜索食物并返回匹配列表 + 营养数据。"""
    cache_key = f'usda:search:{query.lower().strip()}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    results = _search_usda(query)
    if results:
        cache.set(cache_key, results, CACHE_TTL)
    return results


def is_configured() -> bool:
    """检查 USDA API 是否已配置。"""
    return bool(API_KEY)
