# 列说明（中文）

`data/` 中各文件每一列的说明（版本 1.0.0）。以英文版 [SCHEMA.md](SCHEMA.md) 为准，本文与之对应。`records_*` 的每一列都在这里列出（有测试检查）。

**一行 = 一个报告的强度值**：一个配比 × 一个龄期 × 一次报告的抗压强度。对试件级或批次级的来源，一行是一个试件或一个批次。

**值是原值。** 只做过列映射和单位换算（psi → MPa、每 15 L 批次的 kg → kg/m³ 等，每次换算都写在 `notes` 里），以及十处已确认的解析映射错误的更正（依据列在 `build/corrections.csv` 和 `build/corrections_rules.csv`：276 行的值有改动，删去 4 行汇总统计行；每个被更正的行都在 `notes` 里写明）。不清洗、不插补。可选的补值规则在 `data/scripts/`，`flag_rule_*` 列逐行标出每条规则会改动哪些行。

**缺失值。** NA = 来源没有报告（或 `map_only` 行不发值）。0 = 来源写的就是 0。NA 不等于 0；`flag_rule_*` 列标出可选补值规则会把哪些 NA 当作 0。

**收录范围。** 收录的是公开 deposit 的原样数据，另加 12 个没有数据 deposit、数值从文章表格转录的论文级来源（`dataset_origin = paper`）。本库早期内部版本自己生成的两类行不收：对公开 deposit 的转录和 28 d 中位数表（它们不是公开记录，被转录的原件已收录），以及解析重复（组均值抄到每个试件行、同一文件被解析两次）。因此 `flag_derived_aggregate`、`flag_age_label_unverified`、`flag_parse_dup` 在所有行上都是 False，保留这几列只为兼容。

**标识符。** `record_id`、`dataset_origin` 的取值以及由它们拼出的 id（`source_node`、形如 `node:…` 的 `paper_level_source`、`dataset_copy_lookup.csv` 里的数据集 id）都是不透明的标识符。其中一些含有早期内部构建层的名字（如 `V4-V3-017126`、`V3::UCI_165`），为保持 id 稳定原样保留，除下文定义外不带其他含义。

## 文件

| 文件 | 内容 |
|---|---|
| `records_core.parquet` / `.csv` | core 档：底层来源 deposit 为 CC BY 4.0 或 MIT 的行。`license_class` ∈ {`core_ccby`, `map_only`}。`map_only` 行保留身份和谱系列，所有值列为空（`values_withheld = True`）。 |
| `records_ext.parquet` / `.csv` | 扩展档：底层来源 deposit 为 CC BY-NC（`license_class = ext_ccbync`）：BCC 数据库（Zenodo 18080351）、其 benchmark（Zenodo 22132837）和 Mendeley Data 3p2w6ggbd3。 |
| `members.csv` | 只有谱系，两档合在一张表：每行 → 观测簇 → 代表行 → 链接类型 → 源级簇 → 论文级来源。 |
| `sources.csv` | 每个来源节点一行：deposit、许可、行数、源级簇、等级、已知上游、署名。 |
| `deposits.csv` | 每个 deposit 一行（81 个有行，8 个筛查后未入库，1 个移除）：URL、声明的许可与分档、取得日期、原始文件 MD5、许可快照出处、署名。 |
| `papers.csv` | 每个行级论文 id 一行：行数与簇数、所在来源节点、解析到论文的依据。 |
| `bcc_paper_licenses.csv` | BCC 各行所出自的 260 篇文章在 Crossref 登记的许可（扩展档）。 |
| `dataset_copy_lookup.csv` | 每个数据集一行：行数、代表行数、抄自其他数据集的行数、被其他数据集抄走的行数、主要上游数据集、链接类型、flag 计数、副本家族 id。不含行级数值。 |
| `legacy_columns.parquet` | 本库早期内部版本的工作列（分档、谱系角色、完整度、旧 flag；字符串 `'0.0'` / `'1.0'` 原样保留），按 `record_id` 连接。后来加入的行和 `map_only` 行为 NA。只为可追溯而保留：其中内容都已被 `records_*` 的谱系列和 flag 取代，不再维护。 |
| `scripts/` | `apply_clean_rules.py`（及 `clean_rules.py`、`water_from_wb.py`）：把可选补值规则用到发布的值上（命令行，或其 `apply()` 函数；`concretebench` 的 `fill_unreported=True` 用的就是它）。 |

