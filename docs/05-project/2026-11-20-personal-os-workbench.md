# 2026-11-20 个人版创业OS 工作台（P0 落地）

> 状态：Active · 最后核验：2026-11-20

## 目标
在 billkit 引擎之上长出一个纯本地的个人版创业OS 工作台，把「复核台 + 看板」升级为按 SSOS 方法组织的一体化工作台：信息架构、字段与表单、多维表与筛选组照 SSOS 的方法论复刻，数据仍在本地、离线可用。设计依据见 [个人版创业OS 信息架构与复刻方案](../plans/personal-os-ia.md)。

## 实现内容
- **单文件工作台**：`web/workbench.html` 为单文件、原生 JS、离线、双击即开的工作台，数据内嵌，无需服务器。
- **六空间 + 系统导航**：
  - 工作台：总览、待办
  - 导入：新建导入、批次、来源与映射
  - 交易：全部交易
  - 分类库：分类体系、商户规则、AI 分类
  - 报表：收支看板
  - 导出：导出到账本、导出记录
  - 系统：偏好、数据与隐私
- **交易多维表**：字段类型化（文本 / 日期 / 数字 / 单选 / 复选 / 长文本），视图保存筛选组、排序、分组与列显隐；grid 表格 + 分页，预置「全部 / 待复核 / 异常与大额 / 按收支分组」等视图。
- **表单**：导入与分类相关页面按分组 / 校验 / 单主任务组织。
- **收支看板**：总笔数、收入合计、支出合计、自动率等指标卡，配合收支结构。
- **导出**：导出到账本与导出记录页承接批量出口。

## 数据契约与生成
- `src/billkit/workbench.py`：工作台数据契约装配（`build_dataset` / `field_defs` / `default_views`，schema `billkit.workbench/1`），纯数据、不渲染。
- `scripts/make_workbench.py`：生成器，把分类数据内嵌进单文件 HTML。用法：
  ```bash
  python3 scripts/make_workbench.py --input <原始账单...> --out build/workbench.html \
    [--classified <已分类.csv>] [--batch build/batch.json] [--open]
  ```

## 验收命令
- 生成工作台并双击打开：
  ```bash
  python3 scripts/make_workbench.py --input sample/ledger.sample.csv --out build/workbench.html
  ```
  生成的 `build/workbench.html` 双击即可离线打开。
- 自检门禁：
  ```bash
  bash scripts/verify.sh
  ```
  全绿通过。

## 边界
- **纯本地**：所有处理在本机进行，不联网、不上传。
- **零依赖**：工作台为单文件原生 JS，无前端框架与构建步骤，双击即开。
- **真实数据不入库**：真实账单只在 `data/`，生成产物只在 `build/`，两者由 `.gitignore` 排除；仓库只带 `sample/` 合成示例。
- `web/review.html` 与 `web/dashboard.html` 保留为轻量兼容视图，工作台是新的主入口。
