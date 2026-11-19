# 2026-11-20 产品化落地（包化 CLI + 适配器 + 批次 + 知识库 + 导出器）

> 状态：Active · 最后核验：2026-11-20

## 已实现

- **P0 可交付 CLI**：`src/billkit/` 包 + `pyproject.toml`；`pip install -e .` 后 `billkit` 命令可用；`--json` 机器可读输出；退出码 0（成功）/ 2（输入参数错误）/ 1（运行错误）。
- **P1 批处理一等公民 + 适配器插件**：`batch.json`（输入 sha256 / 参数 / 时间窗口 / 统计），幂等重跑，`--incremental` 增量，`billkit diff A B`；解析适配器 `wechat` / `alipay` / `generic`，按表头指纹自动识别，`sample/raw/` 提供合成样本与 golden 测试。
- **P2 知识库资产化**：`knowledge.py` 商户→分类可移植 JSON；`billkit learn` 把复核结果沉淀，分类叠加知识库使下一批自动率上升（单测覆盖）。
- **P3 导出器插件化 + 运行配置包**：`review` / `mumu` / `firefly` / `beancount` 各自独立，`--targets` 选择子集；`--profile` 固化 targets/knowledge。
- **去重与复核写回**：`--dedupe` 跨渠道去重；复核界面「导出知识库」直接产出 `knowledge.json`（与 `billkit learn` 等价）。

## 验收（可复跑）

- `bash scripts/verify.sh` 全绿：文档结构 + 记忆体系 + 9 项单测 + sample 全流程 + beancount 0 错误。
- `pip install -e . --no-deps`（系统 site-packages）后 `billkit --version` = `0.2.0`；`billkit all` 对 sample 输出 51 条、自动率 96.1%。

## 说明

- 招行 / 工行**原始导出**尚未内置解析器：先整理为规范化 CSV 走 `generic`，或按 `adapters` 契约贡献。
- 分类准确率对比见 [AI 后端对比](2026-11-20-provider-compare.md)。