## records：溯源列

| 列 | 含义 |
|---|---|
| `record_id` | 行 id（不透明）。`V4-*` 随早期库进入，`V42-*` 随 2026-10-27 的补充进入，`V43-*` 随 2026-10-29 的 deposit 进入。 |
| `deposit_id` | 该行取自的 deposit（仓库记录）；连接 `deposits.csv`。 |
| `dataset_origin` | 该行经过的构建层（不透明代码）：`BCC`、`BCC_benchmark`、`paper`（12 个没有数据 deposit 的文章表格）、`V3` / `V3_unparsed`（早期库：当时解析的表 / 后来解析的表）、`DL1027`、`DL1029`（2026-10-27 / 2026-10-29 取得的 deposit）。 |
| `source_id` | 层内来源 id：BCC 为 DOI；`dataset_origin = paper` 为文章 DOI；其余为 deposit 名。 |
| `legacy_source_id` | 只用于 12 个 `paper` 来源：它们在本库早期内部版本中的名字（不透明；同一名字也是其 `record_id` 的一部分）。 |
| `sub_source` | 汇编内的子来源，按来源给出（参考文献标签、论文、配比编号等）。12 个 `paper` 来源为文章表格中的配比编号。 |
| `raw_file`、`raw_sheet`、`raw_row` | 原始文件，写作 `<deposit 或来源>/<deposit 内的路径>`（最后一段是原始文件名；zip 内的文件写作 `<压缩包>::<路径>`）、工作表、该文件中从 0 起的数据行号。12 个 `paper` 来源（数值从文章转录）和 `map_only` 行为空。BCC 的 `raw_row` 是 BCC csv 的行号（8,979 行全部核对过）。`V3` 行的位置在 `library_table_file` / `library_row`。 |
| `raw_row_key` | 没有行号的行：来源自己的行 id（`paper` 来源为配比编号）。 |
| `library_table_file`、`library_table_id`、`library_row` | `V3` 行：早期库从 deposit 文件中抽出的表的文件、表 id 和行。 |
| `row_source_id`、`row_source_kind` | deposit 给出的行级来源及其类型（`doi`、`ref`、`station`、`lab`、`none`）。 |
| `build_part` | 取得批次：`earlier_library`（早期库收集）、`earlier_library_parsed_later`（其文件于 2026-10-27 解析）、`download_2026-10-27`、`download_2026-10-29`。 |

## records：数值列（组分 kg/m³，强度 MPa，龄期 d）

| 列 | 含义 |
|---|---|
| `cement`、`slag`、`fly_ash`、`silica_fume`、`limestone`、`calcined_clay`、`other_scm`、`water`、`sp`、`coarse_agg`、`fine_agg`、`inert_filler`、`activator` | 配比组分，kg/m³。`activator` = NaOH + Na₂SiO₃ 溶液；`inert_filler` = 石英粉等不计入胶材的填料；`sp` = 减水剂。 |
| `wb` | water / (cement + slag + fly_ash + silica_fume + limestone + calcined_clay + other_scm)，由发布的 kg/m³ 列算出。这是本库自己的口径：`water` 取发布值，石灰石粉和所有 `other_scm` 计入胶材，`inert_filler` 不计。各来源的口径不同（见下），所以 `wb` 可能与来源报告的比值不同。填在早期库和 2026-10-27 补充中报告了水和胶材的行上（地聚物除外）；地聚物、2026-10-29 的 deposit（需要时用同一公式自行计算）以及 Mendeley 7wk5nd9jz8 中水泥未报告的 21 行（胶材不全）为空。 |
| `wb_reported` | 来源原样报告的水胶比（字符串，按原样）。口径随来源：有的报 w/c，有的报水/粉体（含填料），有的不把石灰石粉或石英粉算作胶材，有的用有效水而 `water` 是总用水。填在给出比值列的来源上，以及 1.0.0 更正过、且来源给出比值的行上。 |
| `scm_reported_zero` | 早期库的列：所有掺合料列为 0 且来源明确如此（NA = 不知道）。 |
| `age_d`、`fc_MPa`、`fc_unit_src` | 龄期（d）、抗压强度（MPa）、来源中的单位（psi 已换算）。 |
| `specimen_shape`、`specimen_size_mm`、`aspect_ratio`、`specimen_note` | 试件，按报告。不做形状或尺寸换算。 |
| `curing_T`、`curing_RH`、`curing_regime` | 养护温度、相对湿度、养护制度（自由文本，按报告）。 |
| `material_family`、`material_subfamily` | `normal`、`HPC`、`UHPC`、`geopolymer`、`recycled`、`fiber`、`mortar`、`foam`、`other`；子类如 `SCC`、`3DP`、`pavement`。 |
| `country`、`design_grade`、`cement_type`、`cement_brand`、`cement_fc3d`、`cement_fc28d`、`slump_mm`、`cast_date`、`batch_id` | 背景信息，来源给出时才有。 |
| `notes`、`lineage_note` | 构建备注：单位换算、未映射字段的原值、已知副本的说明；被更正的行另有一句以 "Corrected in 1.0.0" 开头的说明，写明移动了什么。 |

