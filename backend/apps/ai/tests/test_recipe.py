"""AI 菜谱模块单元测试——家常套餐版。"""

import json
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from apps.ai.llm_service import _parse_recipe, _fallback_meal, PRESET_MEALS


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_meal_returns_fallback_when_llm_unconfigured(api_client):
    """LLM 未配置时，返回预置套餐（含 dishes/soup）。"""
    resp = api_client.post('/api/ai/recipe/', {
        'user_input': '随便推荐',
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert 'meal_name' in data
    assert 'dishes' in data
    assert len(data['dishes']) >= 2
    assert 'soup' in data
    assert data['soup']['type'] == '汤'


@pytest.mark.django_db
def test_meal_empty_input_defaults(api_client):
    """空输入使用默认。"""
    resp = api_client.post('/api/ai/recipe/', {}, format='json')
    assert resp.status_code == 200
    assert 'dishes' in resp.json()


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_meal_llm_returns_full_plan(mock_call, api_client):
    """LLM 返回完整四菜一汤套餐。"""
    plan = json.dumps({
        "meal_name": "夏日清爽家常套餐",
        "dishes": [
            {"name": "番茄炒蛋", "type": "热菜", "ingredients": ["鸡蛋 3个", "番茄 2个"], "steps": ["鸡蛋打散", "炒蛋盛出", "炒番茄加蛋"], "time": "15分钟", "difficulty": "简单", "tips": "蛋液加少许水更嫩"},
            {"name": "拍黄瓜", "type": "凉菜", "ingredients": ["黄瓜 2根", "蒜 3瓣"], "steps": ["黄瓜拍碎切段", "加醋生抽蒜末拌匀"], "time": "8分钟", "difficulty": "简单", "tips": "用刀拍不切口感更好"},
            {"name": "清炒西兰花", "type": "素菜", "ingredients": ["西兰花 1颗", "蒜 4瓣"], "steps": ["焯水1分钟", "爆香蒜末", "大火快炒"], "time": "10分钟", "difficulty": "简单", "tips": "焯水加盐油颜色更绿"},
        ],
        "soup": {"name": "紫菜蛋花汤", "type": "汤", "ingredients": ["紫菜 少许", "鸡蛋 1个"], "steps": ["水烧开放紫菜", "淋入蛋液"], "time": "5分钟", "difficulty": "简单", "tips": "蛋液转圈淋入成花"},
        "have_ingredients": ["鸡蛋", "番茄", "黄瓜"],
        "need_ingredients": ["西兰花", "紫菜"],
        "total_time": "约35分钟",
        "pairing": "配白米饭，剩的黄瓜可以明天做凉面",
    })
    mock_call.return_value = plan

    resp = api_client.post('/api/ai/recipe/', {'user_input': '清淡点'}, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['meal_name'] == '夏日清爽家常套餐'
    assert len(data['dishes']) == 3
    assert data['soup']['name'] == '紫菜蛋花汤'
    assert len(data['need_ingredients']) == 2


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_meal_llm_retries_then_fallback(mock_call, api_client):
    """LLM 返回非 JSON 重试后仍失败回退。"""
    mock_call.return_value = '对不起我不知道做什么菜'
    resp = api_client.post('/api/ai/recipe/', {'user_input': ''}, format='json')
    assert resp.status_code == 200
    assert mock_call.call_count == 2
    assert 'dishes' in resp.json()


def test_parse_recipe_valid_json():
    assert _parse_recipe('{"name": "test"}') == {"name": "test"}


def test_parse_recipe_invalid_json():
    assert _parse_recipe('not json') is None


def test_preset_meals_valid():
    """预置套餐格式正确。"""
    assert len(PRESET_MEALS) >= 2
    for meal in PRESET_MEALS:
        assert 'meal_name' in meal
        assert len(meal['dishes']) >= 2
        assert 'soup' in meal
        for dish in meal['dishes'] + [meal['soup']]:
            assert 'name' in dish
            assert 'ingredients' in dish
            assert 'steps' in dish


def test_fallback_meal_keyword_match():
    """关键词匹配：'红烧排骨'应匹配含'红烧'的套餐。"""
    meal = _fallback_meal('我想吃红烧排骨')
    names = [d['name'] for d in meal['dishes']]
    assert any('红' in n for n in names)
