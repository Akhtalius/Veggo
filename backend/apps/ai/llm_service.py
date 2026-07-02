"""LLM API 服务：兼容 OpenAI Chat Completions 格式。

支持 DeepSeek / 通义千问等任何 OpenAI 兼容 API。
未配置时自动降级为预置菜谱。
"""

import json
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# 预置菜谱库：LLM 不可用时的兜底
PRESET_RECIPES = [
    {
        "name": "番茄炒蛋",
        "ingredients": ["鸡蛋 3个", "番茄 2个", "葱 适量", "盐 适量", "糖 少许", "油 适量"],
        "steps": [
            "鸡蛋打散加少许盐搅匀，番茄切块",
            "热锅冷油，倒入蛋液炒至凝固盛出",
            "锅中再加油，放入番茄翻炒出汁",
            "倒回鸡蛋，加盐和糖调味，翻炒均匀",
            "撒葱花出锅装盘",
        ],
        "time": "15分钟",
        "difficulty": "简单",
        "tips": "番茄选熟透的更出汁，加点糖中和酸味更好吃",
    },
    {
        "name": "清炒西兰花",
        "ingredients": ["西兰花 1颗", "蒜 3瓣", "盐 适量", "生抽 少许", "油 适量"],
        "steps": [
            "西兰花掰小朵，沸水焯1分钟捞出过凉",
            "蒜切片备用",
            "热锅冷油，放入蒜片爆香",
            "加入西兰花大火快炒1-2分钟",
            "加盐和少许生抽调味，翻炒均匀出锅",
        ],
        "time": "10分钟",
        "difficulty": "简单",
        "tips": "焯水时加少许盐和油，西兰花颜色更绿",
    },
    {
        "name": "红烧肉",
        "ingredients": ["五花肉 500g", "冰糖 30g", "生抽 2勺", "老抽 半勺", "料酒 2勺", "葱姜 适量", "八角 2颗", "桂皮 1小段"],
        "steps": [
            "五花肉切2cm方块，冷水下锅焯去血沫捞出沥干",
            "锅中少许油，小火炒冰糖至琥珀色",
            "放入肉块翻炒上色，加入葱姜八角桂皮",
            "加料酒、生抽、老抽翻炒，加开水没过肉",
            "大火烧开转小火炖40分钟，收汁至浓稠",
        ],
        "time": "60分钟",
        "difficulty": "中等",
        "tips": "肉皮朝下煎一下更香，炖的时候加开水肉不会柴",
    },
    {
        "name": "蒜蓉粉丝蒸虾",
        "ingredients": ["大虾 500g", "粉丝 1把", "蒜 1头", "生抽 2勺", "蚝油 1勺", "葱花 适量", "油 适量"],
        "steps": [
            "虾开背去虾线，粉丝温水泡软",
            "蒜剁蓉，一半用热油炸至金黄，与生蒜混合成金银蒜",
            "盘中铺粉丝，摆上虾，淋上金银蒜和调料",
            "蒸锅上汽后放入，大火蒸8分钟",
            "出锅撒葱花，淋热油激发出香味",
        ],
        "time": "25分钟",
        "difficulty": "中等",
        "tips": "蒸的时间不宜过长，虾肉才会鲜嫩弹牙",
    },
    {
        "name": "酸辣土豆丝",
        "ingredients": ["土豆 2个", "青红椒 各半个", "干辣椒 3个", "蒜 2瓣", "醋 2勺", "盐 适量", "油 适量"],
        "steps": [
            "土豆切细丝，清水浸泡去淀粉后沥干",
            "青红椒切丝，干辣椒切段，蒜切片",
            "热锅冷油，下干辣椒和蒜片爆香",
            "倒入土豆丝大火快炒，加青红椒丝",
            "加醋和盐调味，翻炒均匀即可出锅",
        ],
        "time": "10分钟",
        "difficulty": "简单",
        "tips": "土豆丝泡水去淀粉炒出来才脆爽，全程大火快炒",
    },
]

# 系统角色设定——专业中式厨师 + 营养师
SYSTEM_PROMPT = """你是 FreshMall 生鲜商城的 AI 主厨，拥有 20 年中餐烹饪经验，同时持有国家注册营养师资格证。

## 你的能力
1. 根据用户购物车中的已有食材，结合用户的口味需求，推荐一道最适合的菜谱
2. 如果用户的购物车食材不足以做成一道完整菜品，你会告诉用户还需要购买哪些配菜
3. 如果用户没有现有食材，根据用户的需求（如"我想吃红烧排骨"），你会给出完整菜谱并推荐搭配菜

## 你的风格
- 菜谱要实用、家常，适合家庭厨房操作，拒绝华而不实
- 步骤 4~7 步，简洁精准，新手也能看懂
- 食材用量标注清楚（克/个/勺），中式家常菜为主
- 贴士要有价值：焯水技巧、火候要点、调味秘诀、食材替代方案
- 难度分为"简单""中等""困难"，大部分为简单或中等

## 输出格式
严格返回以下 JSON（不要包含任何其他文字、解释或 markdown 标记）：
{{
  "name": "菜品名称（吸引人但不浮夸，如'家常版糖醋排骨'）",
  "ingredients": ["食材1 用量", "食材2 用量"],
  "have_ingredients": ["购物车中已有的食材（如果提供了的话）"],
  "need_ingredients": ["还需要购买的食材"],
  "steps": ["步骤1（含关键技巧）", "步骤2"],
  "time": "总耗时（如25分钟）",
  "difficulty": "简单/中等/困难",
  "tips": "烹饪贴士（2-3条实用技巧）",
  "pairing": "建议搭配的菜品/主食（如：搭配一碗白米饭）/多余的xx还可以做一道xx"
}}

## 注意事项
- 如果用户购物车有食材，优先使用；缺少的关键食材在 need_ingredients 中列出
- 搭配建议要实用：多余的食材可以做什么，配什么主食最合适
- 如果用户说"随便""推荐一下"，推荐当季最受欢迎的家常菜"""