**各来源中的水与比值。** `water` 是来源的水列。多数来源是总拌合水；再生骨料汇编里可能包括骨料吸水，而报告的 w/b 用的是有效水（Mendeley wc898ff5pj）；工厂记录可能是有效（饱和面干）水（Zenodo 23438204，见 `notes`）。地聚物中，有的来源给的是含激发剂溶液中水的总水量，有的只给额外加水；`flag_geo_water_is_extra` 标出 Mendeley 7ns5bvy6ry 中 `water` 很可能只是额外加水（或为 0）的行，下文的合理性标记对每个地聚物行都按宽松读法处理（最多 0.7 × `activator` 可能被重复计入）。`wb` 与来源报告的比值在 17 个 deposit、22 张表的 13,758 行上做过对照（`validation/wb_consistency/`）：82.7 % 在来源比值的舍入范围内一致。其余来自来源的口径不同（w/c、水粉比、胶材范围不同：5 张表 4,577 行，按来源自己的口径能复现其中 95.7 %）、有效水与总水之别（2 张表 1,092 行），以及来源自己的质量算不出自己的比值的行（7 张表 3,962 行，其中 90 % 一致）。

## records：合理性标记

由 `concretebench/plausibility.py` 按发布值计算（构建、加载包和测试用的是同一份代码）。`load_tests` 默认去掉标了 `flag_volume_impossible` 或 `flag_aggregate_packing` 的试验：这些是任何骨料都解释不了的配比，不是已证实的错误。`flag_agg_density_atypical` 和 `flag_wb_atypical` 是提示，保留。三版规则及其对照原件的验证见 `validation/plausibility/`。

绝对体积：1 m³ 的各组分加上空气正好填满 1 m³。对非骨料列，V = Σ m / (1000 · SG)，NA 按 0 计，比重取下表；V_typ 用典型比重，V_lo 用上限（最紧凑），V_hi 用下限（最蓬松）。地聚物行从 V_typ 和 V_lo 中减去 min(`water`, 0.7 · `activator`) / 1000。

| 列 | 下限 | 典型 | 上限 |
|---|---|---|---|
| `cement` | 2.85 | 3.15 | 3.20 |
| `slag` | 2.80 | 2.90 | 3.00 |
| `fly_ash` | 1.90 | 2.30 | 2.80 |
| `silica_fume` | 2.10 | 2.20 | 2.40 |
| `limestone` | 2.60 | 2.70 | 2.80 |
| `calcined_clay` | 2.30 | 2.50 | 2.70 |
| `other_scm` | 1.90 | 2.50 | 3.40 |
| `inert_filler` | 2.20 | 2.65 | 3.20 |
| `water` | 1.00 | 1.00 | 1.00 |
| `sp` | 1.00 | 1.10 | 1.40 |
| `activator` | 1.20 | 1.45 | 1.60 |

配比*完整*指报告了水（地聚物：水或激发剂）、胶材（地聚物：或激发剂）以及该类型所需的骨料：净浆为细、粗骨料都报告为 0；砂浆为细骨料 > 0 且粗骨料为 0（`mortar` / `UHPC` 类可以为 NA）；混凝土为粗骨料 > 0 且报告了细骨料。细、粗骨料都是 NA 的行不论类别都算不完整。*轻质*行指 `material_family = foam` 或 `material_subfamily = EPS_lightweight_block`。

