# 表格组件与在线处理方案（Reference）

> 状态：Active · 最后核验：2026-11-20 · 权威实现：`web/`（纯前端零依赖）

本文记录「产品自有表格的在线处理」的组件选型与实现约束，供后续会话直接引用，不必重复调研。

## 1. 用途与边界
- 场景：billkit 复核工作台「交易明细」等**自有结构化数据**的在线处理。
- 优先级：**筛选为主、字段/值映射为核心、公式极少**。
- 数据归属：数据存自身后端（SQLite / 批次），表格只是视图与编辑器；**不承担打开用户上传 xlsx 的职责**。

## 2. 关键约束（决定选型）
- 前端是**纯前端、零依赖、单文件 HTML**：`scripts/build_web.py` 把 `web/workbench.template.html` + `web/src/css` + `web/src/js/app.js` 拼成 `web/workbench.html`（构建产物；带数据版由 `scripts/make_workbench.py` 生成）。
- 因此**不得引入 CDN 依赖，也不得引入需打包或框架（React/Vue）的组件**；产物离线双击即开。

## 3. 候选对比
| 方案 | 协议 | 定位 | 筛选能力 | 嵌入成本 | 主要坑 |
| --- | --- | --- | --- | --- | --- |
| Univer | 核心 Apache-2.0，Pro 商业 | 可嵌入在线 Office SDK（表格/文档），Luckysheet 继任 | 中（偏自由表格） | 高：需构建/框架 | 复杂公式、协同等在 Pro；包体重 |
| FortuneSheet | MIT | Luckysheet 的 TypeScript 重写组件 | 中 | 中：需构建 | 公式弱、团队小 |
| Luckysheet | MIT | 老牌国产开源表格 | 中 | 中 | 已基本停更 |
| Handsontable | HANDSONCODE 商业许可（非商用免费） | 类 Excel 表格控件 | 强（含筛选与 Excel 手感） | 中 | **商业使用需购买授权** |
| AG Grid Community | MIT（企业功能付费） | 高性能数据网格 | 强（列筛选 / Quick Filter / 外部筛选） | 低-中（可 UMD 本地 vendor） | 区域选择 / 批量粘贴 / 填充柄 / Set Filter / Advanced Filter / 公式属 Enterprise |
| OnlyOffice Docs 社区版 | AGPL-3.0 | 完整在线 Office（含 xlsx） | 强 | 高：需部署 Document Server | AGPL 有传染性；资源重 |
| TanStack Table | MIT | headless 表格逻辑 | 取决于自建 UI | 低 | 需自己写全部 UI |

## 4. 结论与取舍
在「零依赖单文件」约束下，**沿用并增强现有 vanilla JS 表格与筛选引擎（`web/src/js/app.js`），不整体引入 AG Grid / Univer 等重组件**。
- 现有引擎已具备：类型化字段、列排序 / 显隐 / 分组、条件组筛选、视图保存、日期范围条（见第 5 节）。
- 仅当出现**必须的 Excel 手感（区域框选 / 批量粘贴 / 填充柄）或超大数据量**时才评估引入；届时须把独立版（UMD）vendor 到 `web/vendor/` 并接入 `build_web.py`，**不走 CDN**。

## 5. 筛选能力要点（实现参考）
- 条件模型（对齐飞书多维表格）：整体「满足全部 / 任一」，多条件组时每组另有「组内全部 / 任一」。
- 运算符按字段类型给不同集合（`OPS` 矩阵）：文本（包含 / 不包含 / 等于 / 为空…）、数字（= / ≠ / > / ≥ / < / ≤ / 介于）、日期（= / 早于 / 晚于 / 介于 / 最近 N 天）、单选（是 / 不是，多值渲染为可删 Tag）、复选框（是 / 否）。
- 空值条件不生效（`isActiveFilter`），未选值不会把表筛空。
- **筛选视图**：可序列化为 JSON、命名并复用（现有 `SAVED_VIEWS` + `saveAsView` + localStorage）；可扩展重命名 / 覆盖 / 删除 / 设默认 / 排序与导入导出，见[落地计划](../plans/workbench-table-online.md)。
- 日期范围条 `renderScopeBar()`：起止日期 + 本月 / 上月 / 近 30 天 / 今年 / 全部，已铺到各报表、交易明细与明细账本。

## 6. 映射设计（核心、需自建）
没有现成开源组件直接提供，必须自建：
- **字段映射**：源列 → 目标字段。
- **值映射**：原始值 → 标准值（如商户名归一、分类打标）。
- 形态：规则表（字典 / 规则，可保存复用）+ 命中预览（dry-run）+ 批量应用（带一次性撤销）+ 未命中待复核清单。
- 归属：映射规则在**服务端 / ETL** 执行，表格只展示「映射前 / 后 / 命中规则 / 是否未命中」。
- 落地步骤见[表格在线处理落地计划](../plans/workbench-table-online.md)。

## 7. 许可与商业边界
- AG Grid：Community 为 MIT；Cell Range Selection、Fill Handle、Set Filter、Advanced Filter、Formula 等属 **Enterprise（付费）**。
- Handsontable：`HANDSONCODE` 专有商业许可，商用需授权（非商用免费）。
- OnlyOffice 社区版：AGPL-3.0，**有网络传染性**，商用嵌入需评估合规。
- Univer 核心 Apache-2.0（可商用），高级 / 协同能力在 Univer Pro。

## 8. 事实标注
- 已核实（2026-11-20）：Univer `LICENSE` = Apache-2.0；FortuneSheet = MIT；Handsontable = `HANDSONCODE` 商业许可；AG Grid Community = MIT，上述高级功能属 Enterprise。
- 需实测 / 待确认：各方案在本项目约 4000+ 行数据下的渲染性能与包体大小；复杂公式兼容性；Luckysheet 当前维护活跃度；OnlyOffice 具体版本许可条款——均以引入时仓库 / 官方声明为准。

## 相关
- 前后端结构：[前后端架构](../01-architecture/web-stack.md)
- 落地计划：[表格在线处理落地计划](../plans/workbench-table-online.md)
