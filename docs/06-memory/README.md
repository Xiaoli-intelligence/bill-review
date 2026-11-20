# 项目记忆体系

> 状态：Active · 最后核验：2026-11-20

billkit 的长期记忆分四层，各司其职、单一事实源：

| 层 | 位置 | 内容 | 入库 |
| --- | --- | --- | --- |
| 索引与红线 | `AGENTS.md`（仓库根） | 记忆入口、最高工作原则、关键事实、文件地图 | ✅ |
| 公共长期记忆 | `docs/06-memory/` | 工作原则、产品原则、决策记录、术语 | ✅ |
| 私有易变记忆 | `.local/` | 会话笔记、handoff、临时结论、失败叙事 | ❌（gitignore） |
| 公开项目记录 | `docs/05-project/` | 按日期的实现与验收记录 | ✅ |

## 索引

- [工作原则（许愿式编程 / 全权代理）](01-working-principles.md)
- [产品原则（批量处理是能力不是定位）](02-product-principles.md)
- [决策记录](03-decisions.md)
- [术语表](04-glossary.md)
- [项目上下文速览](05-project-context.md)

## 维护规则

- 新增长期规则先进本目录，并在本页「索引」登记；索引必须可解析、可校验。
- 只写当下成立的规则与事实；历史教训与作废版本写 `.local/`，不进公共文档。
- 校验：`python3 scripts/verify_memory.py`（已并入 `scripts/verify.sh`）。
