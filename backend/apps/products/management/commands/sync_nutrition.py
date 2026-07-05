"""批量同步商品 USDA 营养数据的管理命令。

用法: python manage.py sync_nutrition [--all | --product-id=1]

流程:
    1. 中文商品名 → LLM 翻译英文搜索关键词
    2. USDA 搜索匹配 → 取首个结果
    3. 写入 Product 营养字段 + fdc_id
"""

import requests
import json
import logging
from django.core.management.base import BaseCommand
from django.conf import settings
from apps.products.models import Product
from apps.products.nutrition_service import search_food, get_food_nutrition
from django.utils import timezone

logger = logging.getLogger(__name__)


def translate_to_english(chinese_name: str) -> str:
    """使用 LLM 将中文食材名翻译为 USDA 搜索关键词。"""
    llm = settings.LLM_CONFIG
    if not llm.get('API_KEY'):
        return chinese_name  # LLM 未配置，原样返回

    prompt = (
        f"将以下中文食材名称翻译为一个英文关键词，用于在USDA食物数据库中搜索。"
        f"只返回最合适的英文单词或短语，不要任何解释。\n\n"
        f"中文名称: {chinese_name}\n\n英文关键词:"
    )

    try:
        resp = requests.post(
            f"{llm['API_BASE']}/chat/completions",
            headers={"Authorization": f"Bearer {llm['API_KEY']}", "Content-Type": "application/json"},
            json={
                "model": llm.get('MODEL', 'deepseek-chat'),
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 20,
            },
            timeout=15,
        )
        if resp.status_code == 200:
            keyword = resp.json()['choices'][0]['message']['content'].strip()
            return keyword
    except Exception as e:
        logger.warning(f'LLM 翻译失败: {e}')

    return chinese_name


class Command(BaseCommand):
    help = '批量同步商品的 USDA 营养数据'

    def add_arguments(self, parser):
        parser.add_argument('--all', action='store_true', help='同步全部无数据商品')
        parser.add_argument('--product-id', type=int, help='只同步指定商品')
        parser.add_argument('--force', action='store_true', help='强制重新同步(覆盖已有数据)')

    def handle(self, *args, **options):
        qs = Product.objects.all()
        if options['product_id']:
            qs = qs.filter(id=options['product_id'])
        elif not options['force']:
            qs = qs.filter(calories__isnull=True)

        products = list(qs)
        if not products:
            self.stdout.write(self.style.WARNING('无待同步商品'))
            return

        self.stdout.write(f'待同步: {len(products)} 件')
        synced = 0

        for p in products:
            keyword = translate_to_english(p.name)
            self.stdout.write(f'  {p.name} → {keyword}', ending='')

            results = search_food(keyword)
            if not results:
                self.stdout.write(self.style.WARNING('  无匹配'))
                continue

            best = results[0]
            nutrition = get_food_nutrition(best['fdc_id'])
            if not nutrition or nutrition['calories'] <= 0:
                self.stdout.write(self.style.WARNING('  营养数据无效'))
                continue

            p.calories = nutrition['calories']
            p.protein = nutrition['protein']
            p.fat = nutrition['fat']
            p.carbs = nutrition['carbs']
            p.fiber = nutrition['fiber']
            p.fdc_id = best['fdc_id']
            p.nutrition_source = nutrition['source']
            p.nutrition_updated_at = timezone.now()
            p.save(update_fields=['calories', 'protein', 'fat', 'carbs', 'fiber', 'fdc_id', 'nutrition_source', 'nutrition_updated_at'])

            self.stdout.write(self.style.SUCCESS(f'  ✓ {best["description"]} ({nutrition["calories"]}kcal)'))
            synced += 1

        self.stdout.write(self.style.SUCCESS(f'\n同步完成: {synced}/{len(products)}'))
