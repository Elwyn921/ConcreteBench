<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/banner_dark.svg">
  <img alt="ConcreteBench" src="docs/figures/banner_light.svg" width="600">
</picture>

**公开的混凝土抗压强度记录：跨数据集去重，逐行追溯到来源。**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24637120.svg)](https://doi.org/10.5281/zenodo.24637120)
[![Licence: CC BY-NC 4.0](https://img.shields.io/badge/licence-CC%20BY--NC%204.0-lightgrey)](LICENSE.md)
[![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-blue)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![Rows: 87,918](https://img.shields.io/badge/rows-87%2C918-informational)](#数据)
[![Independent tests: 69,255](https://img.shields.io/badge/independent%20tests-69%2C255-informational)](#数据)

[快速上手](#快速上手) · [数据](#数据) · [文档](#文档) · [引用](#引用) · [English](README.md)

</div>

ConcreteBench 把 81 个公开数据 deposit 中的 87,918 条抗压强度记录整理成一张表：配比列统一为 kg/m³，另有龄期和强度。
各汇编之间相互转抄，同一次试验常出现多次；这些副本被关联而不是删除，得到 69,255 个独立试验，每个只计一次，可以按来源划分。
每一行都指回它的 deposit、原始文件和行号，并记录来源 deposit 的许可。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/overview_dark.png">
  <img alt="ConcreteBench 1.0.0 总览：87,918 条记录、69,255 个独立试验、81 个公开 deposit、至少 1,141 个论文级来源。矩形树图把 81 个 deposit 画成方块，面积按行数，颜色按数据仓库：Mendeley Data（34 个 deposit）、Zenodo（22）、Figshare（6）、GitHub（2）、UCI（2）、Kassel DaKS（2）、期刊数据表（13）；最大的是 Zenodo 18080351，8,979 行。87,918 行构成 69,255 个独立试验，18,663 个副本被关联而不是删除；20,745 个试验（30.0%）能追到论文。横条为 67,967 个有数值的试验按材料的构成、按来源许可的行数（CC BY 或 MIT 74,092，CC BY-NC 12,535，只发谱系 1,291），以及各字段的填写比例：抗压强度 100%、龄期 81.1%、kg/m³ 配比 75.7%、试件形状 28.9%、国家 15.2%（61 个国家）、养护制度 13.7%。" src="docs/figures/overview_light.png">
</picture>

## 快速上手

```sh
pip install git+https://github.com/Elwyn921/ConcreteBench
```

```python
import concretebench as cb

tests = cb.load_tests()                            # 每个独立试验一行；已去掉可疑行
X, y = tests[cb.MIX + ["age_d"]], tests["fc_MPa"]  # 配比 kg/m³（NA = 未报告）、龄期（天）；强度 MPa
groups = tests["paper_level_source"]               # 划分训练 / 测试集时同一来源放同一侧
print(f"{len(tests):,} tests, {groups.nunique():,} source groups, {len(cb.cite(tests))} deposits to credit")
```

```
61,790 tests, 1,129 source groups, 73 deposits to credit
```

首次调用会从本仓库的 `v1.0.0` 标签下载两张记录表（约 3 MB），用包内附带的 SHA-256 校验后缓存（Linux：`~/.cache/concretebench`；macOS：`~/Library/Caches/concretebench`；Windows：`%LOCALAPPDATA%\concretebench\Cache`）。在克隆的仓库里则直接读 `data/`。加载选项、默认值和数据划分见 [docs/USAGE.md](docs/USAGE.md)（英文）。

## 为什么用 ConcreteBench

- **每行可溯源**：deposit、原始文件、工作表和行号，以及取得时每个原始文件的 MD5。→ [溯源](docs/PROVENANCE.md)
- **副本关联而不删除**：18,663 行（21.2%）重复了别处报告的试验；分组键可以让同一试验、论文或数据集只落在划分的一侧。→ [划分](docs/USAGE.md#splitting-without-leakage)
- **每行带来源许可档**：记录来源 deposit 是 CC BY / MIT、CC BY-NC 还是只发谱系，每个 deposit 都有署名文本。→ [许可](docs/LICENSING.md)
- **合理性对照原件核查过**：绝对体积检查标出任何骨料都解释不了的配比，三轮对照原始文件验证。→ [验证](validation/plausibility/)
- **疑似生成数据有标记**：5,350 行重复统计不像实验室重复，300 行是扩增行，都有标记并默认去掉。→ [已知问题](KNOWN_ISSUES.md#1-rows-that-are-probably-not-independent-physical-tests)
- **覆盖面广**：普通、UHPC、地聚物、再生骨料、砂浆、纤维、HPC 和泡沫混凝土，至少 1,141 个论文级来源。→ [Datasheet](DATASHEET.md)

## 数据

| | UCI Concrete Compressive Strength（Yeh 1998） | Blended Cement Concrete 数据库（Zenodo 18080351） | ConcreteBench 1.0.0 |
|---|---|---|---|
| 行数 | 1,030 | 8,979，来自 260 篇论文 | 87,918，来自 81 个 deposit（含左边两者） |
| 许可 | CC BY 4.0 | CC BY-NC 4.0 | CC BY-NC 4.0；每行保留来源许可档 |
| 每行给出的来源 | 无 | 文章 DOI | deposit、原始文件与行号；能解析时给出论文 |
| 在本库中的独立试验 | 938 个；全部也出现在另外 7 个 deposit 中 | 8,576 个；其中 3,210 个也出现在另外 22 个 deposit 中 | 69,255 个；每个副本都关联到所属试验 |

按材料类型的独立试验数：普通 39,361 · UHPC 8,045 · 地聚物 6,473 · 再生骨料 6,015 · 砂浆 3,479 · 纤维 1,943 ·
HPC 1,020 · 泡沫 34 · 其他 1,597。30.0% 的独立试验能追到论文。各列说明：[docs/SCHEMA_zh.md](docs/SCHEMA_zh.md)。

### 数据质量一览

| 检查 | 结果 | 证据 |
|---|---|---|
| 去重精度 | 抽查 242 个合并簇：0 个误并、7 个存疑 | [precision_audit](validation/precision_audit/) |
| 合理性标记 | 第三轮中可判定的 73 个标记试验没有一个是真实配比 | [plausibility](validation/plausibility/) |
| 来源自报的 w/b | 13,758 行中 82.7% 的 `wb` 与来源比值在舍入范围内一致 | [wb_consistency](validation/wb_consistency/) |
| 已知问题 | 每条都给出可用来筛选的列；十处映射错误已更正 | [KNOWN_ISSUES.md](KNOWN_ISSUES.md) |

## 仓库里有什么

| 路径 | 内容 |
|---|---|
| [`data/`](data/) | 发布件：`records_core` 与 `records_ext`（Parquet 和 CSV，101 列）、`members.csv`（谱系）、`sources.csv`、`deposits.csv`、`papers.csv`、三张伴随表、`scripts/`（可选补值规则） |
| [`concretebench/`](concretebench/) | Python 加载包（只依赖 pandas 和 pyarrow） |
| [`docs/`](docs/) | 列说明（中英文）、用法、溯源、许可、图 |
| [`validation/`](validation/) | 每条质量陈述背后的证据表 |
| [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) | 使用者需要知道的问题，每条附筛选方法 |
| [`DATASHEET.md`](DATASHEET.md) | 动机、构成、收集、用途、分发、维护 |
| [`scripts/`](scripts/) | `release_numbers.py`（文档里的每个数字）、`quickstart.py`、作图脚本 |
| [`build/`](build/) | 生成 `data/` 的代码（溯源记录；其输入不随仓库分发） |
| [`tests/`](tests/) | 发布件、加载包和文档链接的测试 |
| [`SHA256SUMS`](SHA256SUMS) | `data/` 中文件的校验和 |
| [`LICENSE.md`](LICENSE.md)、[`LICENSES/`](LICENSES/) | 许可声明、CC BY-NC 4.0 法律全文、一个来源的 MIT 声明 |
| [`CITATION.cff`](CITATION.cff)、[`CHANGELOG.md`](CHANGELOG.md)、[`CONTRIBUTING.md`](CONTRIBUTING.md) | 引用元数据、版本说明、问题报告方式 |

## 文档

| 页面 | 内容 |
|---|---|
| [docs/USAGE.md](docs/USAGE.md) | 安装、数据从哪里来、加载函数与默认值、不泄漏的划分、可运行的检查 |
| [docs/SCHEMA_zh.md](docs/SCHEMA_zh.md) · [English](docs/SCHEMA.md) | 每一列和每个 flag、合理性标记 |
| [docs/PROVENANCE.md](docs/PROVENANCE.md) | 从一行追到原件、观测簇与并入类型、匹配质量、重建 |
| [docs/LICENSING.md](docs/LICENSING.md) | 许可档、商用、随数据保留的声明、来源文章 |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | 疑似生成数据、未拆开的汇编、缺失字段、合理性、更正 |
| [validation/README.md](validation/README.md) | 每张证据表说明什么、怎么得到的 |

除 `docs/SCHEMA_zh.md` 外，各页为英文。

## 路线图

1.0.0 是数据库本身：记录、溯源、谱系、flag，以及按来源划分所需的分组键（`cb.GROUP_KEYS`），可以让同一试验、论文或数据集只落在一侧。官方的训练 / 测试划分和基线模型会随论文在后续版本加入。各版本见 [CHANGELOG.md](CHANGELOG.md)。

## 引用

```bibtex
@misc{zhang2026concretebench,
  author       = {Zhang, Yuyue},
  title        = {{ConcreteBench}: Public Concrete Compressive-Strength Records, De-duplicated and Traced to Their Sources},
  year         = {2026},
  version      = {1.0.0},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24637121},
  howpublished = {\url{https://github.com/Elwyn921/ConcreteBench}},
  note         = {Dataset, CC BY-NC 4.0}
}
```

同时请署名所用行背后的原 deposit：`cb.cite(tests)` 返回每个 deposit 的署名文本和许可（即 `data/deposits.csv` 的 `attribution_text` 列）。[CITATION.cff](CITATION.cff) 是同一份元数据（GitHub 上的 "Cite this repository"）。1.0.0 版的 DOI 是 [10.5281/zenodo.24637121](https://doi.org/10.5281/zenodo.24637121)；顶部徽章里的 DOI 始终指向最新版本。

## 许可

| 部分 | 许可 |
|---|---|
| 本仓库：汇编、标注、代码、文档 | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) |
| 74 个 core 档 deposit 的数值 | 来源为 CC BY 4.0 或 MIT |
| 3 个扩展档 deposit 的数值 | 来源为 CC BY-NC 4.0 或 3.0 |
| 4 个只发谱系的 deposit | 不分发数值 |

本仓库不可商用；CC BY 和 MIT 来源的数值可以去原 deposit 按原许可取用。详见 [docs/LICENSING.md](docs/LICENSING.md) 和 [LICENSE.md](LICENSE.md)。

## 报告数据错误与参与

发现数值有误：开一个 [Data error issue](https://github.com/Elwyn921/ConcreteBench/issues/new/choose)，写明 `record_id`、列、这里的值、应为的值和证据链接。新来源、许可问题和撤除请求各有表单。见 [CONTRIBUTING.md](CONTRIBUTING.md)。

联系作者：Yuyue Zhang，普渡大学统计系（Department of Statistics, Purdue University）· [zhan6013@purdue.edu](mailto:zhan6013@purdue.edu)

## 常见问题

<details>
<summary><b>能商用吗？</b></summary>

本仓库不能（CC BY-NC 4.0）；这不限制你对原 deposit 的权利。core 档的原 deposit 多数是 CC BY 4.0，可以去原处（URL 见 `data/deposits.csv`）按原许可取数。`cb.load_tests(tiers="core")` 给出能从这些 deposit 取到的试验。
</details>

<details>
<summary><b>怎么划分训练 / 测试才不泄漏？</b></summary>

按独立试验（`load_tests`）划分，不按原始行；按 `paper_level_source`、`source_node` 或 `source_cluster` 分组，同组只放一侧，例如用 scikit-learn 的 `GroupKFold`。没有行级论文的汇编算作一个来源（`flag_unsplit_compilation`）。见 [docs/USAGE.md](docs/USAGE.md#splitting-without-leakage)。
</details>

<details>
<summary><b><code>load_tests()</code> 去掉了什么？怎么全部保留？</b></summary>

去掉副本（每个试验只返回一行）、只发谱系的行、强度为 0 MPa 的试验，以及带 `cb.DEFAULT_DROP_FLAGS` 标记的试验：疑似生成数据、扩增行、已知错误，以及任何骨料都解释不了的配比（445 个试验）。最后这一类不是已证实的错误，数值仍是来源报告的原值。`cb.load_tests(drop_flags=(), positive_fc=False)` 保留全部 67,967 个有数值的试验。详见 [docs/USAGE.md](docs/USAGE.md#defaults-and-why)。
</details>

<details>
<summary><b>能离线用吗？</b></summary>

首次下载后可以，数据留在缓存里（`cb.cache_dir()`）；代码（包括补值规则）随包安装，从不下载。首次下载之前没有网络时，克隆仓库在克隆里使用，或用 `data="<文件夹>"`（或环境变量 `CONCRETEBENCH_DATA`）指向放有发布文件的文件夹。
</details>

<details>
<summary><b>为什么有些行没有数值？</b></summary>

4 个 deposit 的 1,291 行只发谱系：一个被作者收回、一个是禁止演绎的许可、一个是软件许可、一个许可无法确认（见 `data/deposits.csv` 的 `tier_reason`）。保留它们的标识和谱系，是为了让它们与其他数据的重叠仍然可见。
</details>

<details>
<summary><b>能自己重建数据集吗？</b></summary>

不能只靠本仓库：构建依赖不随仓库分发的输入（[build/README.md](build/README.md)）。可以做的是逐行回原 deposit 核对，重跑测试和 `scripts/release_numbers.py`，以及用 `data/` 重新生成两张 validation 表（[docs/PROVENANCE.md](docs/PROVENANCE.md#rebuilding)）。
</details>
