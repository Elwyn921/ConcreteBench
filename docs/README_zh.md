<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/banner_dark.svg">
  <img alt="ConcreteBench：最大的公开混凝土数据集，抗压强度与配合比" src="figures/banner_light.svg" width="600">
</picture>

**最大的公开混凝土数据集：抗压强度与配合比，跨数据集去重，每条记录都追溯到公开来源。**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24637120.svg)](https://doi.org/10.5281/zenodo.24637120)
[![Licence: CC BY-NC 4.0](https://img.shields.io/badge/licence-CC%20BY--NC%204.0-lightgrey)](../LICENSE.md)
[![PyPI](https://img.shields.io/pypi/v/concretebench)](https://pypi.org/project/concretebench/)
[![Hugging Face dataset](https://img.shields.io/badge/Hugging%20Face-dataset-ffcc4d)](https://huggingface.co/datasets/EWAN921/ConcreteBench)
[![Kaggle dataset](https://img.shields.io/badge/Kaggle-dataset-20beff)](https://www.kaggle.com/datasets/yuyuezhang1/concretebench)
[![ModelScope dataset](https://img.shields.io/badge/ModelScope-dataset-624aff)](https://modelscope.cn/datasets/Ewan921/ConcreteBench)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](../pyproject.toml)
[![Independent tests: 69,255](https://img.shields.io/badge/independent%20tests-69%2C255-informational)](#数据集一览)

[网站](https://concretedataset.org/zh/) · [在线查询](https://concretedataset.org/zh/search/) · [论文（PDF）](https://github.com/Elwyn921/ConcreteBench/blob/main/docs/ConcreteBench.pdf) · [快速上手](#快速上手用-python-加载数据) · [一览](#数据集一览) · [文档](#文档) · [常见问题](FAQ_zh.md) · [引用](#如何引用) · [English](../README.md)

</div>

ConcreteBench 是最大、最全的公开混凝土抗压强度与配合比数据集，面向机器学习和基准评测：来自 81 个公开 deposit 的 87,918 条记录，去重后为 69,255 个独立试验。覆盖普通混凝土、高性能和超高性能混凝土（UHPC）、自密实混凝土、再生骨料混凝土、纤维混凝土、地聚物与碱激发混凝土，以及砂浆。每条记录都追溯到它的公开来源 deposit 和原始文件（有记录的还给出工作表和行号）；同一次试验在不同 deposit 里的副本被关联起来，每个试验只算一次。

**直接用数据。** 一张单位统一的表（配比 kg/m³、龄期天、强度 MPa），可以按材料类型取用。→ [列说明](SCHEMA_zh.md)

**评测模型。** `load_tests()` 直接给出独立试验，每个一行，已去掉带标记的行；另附分组键（`cb.GROUP_KEYS`），划分训练 / 测试集时可以让同一来源的试验落在同一侧。1.0.2 版提供的是这些分组键；官方划分和基线模型计划在后续版本加入。→ [不泄漏的划分](USAGE.md#splitting-without-leakage)

## 快速上手：用 Python 加载数据

```sh
pip install concretebench
```

```python
import concretebench as cb

tests = cb.load_tests()                            # 每个独立试验一行；已去掉带标记的行
X, y = tests[cb.MIX + ["age_d"]], tests["fc_MPa"]  # 配比 kg/m³（NA = 未报告）、龄期（天）；强度 MPa
groups = tests["paper_level_source"]               # 划分训练 / 测试集时同一来源放同一侧
print(f"{len(tests):,} tests, {groups.nunique():,} source groups, {len(cb.cite(tests))} deposits to credit")
```

```
61,790 tests, 1,129 source groups, 73 deposits to credit
```

首次调用会从 `v1.0.2` 标签下载两张记录表（约 3 MB），校验 SHA-256 后缓存；在克隆的仓库里则直接读 `data/`。加载选项、默认值和缓存位置见 [USAGE.md](USAGE.md)（英文）。

连 GitHub 不方便时，可以让加载包改从[魔搭 ModelScope](https://modelscope.cn/datasets/Ewan921/ConcreteBench) 下载同样的文件（`members` 表除外，它在魔搭上是 Parquet 版），在第一次加载之前设一个环境变量：

```python
import os

os.environ["CONCRETEBENCH_BASE_URL"] = "https://modelscope.cn/datasets/Ewan921/ConcreteBench/resolve/master/data"
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/overview_dark.png">
  <img alt="ConcreteBench 混凝土抗压强度数据集总览：87,918 条记录、69,255 个独立试验、81 个公开 deposit、至少 1,141 个论文级来源。矩形树图把 81 个 deposit 画成方块，面积按行数，颜色按数据仓库：Mendeley Data（34 个 deposit）、Zenodo（22）、Figshare（6）、GitHub（2）、UCI（2）、Kassel DaKS（2）、期刊数据表（13）；最大的是 Zenodo 18080351，8,979 行。87,918 行构成 69,255 个独立试验，18,663 个副本被关联而不是删除；20,745 个试验（30.0%）能追到论文。横条为 67,967 个有数值的试验按材料的构成、按来源许可的行数（CC BY 或 MIT 74,092，CC BY-NC 12,535，只发谱系 1,291），以及各字段的填写比例：抗压强度 100%、龄期 81.1%、kg/m³ 配比 75.7%、试件形状 28.9%、国家 15.2%（44 个国家和地区）、养护制度 13.7%。" src="figures/overview_light.png">
</picture>

## 数据集提供什么

- **每行带出处**：给出 deposit 和原始文件，有记录的还给出工作表和行号，以及取得时每个原始文件的 MD5。→ [溯源](PROVENANCE.md)
- **每个试验只算一次**：18,663 个副本关联到所属试验，而不是删掉。→ [用法](USAGE.md#splitting-without-leakage)
- **每行带来源许可档**：CC BY / MIT、CC BY-NC 或只发谱系，每个 deposit 都有署名文本。→ [许可](LICENSING.md)
- **每行带质量标记**：每个标记都是一列，可直接用来筛选，并说明它标记的是什么。→ [已知问题](KNOWN_ISSUES.md)
- **检查有证据**：去重抽查，以及对照原始文件验证过的合理性标记。→ [验证](../validation/README.md)

## 数据集一览

| | 1.0.2 版 |
|---|---|
| 记录 | 87,918 行，每行是一次报告的抗压强度 |
| 独立试验 | 69,255 个；其余 18,663 行是关联到所属试验的副本 |
| 公开 deposit | 81 个：Mendeley Data 34、Zenodo 22、期刊数据表 13、Figshare 6、GitHub 2、UCI 2、Kassel DaKS 2 |
| 论文级来源 | 至少 1,141 个；30.0% 的独立试验能追到论文 |
| 材料类型 | 普通、UHPC、地聚物、再生骨料、砂浆、纤维、HPC、泡沫、其他 |
| 许可分档 | CC BY 4.0 或 MIT：74 个 deposit、74,092 行 · CC BY-NC：3 个、12,535 行 · 只发谱系（不发数值）：4 个、1,291 行 |

有数值的独立试验按材料类型（共 67,967 个）：普通 39,361 · UHPC 8,045 · 地聚物 6,473 · 再生骨料 6,015 · 砂浆 3,479 · 纤维 1,943 · HPC 1,020 · 泡沫 34 · 其他 1,597。

## 文档

| 页面 | 内容 |
|---|---|
| [用法](USAGE.md) | 安装、数据从哪里来、加载函数与默认值、不泄漏的划分、可运行的检查 |
| [列说明](SCHEMA_zh.md) · [English](SCHEMA.md) | 每一列和每个 flag、合理性标记 |
| [已知问题](KNOWN_ISSUES.md) | 使用者需要知道的问题，每条都给出用来筛选的列 |
| [溯源](PROVENANCE.md) | 从一行追到原件、副本怎样关联、重建 |
| [许可](LICENSING.md) | 许可档、商用、随数据保留的声明、来源文章 |
| [Datasheet](DATASHEET.md) | 动机、构成、收集、用途、分发、维护 |
| [验证](../validation/README.md) | 每条质量陈述背后的证据表 |
| [常见问题](FAQ_zh.md) | 商用、划分、加载默认值、离线使用、没有数值的行、重建 |

除 `SCHEMA_zh.md` 和 `FAQ_zh.md` 外，各页为英文。

## 如何引用

```bibtex
@misc{zhang2026concretebench,
  author       = {Zhang, Yuyue},
  title        = {{ConcreteBench}: Public Concrete Compressive-Strength Records, De-duplicated and Traced to Their Sources},
  year         = {2026},
  version      = {1.0.2},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24637120},
  howpublished = {\url{https://github.com/Elwyn921/ConcreteBench}},
  note         = {Dataset, CC BY-NC 4.0}
}
```

同时请署名所用行背后的原 deposit：`cb.cite(tests)` 返回它们的署名文本和许可。元数据见 [CITATION.cff](../CITATION.cff)。
上面的 DOI 和顶部徽章始终指向最新版本；1.0.2 版的 DOI 是 [10.5281/zenodo.25506449](https://doi.org/10.5281/zenodo.25506449)，1.0.1 版的是 [10.5281/zenodo.25025613](https://doi.org/10.5281/zenodo.25025613)，1.0.0 版的是 [10.5281/zenodo.24637121](https://doi.org/10.5281/zenodo.24637121)。

## 许可

本仓库以 [CC BY-NC 4.0](../LICENSE.md) 发布，不可商用。每行记录其来源 deposit 的许可档；CC BY 和 MIT 来源的数值可以去原 deposit 按原许可取用。详见 [LICENSING.md](LICENSING.md)。

## 参与与联系

发现数值有误、想推荐新来源或有许可问题，请用 [issue 表单](https://github.com/Elwyn921/ConcreteBench/issues/new/choose)；见 [CONTRIBUTING.md](../CONTRIBUTING.md)。<br>
联系作者：Yuyue Zhang，普渡大学统计系（Department of Statistics, Purdue University）· [zhan6013@purdue.edu](mailto:zhan6013@purdue.edu)