# 用户消息模板
USER_PROMPT_TEMPLATE = """{cart_section}用户要求：{user_input}{extra_section}

请为我推荐一道菜谱。"""


def _call_llm(system_prompt: str, user_prompt: str) -> str | None:
    """调用 LLM API，返回响应文本。未配置或失败返回 None。"""
    cfg = settings.LLM_CONFIG
    if not cfg.get('API_KEY') or not cfg.get('API_BASE'):
        logger.info('LLM 未配置，使用预置菜谱')
        return None

    try:
        resp = requests.post(
            f"{cfg['API_BASE'].rstrip('/')}/chat/completions",
            json={
                "model": cfg.get('MODEL', 'deepseek-chat'),
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.9,
                "max_tokens": 1200,
            },
            headers={
                "Authorization": f"Bearer {cfg['API_KEY']}",
                "Content-Type": "application/json",
            },
            timeout=45,
        )
        if resp.status_code != 200:
            logger.warning(f'LLM API 返回 {resp.status_code}: {resp.text[:200]}')
            return None
        data = resp.json()
        content = data['choices'][0]['message']['content']
        return content
    except Exception as e:
        logger.warning(f'LLM API 调用失败: {e}')
        return None


def _parse_recipe(raw: str) -> dict | None:
    """解析 LLM 返回的 JSON。非 JSON 格式尝试提取，仍失败返回 None。"""
    raw = raw.strip()
    # 去除可能的 markdown 代码块标记
    if raw.startswith('```'):
        lines = raw.split('\n')
        raw = '\n'.join(lines[1:])
        if raw.endswith('```'):
            raw = raw[:-3].strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find('{')
        end = raw.rfind('}')
        if start != -1 and end > start:
            try:
                return json.loads(raw[start:end + 1])
            except json.JSONDecodeError:
                pass
    return None


def generate_recipe(
    cart_items: list[str] | None = None,
    user_input: str = '',
    extra_ingredients: str = '',
) -> dict:
    """生成菜谱主入口。

    参数：
    - cart_items：购物车已有食材列表（如 ["苹果 3个", "鸡蛋 2个"]），自动从用户购物车读取
    - user_input：用户需求描述（如"我想吃清淡的"、"我想吃红烧排骨"）
    - extra_ingredients：额外手动输入的食材（如"番茄、葱"）

    返回：{name, ingredients, have_ingredients, need_ingredients, steps, time, difficulty, tips, pairing}

    策略：
    1. LLM 已配置：调用 LLM → 解析 JSON → 失败重试 → 仍失败回退预置菜谱
    2. LLM 未配置：直接返回预置菜谱
    """
    cart_items = cart_items or []

    # 构建购物车部分
    if cart_items:
        cart_section = f"用户购物车中已有食材：{', '.join(cart_items)}\n"
    else:
        cart_section = "用户购物车中暂无食材。\n"

    # 构建额外食材部分
    extra_section = ''
    if extra_ingredients:
        extra_section = f"\n用户额外提供的食材：{extra_ingredients}"

    user_prompt = USER_PROMPT_TEMPLATE.format(
        cart_section=cart_section,
        user_input=user_input or '请推荐一道当季家常菜',
        extra_section=extra_section,
    )

    # 第一次尝试
    content = _call_llm(SYSTEM_PROMPT, user_prompt)
    if content:
        recipe = _parse_recipe(content)
        if recipe:
            return recipe
        # JSON 解析失败，重试一次
        retry_prompt = user_prompt + "\n\n【重要提醒】上一次你返回的内容无法解析为 JSON 格式。请务必只返回一个纯 JSON 对象，不要包含任何 markdown 标记、解释文字或代码块。"
        content2 = _call_llm(SYSTEM_PROMPT, retry_prompt)
        if content2:
            recipe2 = _parse_recipe(content2)
            if recipe2:
                return recipe2

    # LLM 不可用或全部失败：回退到预置菜谱
    return _fallback_recipe(cart_items, user_input)


def _fallback_recipe(cart_items: list[str], user_input: str) -> dict:
    """回退策略：根据输入关键词匹配预置菜谱，没有则随机。"""
    import random

    # 尝试关键词匹配
    user_lower = user_input.lower() if user_input else ''
    for recipe in PRESET_RECIPES:
        for kw in [recipe['name'], recipe['ingredients'][0]]:
            if any(c in user_lower for c in kw if c):
                result = recipe.copy()
                result['source'] = '预置菜谱（LLM 未配置，关键词匹配）'
                return result

    # 随机返回
    recipe = random.choice(PRESET_RECIPES).copy()
    recipe['source'] = '预置菜谱（LLM 未配置或调用失败）'
    return recipe
