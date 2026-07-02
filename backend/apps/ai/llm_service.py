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
            "五花肉切2cm方块，冷水下锅焯去血沫，捞出沥干",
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
            "蒜剁成蓉，一半用热油炸至金黄，与生蒜混合",
            "盘中铺粉丝，摆上虾，淋上金银蒜",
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

PROMPT_TEMPLATE = """你是一个专业厨师和营养师。根据用户需求推荐一道菜谱。

用户现有食材：{ingredients}
用户需求：{user_input}

请返回恰好以下 JSON 格式（不要包含任何其他文字）：
{{
  "name": "菜名",
  "ingredients": ["食材用量1", "食材用量2"],
  "steps": ["步骤1", "步骤2"],
  "time": "制作时间（如30分钟）",
  "difficulty": "难度（简单/中等/困难）",
  "tips": "烹饪小贴士"
}}

要求：
1. 菜谱应尽量利用用户现有食材，不足部分可补充常见调料
2. 步骤简洁清晰，4-6步为宜
3. 食材用量标注清楚"""


def _call_llm(prompt: str) -> str | None:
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
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.8,
                "max_tokens": 800,
            },
            headers={
                "Authorization": f"Bearer {cfg['API_KEY']}",
                "Content-Type": "application/json",
            },
            timeout=30,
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
        # 尝试从文本中提取 JSON 对象
        start = raw.find('{')
        end = raw.rfind('}')
        if start != -1 and end > start:
            try:
                return json.loads(raw[start:end + 1])
            except json.JSONDecodeError:
                pass
    return None


def generate_recipe(ingredients: str, user_input: str) -> dict:
    """生成菜谱主入口。

    输入：用户已有食材文字 + 需求描述
    返回：{name, ingredients, steps, time, difficulty, tips}

    策略：
    1. LLM 已配置：调用 LLM → 解析 JSON → 一次失败则重试 → 仍失败回退预置菜谱
    2. LLM 未配置：直接返回预置菜谱
    """
    prompt = PROMPT_TEMPLATE.format(ingredients=ingredients, user_input=user_input)

    # 第一次尝试
    content = _call_llm(prompt)
    if content:
        recipe = _parse_recipe(content)
        if recipe:
            return recipe
        # JSON 解析失败，重试一次（带重试提示）
        retry_prompt = prompt + "\n\n注意：上一次没有返回正确的 JSON 格式，请务必只返回 JSON 对象，不要包含任何其他文字。"
        content2 = _call_llm(retry_prompt)
        if content2:
            recipe2 = _parse_recipe(content2)
            if recipe2:
                return recipe2

    # LLM 不可用或全部失败：回退到预置菜谱
    return _fallback_recipe(ingredients, user_input)


def _fallback_recipe(ingredients: str, user_input: str) -> dict:
    """回退策略：从预置菜谱随机返回一个。"""
    import random
    recipe = random.choice(PRESET_RECIPES).copy()
    recipe['source'] = '预置菜谱（LLM 未配置或调用失败）'
    return recipe
