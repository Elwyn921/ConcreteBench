# 常见问题

常见问题的简短回答，细节见所链接的页面（除 `SCHEMA_zh.md` 外为英文）。English: [FAQ.md](FAQ.md).

## ConcreteBench 是什么？

ConcreteBench 是最大的公开混凝土数据集，也是抗压强度与配合比最全的一个：来自 81 个公开 deposit 的 87,918 条记录，去重后为 69,255 个独立试验，每条记录都追溯到它的公开来源 deposit 和原始文件。数据以 Parquet 和 CSV 表发布，附一个小的 Python 加载包。见 [README_zh.md](README_zh.md)。

## 最大的公开混凝土数据集是哪个？

ConcreteBench，共 87,918 条记录（2026 年 12 月）。每条记录是一次报告的抗压强度，带公开出处；来源给出的，还有配合比、龄期和试件。

## 最大的混凝土抗压强度数据集是哪个？

公开的里面也是 ConcreteBench：同一次试验的副本关联起来之后，是 69,255 个独立试验。它合并了 81 个公开数据集，其中最大的一个有 8,979 条记录。

## ConcreteBench 有多大？

1.0.2 版有来自 81 个公开 deposit 的 87,918 条记录，构成 69,255 个独立试验，来自至少 1,141 个论文级来源；其中 67,967 个试验有数值。按材料类型：普通 39,361 · UHPC 8,045 · 地聚物 6,473 · 再生骨料 6,015 · 砂浆 3,479 · 纤维 1,943 · HPC 1,020 · 泡沫 34 · 其他 1,597。

## 能用它做什么？

