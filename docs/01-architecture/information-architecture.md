# 信息架构规范（billkit）

> 状态：Active · 最后核验：2026-11-20
> 借鉴：创业OS `docs/01-core/information-architecture.md` + `DOCUMENTATION_STANDARD.md`

## 一、三层分离（代码 / 数据 / 产物）
- **代码与文档**：进仓库、可公开（`src/ web/ docs/ sample/ tests/ scripts/`）。
- **真实数据**：只在本地 `data/`，`.gitignore` 排除，绝不入库、不上传。
- **生成产物**：只在本地 `build/`，可随时重跑再生，不入库。
单一事实源：同一内容只存在一处，需要复用用生成或链接，不手工同步副本。

## 二、目录按功能分区、编号排序
`docs/01-architecture` `02-workflow` `03-reference` `04-guides` `05-project` `plans`。
新增一类文档先归入既有分区；确需新分区用两位数编号，README 表格同步更新。

## 三、索引优先、可校验
`docs/README.md` 是唯一入口；每个分区一个活动入口；文档带「状态 / 最后核验 / 权威实现」。删除或移动文档必须同步修索引与相对链接。

## 四、界面 IA（个人版创业OS 工作台为主入口）
- **主入口 `web/workbench.html`**：单文件、原生 JS、离线双击即开的个人版创业OS 工作台，承载六个空间（工作台 / 导入 / 交易 / 分类库 / 报表 / 导出）+ 系统。交易空间是多维表：字段类型化，视图保存筛选组、排序、分组与列显隐。
- **兼容轻量视图**：`web/review.html`（按对手方批量确认分类）与 `web/dashboard.html`（收支结构与趋势）保留为轻量兼容视图，不再是主入口。
- 一页一主任务；次级动作（筛选、排序、导出）不抢主区。

## 五、历史只留 Git
被取代的文档/版本从工作树删除，由 Git 历史保存；不建 `archive/ backup/ old/` 副本目录。
