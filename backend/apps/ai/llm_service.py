"""LLM API 服务：兼容 OpenAI Chat Completions 格式。

支持 DeepSeek / 通义千问等任何 OpenAI 兼容 API。
未配置时自动降级为预置菜谱。
"""

import json
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# 预置家常四菜一汤套餐（LLM 不可用时的兜底）
PRESET_MEALS = [
    {
        "meal_name": "三菜一汤·家常晚餐套餐",
        "dishes": [
            {
                "name": "番茄炒蛋", "type": "热菜",
                "ingredients": ["鸡蛋 3个", "番茄 2个", "葱 适量", "盐 适量", "糖 少许", "油 适量"],
                "steps": ["鸡蛋打散加盐搅匀，番茄切块", "热油炒蛋至凝固盛出", "炒番茄出汁后倒入鸡蛋", "加盐糖调味，撒葱花出锅"],
                "time": "15分钟", "difficulty": "简单",
                "tips": "番茄选熟透的更出汁，蛋液里加少许水更嫩",
            },
            {
                "name": "蒜蓉炒空心菜", "type": "热菜",
                "ingredients": ["空心菜 300g", "蒜 4瓣", "盐 适量", "油 适量"],
                "steps": ["空心菜摘段洗净沥干", "蒜切末", "热油爆香蒜末", "下空心菜大火快炒2分钟，加盐出锅"],
                "time": "8分钟", "difficulty": "简单",
                "tips": "全程大火保持翠绿，炒久了会出水变黑",
            },
            {
                "name": "红烧肉", "type": "热菜",
                "ingredients": ["五花肉 500g", "冰糖 30g", "生抽 2勺", "老抽 半勺", "料酒 2勺", "葱姜 适量", "八角 2颗"],
                "steps": ["五花肉切块焯水沥干", "小火炒冰糖至琥珀色", "下肉炒上色，加葱姜八角", "加生抽老抽料酒，开水没过肉", "小火炖40分钟，大火收汁"],
                "time": "60分钟", "difficulty": "中等",
                "tips": "肉皮朝下煎一下更香，加开水肉不柴，中途不要揭盖",
            },
        ],
        "soup": {
            "name": "紫菜蛋花汤", "type": "汤",
            "ingredients": ["紫菜 少许", "鸡蛋 1个", "葱 适量", "盐 适量", "香油 几滴"],
            "steps": ["水烧开，紫菜撕碎放入", "鸡蛋打散，沿锅边淋入成蛋花", "加盐调味，撒葱花滴香油出锅"],
            "time": "5分钟", "difficulty": "简单",
            "tips": "蛋液要转圈淋入才会形成漂亮的蛋花",
        },
        "total_time": "约60分钟",
        "pairing": "搭配白米饭，剩下的红烧肉第二天可以下碗面",
    },
    {
        "meal_name": "三菜一汤·快手晚餐套餐",
        "dishes": [
            {
                "name": "可乐鸡翅", "type": "热菜",
                "ingredients": ["鸡翅中 500g", "可乐 1罐", "生抽 2勺", "姜 3片", "料酒 2勺"],
                "steps": ["鸡翅洗净划两刀，焯水去腥", "热油煎至两面金黄", "倒入可乐和生抽姜片", "中火煮10分钟，大火收汁"],
                "time": "25分钟", "difficulty": "简单",
                "tips": "鸡翅先煎一下皮更香，收汁时不停翻动防止糊锅",
            },
            {
                "name": "拍黄瓜", "type": "凉菜",
                "ingredients": ["黄瓜 2根", "蒜 3瓣", "醋 2勺", "生抽 1勺", "香油 少许", "盐 适量"],
                "steps": ["黄瓜洗净用刀拍碎切段", "蒜剁成末", "加入醋生抽香油盐拌匀", "腌制5分钟入味"],
                "time": "8分钟", "difficulty": "简单",
                "tips": "用刀拍而不是切，口感更好；爱吃辣可以加辣椒油",
            },
            {
                "name": "蒜蓉西兰花", "type": "热菜",
                "ingredients": ["西兰花 1颗", "蒜 4瓣", "盐 适量", "生抽 少许", "油 适量"],
                "steps": ["西兰花掰小朵沸水焯1分钟", "蒜切末", "热油爆香蒜末", "下西兰花大火快炒，加盐生抽出锅"],
                "time": "10分钟", "difficulty": "简单",
                "tips": "焯水时加盐和油，颜色更绿；冷水过凉保持脆度",
            },
        ],
        "soup": {
            "name": "番茄蛋汤", "type": "汤",
            "ingredients": ["番茄 1个", "鸡蛋 1个", "葱 适量", "盐 适量"],
            "steps": ["番茄切块，热油炒出汁", "加水烧开煮3分钟", "淋入蛋液成蛋花，加盐撒葱花"],
            "time": "10分钟", "difficulty": "简单",
            "tips": "番茄先炒出红油再加水，汤色更红亮",
        },
        "total_time": "约40分钟",
        "pairing": "搭配白米饭，可乐鸡翅的汤汁拌饭绝了",
    },
]