| 列 | 含义 |
|---|---|
| `agg_density_implied` | 配比在 2 % 含气、典型比重下正好填满 1 m³ 时，骨料（`fine_agg` + `coarse_agg`）必须具有的比重（= g/cm³ 下的密度）：A / (1000 · (0.98 − V_typ))，保留 3 位小数。只在完整、非轻质、有骨料（且 0.98 − V_typ ≥ 0.05）的行上有值，其余为 NA。60,455 行的中位数 2.694，其中 91.4 % 落在 2.1–3.0。 |
| `flag_volume_impossible` | 任何密度的骨料都解释不了报告的质量：(a) 非骨料组分在最高比重下单独就超过 1.02 m³；(b) 不计空气、非骨料组分最紧凑时，骨料比重仍须高于 5.5（任何有骨料的行，完整与否都查）；(c) 完整配比：含气 10 %、非骨料组分最蓬松时，骨料比重须低于 0.5；(d) 完整净浆：即使取最低比重也不到 0.88 m³。`load_tests` 默认去掉。 |
| `flag_agg_density_atypical` | 未被判为体积不可能、但 `agg_density_implied` 不在 2.1–3.0 的行。与轻骨料或重骨料一致，也可能是录入错误；库里没有骨料种类，二者无法区分。 |
| `flag_aggregate_packing` | `fine_agg` 或 `coarse_agg` 超过 2,000 kg/m³（单一粒级超过普通骨料在 1 m³ 内能堆积的量），`agg_density_implied` 在 (3.0, 5.5] 内（重骨料）的行除外。`load_tests` 默认去掉。 |
| `flag_wb_atypical` | 报告了水泥、非地聚物、`wb` 不在 0.10–1.5。取决于什么算胶材（见上）。 |

盲区：配比不完整的行（30.0 %）只能用 (a)、(b) 检查；几乎不改变体积的错误（错的水胶比、写错的胶材）查不出；库里没有骨料种类，轻骨料或重骨料与录入错误看起来一样。强度没有合理性标记：`fc_MPa ≤ 0` 由加载函数处理（`positive_fc`）。

## records：谱系列

| 列 | 含义 |
|---|---|
| `source_node` | 来源节点 = `dataset_origin::source_id`；BCC benchmark 按 DOI 再拆分。 |
| `obs_cluster` | 观测簇：报告同一次物理试验的所有行（同一试验被转录进多个数据集）共用一个 id。id 只在本版本内有效。 |
| `representative_rank` | 簇内优先级；1 = 去重规则选中的行（一手来源 > 文献提取 > 汇编 > 再分发）。 |
| `is_representative` | 簇内带值的行中排在最前的一行（`map_only` 行永远不是代表）。只由 `map_only` 行组成的簇没有代表。 |
| `is_representative_core` | 只在 core 档的行中选出的代表（簇内第一条 `core_ccby` 行）；簇内没有 core 行时为空。 |
| `n_members` | 簇的大小（两个文件合计）。 |
| `link_type` | 该行并入其簇的依据：`rep`（排名第 1 的行）、`within_source`（同一来源内的重发）、`gp2_sp_ignored`（同一来源的表格副本，只差外加剂文字）、`pointer_dd62_v3_v2`（同一 deposit 的两个版本）、`strict_exact`、`strict_round`（所有组分和 fc 相同，或舍入后相同）、`lineage_relaxed`（在已确证存在抄录关系的来源对内，水泥和水相同、fc 相差不超过 0.1 MPa；抄录者可能删掉或改名了某些列）、`const_ratio`（配比和龄期相同，fc 相差一个在该来源对 ≥ 3 个配比上都不变的系数，如 ×0.85 的立方体换算圆柱体）、`const_ratio_noage`（一方没有龄期时的 `const_ratio`）、`age_imputed_strict` / `age_imputed_relaxed`（一方没有龄期，其余按严格 / 放宽规则匹配）。对被更正的行，从胶材或填料列移出的量也参与比较，所以两个被更正的行只有移出量相同时才会合并。 |
| `source_cluster` | 源级谱系簇（共享 ≥ 3 个观测且 ≥ 较小节点 10 %，或 ≥ 100 个观测，或 ≥ 某节点 50 % 的来源节点；单链并查集）。 |
| `paper_id`、`paper_link` | 该行自己的论文级来源及解析依据：`compilation_ref_tierA` / `compilation_ref_tierB`（来自汇编的参考文献表或作者–年份标签；A 直接、B 间接）、`bcc_doi`、`bcc_benchmark_doi`、`paper_level_deposit`（文章表格）、`row_doi`、`anonymised_plant_source`（Zenodo 23438204：匿名工厂 `S###`）、`compilation_ref_list`（汇编的编号参考文献表）。格式：DOI；`T:<标题>`；`AY:<作者|年份>`；`<deposit>|<参考文献>`。 |
| `paper_id_cluster` | 簇的论文：代表行自己的论文；没有则取成员中出现最多的论文（并列时按字典序）。 |
| `paper_level_source` | 计算独立来源用的单位：`paper:<paper_id_cluster>`；不知道论文时为 `node:<代表行的 source_node>`。 |
| `upstream_ref`、`upstream_row_id`、`upstream_block` | 与 Marani et al. 2020（Materials 13:4757）表 S2 的对齐：该行在 S2 中的索引（S2 内部完全重复的写作 `a;b`）和连续块编号。用于 Mendeley 85r7bh4zsz、98583gp5hp，Zenodo 15473351、21051633。 |
| `license_class` | 该行来源 deposit 的许可分档：`core_ccby`（CC BY 4.0 或 MIT）、`ext_ccbync`（CC BY-NC）、`map_only`（不发值）。这不是本仓库的许可，本仓库整体为 CC BY-NC 4.0（LICENSE.md）。 |
| `values_withheld` | `map_only` 行：值列为空。 |

