# 前后端一体化架构（在线优先）

> 状态：Active · 2026-11-21 · 权威实现：`src/billkit/server/`、`web/src/`、`web/dist-app/`、`web/dist/`
> 本文是本轮「前后端完全工程化」的设计与落地说明，取代零散描述。

## 1. 目标与非目标

**目标**
- **在线版本**是一等公民：浏览器访问服务 → 加载工程化 React SPA（哈希静态资源）→ 走 JSON API 读写，而不是「一个内嵌整包数据的 HTML」。
- **离线版本**保留为分发形态：同一套前端源码打成单文件 HTML，双击即开。
- 前后端**各司其职**：后端拥有数据与持久化；前端只做视图与交互。
- 工程化：单一源码、双构建、清晰分层、可测试、可部署（含 Docker）、可本地全栈联调。

**非目标**
- 不引入第三方 Python 运行时依赖（`dependencies=[]` 是项目立身之本；不引入 FastAPI/Flask）。
- 不做多站点/多租户 SaaS 能力（个人版仅「一个账号一台机器」语义，账号隔离已在 store 层）。
- 不改变 Python ETL 引擎（`core/adapters/exporters`）。

## 2. 现状问题（本轮要消除的）
- 在线 `/` 由服务端**渲染旧 vanilla**（`/src/js/app.js`），工程化 React 只用于离线单文件 → 两套前端不一致。
- 数据以整包 `window.__WORKBENCH__` 内嵌在 HTML，不是真正的 API 驱动。
- 后端 `app.py` 单文件混杂：路由、静态、认证、业务、导出耦合；无 CORS、无 API 版本、无 SPA fallback。
- 无开发联调流（前端热更 + 后端 API）、无部署产物（Docker/环境变量）、无构建脚本统一。

## 3. 目标架构

```
                       ┌────────────────────────────────────────────┐
   浏览器(在线)  ─────▶  │  HTTP 服务（Python 标准库，零第三方依赖）        │
                       │  server/                                    │
                       │   · 静态托管 web/dist-app（哈希 assets）      │
                       │   · SPA fallback（前端路由）                  │
                       │   · 首页注入初始数据 window.__WORKBENCH__     │
                       │   · REST API /api/v1/*  （JSON）             │
                       │   · 认证/账号隔离 · CORS · OPTIONS           │
                       │  store(SQLite, 按账号隔离) · migrate(Flyway) │
                       └───────────────┬────────────────────────────┘
                                       │ SQLite
   浏览器(离线)  ── 单文件 workbench.html（内联 dist/workbench.js+css+数据）
```

### 3.1 前端：单一源码，双构建
| 产物 | 命令 | 内容 | 用途 |
|---|---|---|---|
| `web/dist-app/` | `npm run build:app`（`vite build`，`vite.config.ts`） | `index.html` + `assets/index-<hash>.js/.css` | 在线 SPA（服务端托管） |
| `web/dist/` | `npm run build:offline`（`vite.config.offline.ts`，lib/iife） | `workbench.js` + `workbench.css` | 离线单文件（`webuild.py` 内联） |

- 源码同一套 `web/src`（React + TS + 设计 token）。离线用 IIFE，在线用 ESM 哈希资源。
- 初始数据统一读 `window.__WORKBENCH__`：在线由服务端注入、离线由构建内嵌；离线未注入时回退 DEMO。
- 在线鉴权态由服务端注入 `window.__WB_AUTH__`（`ok`/`required`），前端据此显示登录门禁。
- 开发：`npm run dev`（Vite :5173，`/api` 代理到后端 :8787）。

### 3.2 后端：分层（目标结构，R1 落地）
```
server/
  config.py    环境配置（BILLKIT_* / 端口 / DB / 认证 base）
  auth.py      账号解析（SSOS cookie / dev 账号 / local）
  router.py    路由表与分发（/api/v1/*）+ JSON 错误封套
  static.py    静态资源 + SPA fallback + 首页注入
  handlers.py  业务处理（bootstrap/rows/budget/knowledge/export/reconcile）
  store.py     SQLite 持久化（既有）
  migrate.py   Flyway 迁移（既有）
  app.py       装配入口（run）
```
- 当前 R0 已把「静态托管 + SPA fallback + 注入 + /api/v1 别名 + CORS」并入 `app.py`；R1 再拆分为上表模块，保持行为不变。

