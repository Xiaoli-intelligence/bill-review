# 前端工程化与体验重构 · 阶段计划

> 状态：Active · 分支：`feat/web-engineering` · 更新：2026-11-21

## 已完成
- **E0 工程化基座**：Vite + TypeScript + React；`web/src` 模块化（`lib/core` 引擎、`ui` 基元、`layout`、`views`、`styles` token 层）；构建产出 IIFE + 单 CSS（`web/dist`），`webuild.py` 内联为离线单文件；`verify.sh` 全绿。
- **P0 规范层**：token 化（对比度达 AA、圆角/字号锁）、金额统一 2 位小数、日期本地化、交易页单 Primary、导航收敛 6 空间、线性 SVG 图标、移动端侧栏抽屉 + 100dvh、设置显示名/清空确认。
- **P1（部分）**：交易表列分层——默认 7 数据列、从属字段走列显隐/角标。

## 进行中 · P1 剩余
1. 分类体系改**两栏主从**（左列表 + 右编辑 L2），替换全宽单列 textarea。
2. 数据导入页**诚实化**：明确「本地引擎 CLI 执行」，不留会误导的假交互；给可复制的命令与步骤说明。
3. 商户规则页：每行「→ 转为映射规则」，把聚合判断一键沉为可编辑规则（复用映射引擎）。
4. 筛选面板空态三分落实（无条件 / 有结果为空 / 无数据）。

## 待办 · P2
1. 报表 9 页 → 6 组（收支总览 / 结构占比 / 趋势现金流 / 账户 / 数据质量 / 预算）。
2. 键盘操作：J/K 上下行、X 勾选、Esc 关面板。
3. 组件抽取收尾（Button/Card/Badge 已抽；补 Select、Tooltip）。
4. 生产构建压产物体积（开启 esbuild minify）。

## 待办 · P3
1. 动效 4 处（筛选展开、批量条滑入、行 hover、保存 toast），并尊重 `prefers-reduced-motion`。
2. 加载/错误态：表格骨架、内联错误，去掉 `alert`。
3. 可访问性：焦点管理、aria、对比度复核。
4. 导出历史 / 批量操作一次性撤销。

## 合回主检出
- 分支完成并在 worktree 内 `verify.sh` 全绿后，merge 回 `main`；处理 `verify.sh`/`tests` 的并发冲突（断言标记 `__WB_BUILD__`）。
- 主产品在 merge 前仍保持原 vanilla 可用；merge 后 `webuild.py` 使用 React 产物。

## 验收（全程）
- `bash scripts/verify.sh` 全绿；`web/workbench.html` 为工程化产物（含 `id="root"` 与 `__WB_BUILD__`）。
- 离线双击可开；无框架 CDN；`web/dist` 入库、`web/node_modules` 忽略。