## records：flag

所有 flag 都是严格的布尔值，行级，按发布值判定，不改任何值。

| 列 | 含义 |
|---|---|
| `flag_no_age` | 没有龄期。 |
| `flag_no_mix_kg` | 没有任何 kg/m³ 组分（只有强度的行、只给比值的来源）。 |
| `flag_scm_unknown` | 用了掺合料但量或类型不知（Mendeley 7chtgrwkv3、n6g74dcgvm、545xsxk8h7）。 |
| `flag_parse_dup` | 早期版本的解析重复。本版本 0 行（已移除）；为兼容保留。 |
| `flag_error` | 早期库版本中已标为错误的行。 |
| `flag_age_conflict` | 去重时因与簇内另一龄期冲突而被拒的行。 |
| `flag_derived_aggregate` | 早期版本的中位数聚合行。本版本 0 行；为兼容保留。 |
| `flag_augmented` | Zenodo 4620872：每个强度等级的第 51–100 行 = 第 1–50 行 × 0.95–1.05。 |
| `flag_replicate_stats_inconsistent` | 重复试件的统计特征与实验室重复不符：ConcreteXAI（Zenodo 10553470，组内 CV 中位 1.6 %）；Mendeley gz6xh68z3x 中五个试件值 S1–S5 恰为等差数列的块。 |
| `flag_unsplit_compilation` | 没有行级论文的多论文汇编：Mendeley 85r7bh4zsz、98583gp5hp，Zenodo 15473351、21051633（Marani 谱系）和 Zenodo 19387776。 |
| `flag_age_label_unverified` | 龄期 28 取自数据集标签而非来源。本版本 0 行；为兼容保留。 |
| `flag_geo_water_is_extra` | Mendeley 7ns5bvy6ry 中 `water` 很可能只是额外加水、或记为 0 的地聚物行（建模注意事项；值未改）。 |
| `flag_naoh_molarity_implausible` | NaOH 摩尔浓度超过饱和（20 °C 下 > 19.1 M）：浓度或质量有一个记错。 |
| `flag_water_reducer_not_in_sp` | Zenodo 8150177：有减水剂（> 0）但没有计入 `sp`。 |
| `flag_scm_percent_only` | Mendeley n7fmt6kz2v：替代量只给 %，掺合料列不能当 0。 |
| `flag_rule_scm_na0` | 补值规则 2 会把本行掺合料的 NA 填为 0。 |
| `flag_rule_mk_to_cc` | 补值规则 2a：Zenodo 8150177 的 `other_scm`（偏高岭土）移到 `calcined_clay`。 |
| `flag_rule_coarse_na0` | 补值规则 3：砂浆 / UHPC / SIFCON 行的 `coarse_agg` NA → 0。 |
| `flag_rule_sp_na0` | 补值规则 3：`sp` NA → 0（按来源判定）。 |
| `flag_rule_sp_from_admixture_text` | 补值规则 1：Mendeley gp2nvxn6zg 的外加剂文字换算为 `sp` kg/m³。 |
| `flag_base_recipe_unreported` | Kassel DoE deposit（DaKS 56.2、491）：只给每批的砂 / 填料 / 减水剂 / 石墨，基准配方（水泥、水）没有报告。 |
| `flag_scm_type_unknown` | Zenodo 23438204 工厂批次：`other_scm` 是未说明类型的掺合物（填料、粉煤灰或硅灰）。 |
| `flag_water_derived_from_wb` | Zenodo 22641358（RILEM TC 306-CFR）：来源只给胶材总量（写在 `notes` 的 `binder_total_kg_m3=`）和 w/b；发布件里 `water` 为 NA，`scripts/water_from_wb.py` 按 w/b × 胶材推出水量。 |
| `flag_depositor_excluded` | Zenodo 23432580：原作者在自己的分析中排除的行。 |

