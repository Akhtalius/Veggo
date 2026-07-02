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
def test_recipe_llm_returns_valid_json(mock_call, api_client):
    """LLM 返回正确 JSON 时直接解析。"""
    recipe_json = json.dumps({
        "name": "葱烧豆腐",
        "ingredients": ["豆腐 1块", "葱 2根", "生抽 1勺"],
        "steps": ["豆腐切块煎至两面金黄", "加葱段和生抽翻炒"],
        "time": "12分钟",
        "difficulty": "简单",
        "tips": "嫩豆腐煎之前焯水不易碎",
    })
    mock_call.return_value = recipe_json

    resp = api_client.post('/api/ai/recipe/', {
        'ingredients': '豆腐、葱',
        'user_input': '快手素菜',
    }, format='json')
    assert resp.status_code == 200
    data = resp.json()
    assert data['name'] == '葱烧豆腐'
    assert len(data['steps']) == 2


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_returns_markdown_wrapped_json(mock_call, api_client):
    """LLM 返回 markdown 包裹的 JSON 时正确解析。"""
    mock_call.return_value = '''```json
{
  "name": "蒜蓉菠菜",
  "ingredients": ["菠菜 300g", "蒜 3瓣"],
  "steps": ["菠菜洗净", "热油爆香蒜", "下菠菜快炒", "加盐出锅"],
  "time": "5分钟",
  "difficulty": "简单",
  "tips": "大火快炒保持翠绿"
}
```'''

    resp = api_client.post('/api/ai/recipe/', {
        'ingredients': '菠菜、蒜',
        'user_input': '',
    }, format='json')
    assert resp.status_code == 200
    assert resp.json()['name'] == '蒜蓉菠菜'


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_retries_on_invalid_json(mock_call, api_client):
    """LLM 返回非 JSON 时重试一次，仍失败回退预置菜谱。"""
    mock_call.return_value = '抱歉，我无法生成菜谱'  # 非 JSON

    resp = api_client.post('/api/ai/recipe/', {
        'ingredients': '土豆',
        'user_input': '',
    }, format='json')
    assert resp.status_code == 200
    assert mock_call.call_count == 2  # 第一次 + 重试
    # 应回退到预置菜谱
    assert 'source' in resp.json()


@pytest.mark.django_db
@patch('apps.ai.llm_service._call_llm')
def test_recipe_llm_returns_json_with_extra_text(mock_call, api_client):
    """LLM 返回 JSON 前后带额外文字时能提取。"""
    mock_call.return_value = '好的，以下是菜谱：\n{"name":"白灼虾","ingredients":["虾 300g","姜 3片"],"steps":["水烧开","放姜和虾煮3分钟"],"time":"8分钟","difficulty":"简单","tips":"虾变红立即捞出"}'

    resp = api_client.post('/api/ai/recipe/', {}, format='json')
    assert resp.status_code == 200
    assert resp.json()['name'] == '白灼虾'


def test_parse_recipe_valid_json():
    """_parse_recipe 正确 JSON 直接解析。"""
    result = _parse_recipe('{"name": "test"}')
    assert result == {"name": "test"}


def test_parse_recipe_invalid_json():
    """_parse_recipe 无效 JSON 返回 None。"""
    assert _parse_recipe('not json') is None


def test_parse_recipe_json_within_text():
    """_parse_recipe 文本中的 JSON 对象被提取。"""
    result = _parse_recipe('some text {"name": "extracted"} more text')
    assert result == {"name": "extracted"}


def test_preset_recipes_exist():
    """预置菜谱不为空且格式正确。"""
    assert len(PRESET_RECIPES) >= 3
    for recipe in PRESET_RECIPES:
        assert 'name' in recipe
        assert 'ingredients' in recipe
        assert 'steps' in recipe
        assert 'time' in recipe
        assert 'difficulty' in recipe


def test_fallback_recipe_returns_valid():
    """兜底菜谱格式正确。"""
    recipe = _fallback_recipe('', '')
    assert 'name' in recipe
    assert 'ingredients' in recipe
    assert 'steps' in recipe
