# 仓库地图（脚本生成）

> ⚠️ **本文件由脚本自动生成，禁止手工改正文**；责任描述只改「人工批注」区，重跑不覆盖它。
> 状态：自动生成，当前有效性以代码指纹比对结果为准。
> 生成时间：`2026-12-26 15:31:46` · 生成命令：`python3 "$CTX_KIT/bin/ctx" map --root . --out docs/agents`
> 代码指纹 tree_hash：`678aa6c1521bd6c0f844ddc745a8d4a1d2799469674358f2ca0ebab5ee2b541c`（按源码与包清单的路径和内容计算）

- 源码文件：**59** 个 · 约 **0.6 MB**
- 语言分布：Python 46、TSX 5、JS 4、TS 3、Shell 1

## 1. 目录与源码规模

| 目录 | 源码文件 | 体积 | 修改前 |
|---|---|---|---|
| `src/` | 36 | 145 KB | 查项目约定 |
| `scripts/` | 11 | 38 KB | 查项目约定 |
| `web/` | 11 | 428 KB | 查项目约定 |
| `tests/` | 1 | 33 KB | 查项目约定 |

> 模块职责和修改权限见项目约定。

## 2. 关键入口（优先读这些）

- `src/billkit/__main__.py`
- `src/billkit/cli.py`
- `src/billkit/server/app.py`
- `web/src/js/app.js`

## 3. 被引用较多的文件（最多 15 项）

| 文件 | 引用文件数 | 谁在依赖它 |
|---|---|---|
| `src/billkit/core.py` | 7 | src/billkit/classify_ai.py, src/billkit/cli.py, src/billkit/exporters/__init__.py, src/billkit/exporters/base.py … |
| `src/billkit/adapters/base.py` | 6 | src/billkit/adapters/alipay.py, src/billkit/adapters/cmb.py, src/billkit/adapters/generic.py, src/billkit/adapters/icbc.py … |
| `src/billkit/server/__init__.py` | 5 | src/billkit/cli.py, src/billkit/server/app.py, src/billkit/server/handlers.py, src/billkit/server/static.py … |
| `src/billkit/__init__.py` | 4 | src/billkit/cli.py, src/billkit/server/app.py, src/billkit/server/static.py, src/billkit/workbench.py |
| `src/billkit/server/config.py` | 4 | src/billkit/server/app.py, src/billkit/server/auth.py, src/billkit/server/handlers.py, src/billkit/server/static.py |
| `web/src/lib/core.ts` | 4 | web/src/app.tsx, web/src/layout.tsx, web/src/ui.tsx, web/src/views.tsx |
| `web/src/ui.tsx` | 3 | web/src/app.tsx, web/src/layout.tsx, web/src/views.tsx |
| `src/billkit/knowledge.py` | 2 | src/billkit/cli.py, src/billkit/server/app.py |
| `src/billkit/reconcile.py` | 2 | src/billkit/cli.py, src/billkit/server/handlers.py |
| `src/billkit/batch.py` | 1 | src/billkit/server/app.py |
| `src/billkit/cli.py` | 1 | src/billkit/__main__.py |
| `src/billkit/income_sources.py` | 1 | src/billkit/core.py |
| `src/billkit/merchant_dict.py` | 1 | src/billkit/core.py |
| `src/billkit/adapters/cmb_pdf.py` | 1 | src/billkit/adapters/__init__.py |
| `src/billkit/adapters/mapping.py` | 1 | src/billkit/adapters/__init__.py |

> 按静态导入估算，动态注册和跨服务调用需另查源码与测试。

## 4. 关键文件里定义了什么（枢纽 + 入口）

- `src/billkit/core.py` → `_norm`, `is_self_or_platform`, `is_org`, `is_income_payer`, `income_kind`, `looks_invest_or_interest`, `kw_lookup`, `campus_rule`, `src_account`, `_amt`, `classify_rows`, `read_csv` …(+12)
- `src/billkit/adapters/base.py` → `clean`, `norm_dt`, `parse_amount`, `parse_signed`, `valid_dt`, `looks_number`, `map_type`, `original`
- `src/billkit/server/__init__.py` → （无顶层定义 / 未抽出）
- `src/billkit/__init__.py` → （无顶层定义 / 未抽出）
- `src/billkit/server/config.py` → `env`
- `web/src/lib/core.ts` → `AnyObj`, `WB`, `TAX`, `FIELDS`, `FMAP`, `PROD_HOST`, `WB_USER`, `setUser`, `db`, `loadJSON`, `saveJSON`, `PKEY` …(+90)
- `web/src/ui.tsx` → `Icon`, `Btn`, `KpiGrid`, `Badge`, `Chip`, `EmptyState`, `Bars`, `LineChart`, `sx`, `sy`, `DataTable`, `Toaster`
- `src/billkit/knowledge.py` → `load_knowledge`, `save_knowledge`, `learn_from_rows`
- `src/billkit/reconcile.py` → `_amt`, `_direction`, `reconcile`, `format_report`
- `src/billkit/batch.py` → `file_sha256`, `datetime_window`, `make_manifest`, `write_manifest`, `read_manifest`, `filter_incremental`, `diff_manifests`
- `src/billkit/cli.py` → `_emit_json_or_human`, `_load_input`, `_mapping`, `_load_db_rows`, `_write_db_rows`, `build_parser`, `_targets`, `_apply_profile`, `dispatch`, `_cmd_all`, `_err`, `main`
- `src/billkit/income_sources.py` → `normalize`, `_repo_profiles_path`, `load_income_sources`, `match_income_source`
- `src/billkit/merchant_dict.py` → `merchant_lookup`
- `src/billkit/adapters/cmb_pdf.py` → `parse`
- `src/billkit/adapters/mapping.py` → `parse_with_mapping`
- `src/billkit/__main__.py` → （无顶层定义 / 未抽出）
- `src/billkit/server/app.py` → `_load_rows`, `Handler`, `run`
- `web/src/js/app.js` → `loadJSON`, `saveJSON`, `taxCustomL1`, `saveCustomL1`, `taxL1`, `addCustomL1`, `delCustomL1`, `isCustomL1`, `baseL2`, `taxL2All`, `mergedFieldOptions`, `renderTabs` …(+5)

> 只列这些关键文件的顶层定义（模块级 API），不做全库符号排行——后者按词频排会被通用名淹没，无意义。

## 5. 人工批注（重跑不覆盖）

<!-- MANUAL:BEGIN -->
（写：每个目录的真实职责 / 哪个模块最容易出事 / 新人从哪看起。脚本不动这一段。）
<!-- MANUAL:END -->