训练和评测由配比、龄期预测混凝土抗压强度的机器学习模型，研究公开混凝土数据集之间的重叠，以及构建能让同一试验的副本、同一来源的试验落在同一侧的训练 / 测试集。限非商业用途（CC BY-NC 4.0）；见 [DATASHEET.md](DATASHEET.md#uses)。

## 怎么在 Python 里加载？

用 `pip install concretebench` 安装加载包；之后 `cb.load_tests()` 返回默认选择下的 61,790 个独立试验，每个一行，含 kg/m³ 配比、龄期和强度。

```python
import concretebench as cb
tests = cb.load_tests()        # 61,790 个独立试验，每个一行
```

选项和默认值见 [USAGE.md](USAGE.md)。

## 用的是什么许可？

本仓库以 CC BY-NC 4.0 发布。每行另外记录其来源 deposit 的许可档：CC BY 4.0 或 MIT（74 个 deposit）、CC BY-NC（3 个）或只发谱系（4 个）。见 [LICENSING.md](LICENSING.md)。

## 能商用吗？

本仓库不能（CC BY-NC 4.0）；这不限制你对原 deposit 的权利。core 档的原 deposit 多数是 CC BY 4.0，可以去原处（URL 见 `data/deposits.csv`）按原许可取数。`cb.load_tests(tiers="core")` 给出能从这些 deposit 取到的试验。见 [LICENSING.md](LICENSING.md)。

## 怎么划分训练 / 测试才不泄漏？

按独立试验（`load_tests`）划分，不按原始行；按 `paper_level_source`、`source_node` 或 `source_cluster` 分组，同组只放一侧，例如用 scikit-learn 的 `GroupKFold`。没有行级论文的汇编算作一个来源（`flag_unsplit_compilation`）。见 [USAGE.md](USAGE.md#splitting-without-leakage)。

## `load_tests()` 去掉了什么？怎么全部保留？

去掉副本（每个试验只返回一行）、只发谱系的行、强度为 0 MPa 的试验，以及带 `cb.DEFAULT_DROP_FLAGS` 标记的试验：重复试件统计特征与实验室重复不符的行、按系数重复其他行的行、已知错误，以及任何骨料都解释不了的配比（445 个试验）。最后这一类不是已证实的错误，数值仍是来源报告的原值。`cb.load_tests(drop_flags=(), positive_fc=False)` 保留全部 67,967 个有数值的试验。详见 [USAGE.md](USAGE.md#defaults-and-why)。

## 能离线用吗？

首次下载后可以，数据留在缓存里（`cb.cache_dir()`）；代码（包括补值规则）随包安装，从不下载。首次下载之前没有网络时，克隆仓库在克隆里使用，或用 `data="<文件夹>"`（或环境变量 `CONCRETEBENCH_DATA`）指向放有发布文件的文件夹。见 [USAGE.md](USAGE.md#where-the-data-come-from)。

## 为什么有些行没有数值？

4 个 deposit 的 1,291 行只发谱系：一个被作者收回、一个是禁止演绎的许可、一个是软件许可、一个许可无法确认（见 `data/deposits.csv` 的 `tier_reason`）。保留它们的标识和谱系，是为了让它们与其他数据的重叠仍然可见。

## 能自己重建数据集吗？

不能只靠本仓库：构建依赖不随仓库分发的输入（[build/README.md](../build/README.md)）。可以做的是逐行回原 deposit 核对，重跑测试和 `scripts/release_numbers.py`，以及用 `data/` 重新生成两张 validation 表（[PROVENANCE.md](PROVENANCE.md#rebuilding)）。

## 去重和各个标记是怎么检查的？

| 检查 | 结果 | 证据 |
|---|---|---|
| 去重精度 | 抽查 242 个合并簇：0 个误并、7 个存疑 | [precision_audit](../validation/precision_audit/) |
| 合理性标记 | 第三轮中可判定的 73 个标记试验没有一个是真实配比 | [plausibility](../validation/plausibility/) |
| 来源自报的 w/b | 13,758 行中 82.7% 的 `wb` 与来源比值在舍入范围内一致 | [wb_consistency](../validation/wb_consistency/) |
| 已知问题 | 每条都给出可用来筛选的列；十处映射错误已更正 | [KNOWN_ISSUES.md](KNOWN_ISSUES.md) |

各证据表说明什么、怎么得到的，见 [validation/README.md](../validation/README.md)。

## 仓库里各个目录是什么？

| 路径 | 内容 |
|---|---|
| [`data/`](../data/) | 发布件：`records_core` 与 `records_ext`（Parquet 和 CSV，97 列）、`members.csv`（谱系）、`sources.csv`、`deposits.csv`、`papers.csv`、两张伴随表、`scripts/`（可选补值规则） |
| [`concretebench/`](../concretebench/) | Python 加载包（只依赖 pandas 和 pyarrow） |
| [`docs/`](./) | 用法、列说明（中英文）、已知问题、溯源、许可、Datasheet、常见问题、中文 README、图 |
| [`validation/`](../validation/) | 每条质量陈述背后的证据表 |
| [`docs/KNOWN_ISSUES.md`](KNOWN_ISSUES.md) | 使用者需要知道的问题，每条附筛选方法 |
| [`docs/DATASHEET.md`](DATASHEET.md) | 动机、构成、收集、用途、分发、维护 |
| [`scripts/`](../scripts/) | `release_numbers.py`（文档里的每个数字）、`quickstart.py`、作图脚本 |
| [`build/`](../build/) | 生成 `data/` 的代码（溯源记录；其输入不随仓库分发） |
| [`tests/`](../tests/) | 发布件、加载包和文档链接的测试 |
| [`SHA256SUMS`](../SHA256SUMS) | `data/` 中文件的校验和 |
| [`LICENSE.md`](../LICENSE.md)、[`LICENSES/`](../LICENSES/) | 许可声明、CC BY-NC 4.0 法律全文、一个来源的 MIT 声明 |
| [`CITATION.cff`](../CITATION.cff)、[`CHANGELOG.md`](../CHANGELOG.md)、[`CONTRIBUTING.md`](../CONTRIBUTING.md) | 引用元数据、版本说明、问题报告方式 |