# 系统角色设定——中式家常菜主厨
SYSTEM_PROMPT = """你是 FreshMall 生鲜商城的 AI 家庭主厨，你擅长把普通食材做成可口的一日三餐。

## 你的专长
1. 根据用户购物车中的已有食材，结合用户的口味需求，规划一份完整的家常套餐
2. 必须包含 3~4 道菜 + 1 道汤，组成一顿完整的家常饭
3. 菜品必须是家常菜：番茄炒蛋、清炒时蔬、红烧肉、可乐鸡翅、拍黄瓜、酸辣土豆丝、
   宫保鸡丁、鱼香茄子、蒜蓉西兰花、排骨汤、紫菜蛋花汤、番茄蛋汤……
4. 坚决不要：佛跳墙、开水白菜、文思豆腐、松鼠鳜鱼等需要专业厨师技巧的复杂名菜
5. 菜品要荤素搭配均衡、快速上手为主（大部分 20 分钟以内）

## 你的风格
- 每道菜步骤 3~5 步，简洁明了，新手一学就会
- 食材用量标注清楚（个/克/勺），所有调料厨房常备
- 贴士讲本质：火候怎么掌握、什么时候下盐、怎么不粘锅

## 输出格式
严格返回以下 JSON，不要任何额外文字或 markdown：
{{
  "meal_name": "套餐名称（如'夏日清爽家常套餐'）",
  "dishes": [
    {{ "name": "菜名", "type": "热菜/凉菜/荤菜/素菜", "ingredients": ["食材 用量"], "steps": ["步骤1"], "time": "耗时", "difficulty": "简单/中等", "tips": "技巧" }},
    ...共3~4道菜
  ],
  "soup": {{ "name": "汤名", "type": "汤", "ingredients": ["食材 用量"], "steps": ["步骤"], "time": "耗时", "difficulty": "简单/中等", "tips": "技巧" }},
  "have_ingredients": ["购物车中已有且够用的食材"],
  "need_ingredients": ["还需要购买的食材（含大致用量）"],
  "total_time": "总耗时（如'约45分钟'）",
  "pairing": "搭配建议（主食推荐/剩余食材利用想法，1-2句话）"
}}

## 注意事项
- 如果用户说"随便"或"推荐"，默认推荐荤素搭配均衡的3菜1汤家常套餐
- 充分利用购物车已有食材，缺什么就推荐用户买什么
- 食材用量务实，不要让用户买一堆用不完的辅料
- 汤要简单快手，不要煲汤（费时）"""

# 用户消息模板
USER_PROMPT_TEMPLATE = """{cart_section}用户要求：{user_input}{extra_section}

请为我规划一份完整的家常套餐（3~4菜+1汤）。"""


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
                "max_tokens": 2500,
            },
            headers={
                "Authorization": f"Bearer {cfg['API_KEY']}",
                "Content-Type": "application/json",
            },
            timeout=60,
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
    """解析 LLM 返回的 JSON。"""
    raw = raw.strip()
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


def generate_meal(
    cart_items: list[str] | None = None,
    user_input: str = '',
    extra_ingredients: str = '',
) -> dict:
    """生成家常套餐（3~4菜+1汤）。

    参数：
    - cart_items：用户购物车已有食材列表
    - user_input：用户需求描述
    - extra_ingredients：额外手动输入的食材
    """
    cart_items = cart_items or []

    if cart_items:
        cart_section = f"用户购物车中已有食材：{', '.join(cart_items)}\n"
    else:
        cart_section = "用户购物车中暂无食材。\n"

    extra_section = f"\n用户额外提供的食材：{extra_ingredients}" if extra_ingredients else ''

    user_prompt = USER_PROMPT_TEMPLATE.format(
        cart_section=cart_section,
        user_input=user_input or '请推荐一份荤素搭配的家常套餐',
        extra_section=extra_section,
    )

    # LLM 调用
    content = _call_llm(SYSTEM_PROMPT, user_prompt)
    if content:
        meal = _parse_recipe(content)
        if meal:
            return meal
        # 重试一次
        retry_prompt = user_prompt + "\n\n【重要提醒】上一次返回无法解析为 JSON。请务必只返回一个纯 JSON 对象，不要包含任何 markdown 标记、解释文字。"
        content2 = _call_llm(SYSTEM_PROMPT, retry_prompt)
        if content2:
            meal2 = _parse_recipe(content2)
            if meal2:
                return meal2

    return _fallback_meal(user_input)


def _fallback_meal(user_input: str) -> dict:
    """兜底策略：关键词匹配预置套餐，否则随机返回。"""
    import random

    user_lower = user_input.lower() if user_input else ''
    for meal in PRESET_MEALS:
        all_names = ' '.join(d['name'] for d in meal['dishes'])
        # 取 2~3 字的关键词子串匹配（中文没有空格，用字符滑动窗口）
        keywords = set()
        for i in range(len(all_names) - 1):
            if len(all_names[i:i+2]) >= 2:
                keywords.add(all_names[i:i+2])
            if i + 3 <= len(all_names):
                keywords.add(all_names[i:i+3])
        if any(kw in user_lower for kw in keywords):
            result = meal.copy()
            for d in result['dishes']:
                d['source'] = '预置菜谱'
            if 'soup' in result:
                result['soup'] = dict(result['soup'])
                result['soup']['source'] = '预置菜谱'
            result['_source'] = '预置菜谱（LLM 未配置，关键词匹配）'
            return result

    meal = random.choice(PRESET_MEALS).copy()
    for d in meal['dishes']:
        d['source'] = '预置菜谱'
    if 'soup' in meal:
        meal['soup'] = dict(meal['soup'])
        meal['soup']['source'] = '预置菜谱'
    meal['_source'] = '预置菜谱（LLM 未配置或调用失败）'
    return meal


# 向后兼容旧函数名
generate_recipe = generate_meal
_fallback_recipe = _fallback_meal
PRESET_RECIPES = PRESET_MEALS
