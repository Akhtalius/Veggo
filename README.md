# FreshMall 在线生鲜商城系统

> 技术栈：Django 4.x + DRF + Vue 3 + Element Plus + Pinia + Axios
> 开发模型：增量模型（详见 `todo.md`）

## 项目结构

```
Veggo/
├── backend/                # Django 后端
│   ├── apps/               # 业务应用
│   │   ├── users/          # 会员系统（含微博 OAuth）
│   │   ├── products/       # 商品模块（分类/商品）
│   │   ├── cart/           # 购物车
│   │   ├── orders/         # 订单 + 支付
│   │   └── ai/             # AI 智能菜谱
│   ├── freshmall/          # Django 项目配置
│   │   └── settings/       # 分环境配置（base/dev/prod）
│   ├── manage.py
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/               # Vue 3 前端
│   ├── src/
│   │   ├── api/            # Axios 封装 + 各模块 API
│   │   ├── components/     # 通用组件
│   │   ├── router/         # 路由配置
│   │   ├── stores/         # Pinia 状态管理
│   │   ├── views/          # 页面组件
│   │   └── main.js
│   ├── test/               # Vitest 单元测试
│   └── vite.config.js
├── todo.md                 # 增量开发 TODO 清单
└── 需求分析-在线生鲜商城系统.md
```

## 本地运行

### 后端

```bash
cd backend
# 创建并激活 venv（uv 管理）
uv venv .venv --python ~/.local/bin/python
uv pip install --python .venv/bin/python -r requirements.txt

# 数据库迁移
.venv/bin/python manage.py migrate

# 创建超级用户（访问 Admin）
.venv/bin/python manage.py createsuperuser

# 启动开发服务器
.venv/bin/python manage.py runserver
```

### 前端

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173（代理 /api → 后端 8000）
```

## 测试

```bash
# 后端
cd backend && .venv/bin/python -m pytest

# 前端
cd frontend && npx vitest run
```

## 配置说明

- 后端三方配置（微博 OAuth / 支付宝沙箱 / LLM）在 `freshmall/settings/base.py` 占位，
  生产环境通过环境变量注入（见 `prod.py`）。
- 前端 API 地址通过 `.env.development` / `.env.production` 的 `VITE_API_BASE` 配置。