合理性标记（`flag_volume_impossible`、`flag_agg_density_atypical`、`flag_aggregate_packing`、`flag_wb_atypical`）见上面单独一节。

构建中的独立试验参考子集（`build/counts.py` 的计数用），是代表行上 `flag_replicate_stats_inconsistent`（只算 ConcreteXAI 的行）、`flag_augmented`、`flag_derived_aggregate`、`flag_parse_dup`、`flag_error`、`flag_age_conflict`、`flag_no_age`、`flag_no_mix_kg`、`flag_scm_unknown` 全为 False 的那部分。

## members.csv

`record_id`、`license_class`、`deposit_id`、`source_node`、`obs_cluster`、`representative_record_id`（该簇 `is_representative` 的那一行）、`representative_rank`、`is_representative`、`is_representative_core`、`link_type`、`source_cluster`、`paper_id`、`paper_id_cluster`、`paper_level_source`：含义同上。

## sources.csv

`source_node`、`dataset_origin`、`source_id`、`deposit_id`、`license_class`、`rows_raw`、`rows_representative`、`source_cluster`（众数）、`material_family`（众数）、`rows_with_paper_id`、`n_papers`、`flag_unsplit_compilation`、`legacy_source_id`、`origin_type`（早期库记录的 study / compilation）、`source_rank`（1 一手、2 文献提取、3 汇编、4 再分发、5 派生）、`rank_reason`、`upstream`（已知上游，如 Marani 2020、Torres 2023、Safhi、UCI）、`attribution_text`、`license_as_stated`。

## deposits.csv

`deposit_id`、`candidate_id`、`repository`、`url`、`doi_or_url`、`title`、`creators`、`pub_year`、`license_as_stated`、`license_class`、`release_tier`（`core_ccby`、`ext_ccbync`、`map_only`、`registered_only`）、`tier_reason`、`ingest_status`（`ingested`、`not_ingested`、`removed_from_scope`）、`ingest_reason`、`attribution_text`、`upstream_caveat`、`checked_date`、`local_copy`（原始文件的取得途径：早期库收集、2026-10-27 或 2026-10-29 下载、BCC csv，或文章表格没有数据文件）、`n_files`、`bytes`、`files_md5`（`文件名:md5;…`，zip 按下载原包计，图片不计）、`licence_snapshot`（记录许可的仓库元数据快照或许可登记条目；快照本身不分发）、`acquired_date`、`rows_raw`、`rows_representative`、`source_nodes`。

`candidate_id` 是 deposit 在 2026-10-29 筛查清单中的编号（更早登记的 deposit 为空）。`ingest_status` 取值：`ingested` = 本版本有行；`not_ingested` = 筛查后只登记、没有行（原因见 `ingest_reason`）；`removed_from_scope` = 只以内部转录形式存在、从未取得原件，本版本没有行。`tier_reason` 说明许可分档的理由，`upstream_caveat` 说明该 deposit 的许可覆盖什么、不覆盖什么（针对 2026-10-29 之前登记的 72 个 deposit）。自由文本为英文；作者名和原始文件名按原样保留。
