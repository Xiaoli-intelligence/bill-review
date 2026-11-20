# billkit 目录规范

> 状态：Active
> 最后核验：2026-11-20

单一事实源：git 历史即归档，工作树不保留重复目录。

```text
bill-review/
├── src/billkit/      核心包（core/adapters/exporters/batch/knowledge/workbench + CLI；pip 可安装）
├── web/              本地前端（workbench.html 主入口 / review.html / dashboard.html，纯前端、零依赖）
├── sample/           合成示例（ledger.sample.csv + raw/ 原始导出样本，仅此入库）
├── tests/            测试
├── scripts/          校验与编排脚本（含 make_workbench.py 工作台生成器）
├── pyproject.toml    打包与入口（console: billkit）
├── docs/             文档（编号分区，见 docs/README.md；06-memory 为项目记忆）
├── data/             真实账单（.gitignore，绝不入库）
├── build/            生成产物（.gitignore）
├── .local/           私有易变记忆（.gitignore，不入库）
├── AGENTS.md         项目记忆总入口（索引 + 工作原则）
├── requirements.txt
├── LICENSE
└── README.md
```

## 所有权
| Concern | 维护源 | 消费方 |
| --- | --- | --- |
| 分类/导出逻辑 | `src/billkit/`（core / exporters） | CLI、web 复核 |
| 来源适配 / 批次 / 知识库 | `src/billkit/adapters` · `batch.py` · `knowledge.py` | CLI |
| 复核/看板界面 | `web/` | 本地浏览器打开 |
| 后端服务（API+SQLite） | `src/billkit/server/`（app/store/migrate） | `billkit serve --input ... --port 8787` |
| 前端源码（工作台） | `web/workbench.template.html` + `web/src/`（css/js）+ `src/billkit/webuild.py` | 构建到 `build/workbench.html` 或在线服务 |
| 数据库迁移 | `migrations/` + `flyway.conf` | `billkit migrate --db build/billkit.db` |
| 字段与导出契约 | `docs/03-reference/`（亦含表格组件选型参考 `ui-table-component.md`） | 开发与贡献者 |
| 项目记忆 | `AGENTS.md` + `docs/06-memory/` | 所有 AI 会话与维护者 |
| 真实账单 | `data/`（本地） | 不上传、不入库 |

禁止把真实账单、生成产物提交进仓库；禁止在 `sample/` 放真实数据。