### 3.3 API（版本化 `/api/v1/*`；保留 `/api/*` 兼容别名）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/v1/health` | 健康检查（含行数） |
| GET | `/api/v1/bootstrap` | 全量数据集（fields/views/rows/stats/meta） |
| GET/POST | `/api/v1/budget` | 读/写月度预算 |
| POST | `/api/v1/rows/{id}` | 更新单行（复核改分类，持久化） |
| POST | `/api/v1/rows` | 新增一行（单笔补录） |
| POST | `/api/v1/rows/bulk` | 批量归类（白名单字段） |
| GET | `/api/v1/export?target=firefly` | 按目标导出 |
| GET/POST | `/api/v1/knowledge` | 读/写知识库 |
| GET | `/api/v1/reconcile` | 资金体检 |

- 统一错误封套 `{\"ok\": false, \"error\": \"...\"}`；成功 `{\"ok\": true, ...}`。
- 认证失败 `401`；账号由 `BILLKIT_DEV_ACCOUNT` / `BILLKIT_LOCAL_ACCOUNT` / SSOS Cookie 解析，数据按账号隔离。

### 3.4 配置（环境变量）
| 变量 | 作用 | 默认 |
|---|---|---|
| `BILLKIT_DB` / `--db` | SQLite 路径 | `build/billkit.db` |
| `BILLKIT_HOST` / `--host` | 监听地址 | `127.0.0.1` |
| `BILLKIT_PORT` / `--port` | 端口 | `8787` |
| `BILLKIT_AUTH_BASE` | 生产：SSOS 会话校验 base；设了即要求登录 | 空（本地单机） |
| `BILLKIT_LOCAL_ACCOUNT` | 单机账号 | `local` |
| `BILLKIT_DEV_ACCOUNT` | 联调强制账号 | 空 |
| `VITE_API_BASE` | 前端跨域 API base（可选） | 同源 |

## 4. 开发与部署

**本地全栈联调（热更）**
```bash
# 终端1：后端
pip install -e . && billkit serve --input sample/ledger.sample.csv --db build/billkit.db --port 8787
# 终端2：前端
cd web && npm install && npm run dev      # http://127.0.0.1:5173 ，/api 代理到 8787
```

**在线（生产）**
```bash
cd web && npm run build                    # 生成 dist-app + dist
billkit serve --db build/billkit.db --host 0.0.0.0 --port 8787
# 访问 http://<host>:8787/  → 托管 SPA
```

**Docker（R2 落地）**：`Dockerfile`（多阶段：node 构建 dist-app → python 运行时） + `docker-compose.yml`（挂卷持久化 `build/`）。

## 5. 质量门禁
- `bash scripts/verify.sh` 全绿：文档结构 / 记忆体系 / 单测（含 `test_server_health` 起服务测 `/api/health`、`/api/v1/bootstrap`、`/` 返回 SPA、改行/预算持久化）/ sample 全流程 / web 装配 / firefly / beancount / workbench。
- 服务端测试覆盖在线关键路径：`/` 200 + 注入数据 + `id="root"`；`/api/v1/*` 200。

## 6. 迁移阶段与状态
| 阶段 | 内容 | 状态 |
|---|---|---|
| R0 | 在线 SPA：dist-app + 服务端托管/注入/SPA fallback + /api/v1 + CORS + SPA 鉴权注入 | **已完成** |
| R1 | 后端拆层（config/auth/static/handlers + Handler 作 router） | **已完成** |
| R2 | 开发/部署工程：dev proxy、统一构建脚本、Dockerfile+compose、README runbook | **已完成** |
| R3 | 质量：API 测试（已并入 verify）、类型/构建检查；（CI 待接入，因 verify 依赖 flyway CLI） | 部分完成 |
