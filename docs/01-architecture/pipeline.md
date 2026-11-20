# 批处理流水线架构

> 状态：Active · 最后核验：2026-11-20

billkit 把"一次导入"当成**一等公民（batch）**，整条流水线围绕批次的生命周期：

```
接入(adapters) → 规范化 → 分类(core + knowledge) → 复核(web/review + learn) → 导出(exporters) → 归档(batch.json) → 增量(下一批)
```

## 组件与插件点

| 阶段 | 模块 | 插件方式 |
| --- | --- | --- |
| 接入 / 解析 | `src/billkit/adapters/` | 每个来源一个模块，暴露 `SOURCE / detect(headers) / parse(rows)`，登记到 `ADAPTERS` |
| 分类 | `src/billkit/core.py` | 四级规则 + 知识库叠加；分类后端可替换（规则 / Ollama / PP 网关） |
| 知识库 | `src/billkit/knowledge.py` | 商户→分类的可移植 JSON，复核后用 `billkit learn` 沉淀 |
| 批次 | `src/billkit/batch.py` | `batch.json`：输入 sha256 / 参数 / 窗口 / 统计；幂等、增量、diff |
| 导出 | `src/billkit/exporters/` | 每个出口一个模块，`run(rows, outdir)`，登记到 `EXPORTERS`，`--targets` 选择 |

## 可插拔契约

- **新增来源**：在 `adapters/<src>.py` 暴露 `SOURCE / detect / parse`，补一组合成样本与 golden 测试。
- **新增出口**：在 `exporters/<name>.py` 暴露 `NAME / OUTPUT / run`，补映射测试。
- 核心零第三方依赖；xlsx 等靠 extras（`pip install billkit[xlsx]`）。
- **运行配置包（profile）**：`--profile profiles/bill.json` 固化管理 `targets` / `knowledge`，便于重复运行；非账单场景可另建 profile 并配套适配器与导出器（同一引擎复用）。

## 批次不变量

- 同输入 + 同参数 → 同样 `stats`（幂等）。
- 增量：只处理 `datetime` 严格晚于上一批 `window.max` 的行。
- 每次运行生成 `batch.json`，可用 `billkit diff A.json B.json` 对比。

## 上游入口现状

- 已内置解析器（表头指纹自动识别，支持 xlsx / CSV，CSV 自动 UTF-8/GBK）：`icbc`（工行）、`cmb`（招行）、`wechat`（微信 xlsx）、`alipay`（支付宝 GBK CSV）、`generic`（已规范化 CSV）。
- 直接用各家**原始导出**即可：`billkit all --input 工商银行历史明细.xlsx --out build/`。
- 非账单/任意表头：用 `--mapping profiles/statement.mapping.json` 走列映射适配器（见 `profiles/statement.example.json`）。
- 银行原始 PDF 不在解析范围：请用官方导出的 xlsx / CSV。
