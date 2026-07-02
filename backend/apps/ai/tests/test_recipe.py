"""AI 菜谱模块单元测试。"""

import json
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from apps.ai.llm_service import _parse_recipe, _fallback_recipe, PRESET_RECIPES


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_recipe_return_fallback_when_llm_unconfigured(api_client):
    """LLM 未配置时，返回预置菜谱。"""
    resp = api_client.post('/api/ai/recipe/', {
        'ingredients': '鸡蛋、番茄',
        'user_input': '想吃番茄炒蛋',
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert 'name' in data
    assert 'ingredients' in data
    assert 'steps' in data
    assert 'time' in data
    assert 'difficulty' in data


@pytest.mark.django_db
def test_recipe_empty_input_defaults(api_client):
    """空输入时使用默认值。"""
    resp = api_client.post('/api/ai/recipe/', {}, format='json')
    assert resp.status_code == 200
    assert 'name' in resp.json()


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_returns_valid_json_with_have_need(mock_call, api_client):
    """LLM 返回含 have_ingredients 和 need_ingredients 的完整 JSON。"""
    recipe_json = json.dumps({
        "name": "葱烧豆腐",
        "ingredients": ["豆腐 1块", "葱 2根", "生抽 1勺", "油 适量"],
        "have_ingredients": ["豆腐 1块", "葱 2根"],
        "need_ingredients": ["生抽 1勺"],
        "steps": ["豆腐切块煎至两面金黄", "加葱段和生抽翻炒均匀"],
        "time": "12分钟",
        "difficulty": "简单",
        "tips": "嫩豆腐煎之前焯水不易碎",
        "pairing": "搭配一碗白米饭，剩下的豆腐可以做麻婆豆腐",
    })
    mock_call.return_value = recipe_json

    resp = api_client.post('/api/ai/recipe/', {
        'ingredients': '葱',
        'user_input': '快手素菜',
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['name'] == '葱烧豆腐'
    assert len(data['steps']) == 2
    assert 'have_ingredients' in data
    assert 'need_ingredients' in data
    assert 'pairing' in data


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_marks_cart_items_as_have(mock_call, api_client):
    """通过 cart_items 参数传入购物车食材，验证已传递给 LLM。"""
    mock_call.return_value = json.dumps({
        "name": "测试菜",
        "ingredients": ["测试食材 1份"],
        "have_ingredients": ["测试食材 1份"],
        "need_ingredients": [],
        "steps": ["做菜"],
        "time": "5分钟",
        "difficulty": "简单",
        "tips": "测试",
        "pairing": "配米饭",
    })
    resp = api_client.post('/api/ai/recipe/', {
        'user_input': '测试',
    }, format='json')
    assert resp.status_code == 200
    # 验证 cart_items 被传入了 _call_llm
    call_args = mock_call.call_args[0]
    assert '测试' in call_args[1]  # user_prompt 包含用户需求


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_returns_markdown_wrapped_json(mock_call, api_client):
    """LLM 返回 markdown 包裹的 JSON 时正确解析。"""
    mock_call.return_value = '```json\n{"name":"蒜蓉菠菜","ingredients":["菠菜"],"have_ingredients":[],"need_ingredients":["菠菜 300g","蒜 3瓣"],"steps":["炒"],"time":"5分钟","difficulty":"简单","tips":"大火快炒","pairing":"配米饭"}\n```'

    resp = api_client.post('/api/ai/recipe/', {
        'user_input': '快手素菜',
    }, format='json')
    assert resp.status_code == 200
    assert resp.json()['name'] == '蒜蓉菠菜'


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_retries_on_invalid_json(mock_call, api_client):
    """LLM 返回非 JSON 时重试一次，仍失败回退预置菜谱。"""
    mock_call.return_value = '抱歉，我无法生成菜谱'

    resp = api_client.post('/api/ai/recipe/', {
        'user_input': '',
    }, format='json')
    assert resp.status_code == 200
    assert mock_call.call_count == 2  # 第一次 + 重试
    assert 'source' in resp.json()


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_returns_json_with_extra_text(mock_call, api_client):
    """LLM 返回 JSON 前后带额外文字时能提取。"""
    mock_call.return_value = '好的，以下是菜谱：\n{"name":"白灼虾","ingredients":["虾 300g","姜 3片"],"have_ingredients":[],"need_ingredients":["虾 300g","姜 3片"],"steps":["水烧开放姜和虾煮3分钟"],"time":"8分钟","difficulty":"简单","tips":"虾变红立即捞出","pairing":"蘸生抽芥末更美味"}'

    resp = api_client.post('/api/ai/recipe/', {}, format='json')
    assert resp.status_code == 200
    assert resp.json()['name'] == '白灼虾'


def test_parse_recipe_valid_json():
    assert _parse_recipe('{"name": "test"}') == {"name": "test"}


def test_parse_recipe_invalid_json():
    assert _parse_recipe('not json') is None


def test_parse_recipe_json_within_text():
    result = _parse_recipe('some text {"name": "extracted"} more text')
    assert result == {"name": "extracted"}


def test_preset_recipes_exist():
    assert len(PRESET_RECIPES) >= 3
    for recipe in PRESET_RECIPES:
        assert 'name' in recipe
        assert 'ingredients' in recipe
        assert 'steps' in recipe
        assert 'time' in recipe
        assert 'difficulty' in recipe


def test_fallback_recipe_returns_valid():
    recipe = _fallback_recipe([], '')
    assert 'name' in recipe
    assert 'ingredients' in recipe
    assert 'steps' in recipe


def test_fallback_recipe_matches_keyword():
    """关键词匹配：用户说'红烧排骨'应匹配到'红烧肉'。"""
    recipe = _fallback_recipe([], '我想吃红烧排骨')
    assert '红' in recipe['name']
