"""The words of the website: titles, descriptions, copy. {placeholders} are numbers that build.py fills from data/."""

HOME = {
    "en": {
        "title": "Largest open concrete dataset: {rows} strength records | ConcreteBench",
        "description": (
            "Look up concrete mixes by material, age and strength in your browser or in Python. Normal, UHPC, "
            "geopolymer, recycled and 3D-printed. Free for research."
        ),
        "h1": "The largest open concrete dataset",
        "h1_count": "{rows} strength records",
        "lead": (
            "ConcreteBench is the largest open dataset of concrete compressive strength and mix design. Search it here "
            "by material, age and strength, download what you need as CSV, or load it in Python. The {rows} records "
            "come from {deposits} public deposits. Copies of the same test are linked, which leaves {tests} "
            "independent tests, and every record leads back to the deposit and file it came from."
        ),
        "picture": (
            "A cut concrete cube. Each of its {deposits} coloured stones is one public dataset, and its size is the "
            "number of records."
        ),
        "summary": (
            "ConcreteBench is the largest open dataset of concrete compressive strength and mix design: {rows} records "
            "from {deposits} public deposits in one table, with mix proportions in kg/m³, age in days and strength in "
            "MPa. Copies of the same test are linked, which leaves {tests} independent tests, and every record leads "
            "back to the deposit and file it came from."
        ),
        "label_title": "Release {version}",
        "label": [
            ("Records", "{rows}"),
            ("Independent tests", "{tests}"),
            ("Public deposits", "{deposits}"),
            ("Paper-level sources", "at least {papers}"),
            ("Columns", "{columns}"),
            ("Files", "Parquet and CSV"),
            ("Licence", "CC BY-NC 4.0"),
        ],
        "cut_title": "A cut through the dataset",
        "cut": (
            "Each particle is one public deposit, drawn with an area proportional to its records. Point at a "
            "particle for its title; select it for its source and licence."
        ),
        "cut_link": "All {deposits} deposits as a list",
        "materials_title": "Tests by material",
        "materials": (
            "{valued} of the independent tests carry values. Each page lists the deposits behind one material, how "
            "often each field is reported, and the code to load the tests."
        ),
        "materials_head": ["Material", "Independent tests", "Deposits", "Age reported", "Mix in kg/m³"],
        "materials_note": (
            "The {overlap} self-compacting tests of the normal family are in the first and the last row. A further "
            "{rest} tests are foamed concrete or other cement-based materials."
        ),
        "record_title": "What a record holds",
        "record": [
            (
                "Mix",
                "13 components in kg/m³: cement, slag, fly ash, silica fume, limestone, calcined clay, other SCMs, "
                "water, superplasticiser, coarse and fine aggregate, inert filler, alkaline activator. Reported for "
                "{mix} of the tests.",
            ),
            (
                "Strength and age",
                "Compressive strength in MPa and age in days, converted to common units. Age is reported for {age} "
                "of the tests.",
            ),
            (
                "Specimen and curing",
                "Shape, size, curing temperature, humidity and regime where the source gives them. Values stay as "
                "reported, with no shape or size conversion.",
            ),
            (
                "Origin",
                "The deposit, the original file, its sheet and row where they are recorded, and the licence and "
                "attribution text of the deposit. The tests come from {countries} countries and regions where a "
                "country is named.",
            ),
            (
                "Lineage",
                "Which records are copies of one test, the paper behind it where known, and grouping keys that keep a "
                "source on one side of a train/test split.",
            ),
            ("Quality flags", "{flags} true/false columns to filter on, each with a description of what it marks."),
        ],
        "record_link": "Every column, explained",
        "load_title": "Load it in Python",
        "load": (
            "The first call downloads two Parquet files (about 3 MB), checks their SHA-256 and caches them. After that "
            "it works offline."
        ),
        "load_link": "Options, defaults and splitting without leakage",
        "places_title": "Where to get it",
        "places": [
            ("GitHub", "{repo}", "Data, loader, documentation, and forms to report a value or suggest a source"),
            ("Hugging Face", "{hf}", 'Browse the table online, or <code>load_dataset("EWAN921/ConcreteBench")</code>'),
            ("Kaggle", "{kaggle}", "The same tables with CSV copies, and a starter notebook"),
            ("ModelScope", "{modelscope}", "The same tables with a description in Chinese"),
            ("PyPI", "{pypi}", "<code>pip install concretebench</code>"),
            ("Zenodo", "https://doi.org/{doi}", "Every release archived with its own DOI"),
        ],
        "cite_title": "Cite it",
        "cite": (
            "Please also credit the deposits behind the rows you use: <code>cb.cite(tests)</code> returns their "
            "attribution texts and licences."
        ),
    },
    "zh": {
        "title": "最大的公开混凝土数据集：{rows} 条强度记录 | ConcreteBench",
        "description": (
            "在线按材料、龄期、强度查混凝土配合比，也可以下载 CSV 或用 Python 加载。普通混凝土、UHPC、地聚物、"
            "再生骨料、3D 打印都有，每条记录都能查到出处，科研免费用。"
        ),
        "h1": "最大的公开混凝土数据集",
        "h1_count": "{rows} 条强度记录",
        "lead": (
            "ConcreteBench 是最大的公开混凝土抗压强度与配合比数据集。可以直接在这里按材料、龄期和强度查，下载成 CSV，"
            "或者用 Python 加载。{rows} 条记录来自 {deposits} 个公开 deposit；同一次试验的副本已经关联起来，"
            "去重后是 {tests} 个独立试验，每条记录都能追到来源 deposit 和原始文件。"
        ),
        "picture": "切开的混凝土立方体：{deposits} 颗彩色石子各代表一个公开数据集，大小按记录数。",
        "summary": (
            "ConcreteBench 是最大的公开混凝土抗压强度与配合比数据集：把 {deposits} 个公开 deposit 里的 {rows} 条记录"
            "放进一张表，配合比 kg/m³、龄期（天）、强度 MPa。同一次试验的副本已经关联起来，"
            "去重后是 {tests} 个独立试验；每条记录都能追到它的来源 deposit 和原始文件。"
        ),
        "label_title": "{version} 版",
        "label": [
            ("记录", "{rows}"),
            ("独立试验", "{tests}"),
            ("公开 deposit", "{deposits}"),
            ("论文级来源", "至少 {papers}"),
            ("列", "{columns}"),
            ("文件", "Parquet 和 CSV"),
            ("许可", "CC BY-NC 4.0"),
        ],
        "cut_title": "数据集的一个切面",
        "cut": "每颗骨料是一个公开 deposit，面积按记录数画。指向一颗可以看标题，点开可以看来源和许可。",
        "cut_link": "{deposits} 个 deposit 的完整列表（英文）",
        "materials_title": "按材料看试验",
        "materials": (
            "{valued} 个独立试验有数值。每类材料各有一页（英文）：来自哪些 deposit、各字段的填写比例、加载代码。"
        ),
        "materials_head": ["材料", "独立试验", "Deposit", "有龄期", "有 kg/m³ 配合比"],
        "materials_note": (
            "普通混凝土里的 {overlap} 个自密实试验同时计入首行和末行。另有 {rest} 个试验是泡沫混凝土或其他水泥基材料。"
        ),
        "record_title": "一条记录里有什么",
        "record": [
            (
                "配合比",
                "13 个组分，单位 kg/m³：水泥、矿渣、粉煤灰、硅灰、石灰石粉、煅烧黏土、其他掺合料、水、减水剂、"
                "粗骨料、细骨料、惰性填料、碱激发剂。{mix} 的试验有报告。",
            ),
            ("强度和龄期", "抗压强度 MPa，龄期天，单位已统一。{age} 的试验有龄期。"),
            ("试件和养护", "形状、尺寸、养护温度、湿度和制度，来源给了就有。数值保持原样，不做形状或尺寸换算。"),
            (
                "出处",
                "来源 deposit、原始文件，有记录的还给出工作表和行号，以及该 deposit 的许可和署名文本。"
                "写明国家的试验来自 {countries} 个国家和地区。",
            ),
            ("谱系", "哪些记录是同一试验的副本，能查到的论文，以及让同一来源落在训练集或测试集同一侧的分组键。"),
            ("质量标记", "{flags} 个真 / 假列，可直接用来筛选，每个都说明标记的是什么。"),
        ],
        "record_link": "每一列的说明",
        "load_title": "用 Python 加载",
        "load": "首次调用会下载两个 Parquet 文件（约 3 MB），校验 SHA-256 后缓存；之后可以离线使用。",
        "load_link": "选项、默认值和不泄漏的划分（英文）",
        "places_title": "从哪里获取",
        "places": [
            ("GitHub", "{repo}", "数据、加载包、文档，以及报告数值错误和推荐新来源的表单"),
            ("魔搭 ModelScope", "{modelscope}", "同样的表，附中文说明，不用连 GitHub 就能下载"),
            ("Hugging Face", "{hf}", '在线浏览表格，或 <code>load_dataset("EWAN921/ConcreteBench")</code>'),
            ("Kaggle", "{kaggle}", "同样的表，附 CSV 版本和入门 notebook"),
            ("PyPI", "{pypi}", "<code>pip install concretebench</code>"),
            ("Zenodo", "https://doi.org/{doi}", "每个版本都有存档和自己的 DOI"),
        ],
        "cite_title": "引用",
        "cite": "同时请署名所用行背后的原 deposit：<code>cb.cite(tests)</code> 返回它们的署名文本和许可。",
    },
}

UI = {
    "en": {
        "skip": "Skip to content",
        "materials": "Materials",
        "search": "Search",
        "search_tests": "Search the tests",
        "sources": "Sources",
        "usage": "Usage",
        "faq": "FAQ",
        "other_lang": "中文",
        "copy_label": "Copy",
        "copied": "Copied",
        "get_data": "Get the data",
        "paper": "Paper (PDF)",
        "records": "records",
        "output": "Output",
        "tagline": "the largest open concrete dataset",
        "contact": "Yuyue Zhang, Department of Statistics, Purdue University",
        "report": "Report a value or suggest a source",
        "licence": "Data and code: CC BY-NC 4.0. Each record keeps the licence tier of its source deposit.",
    },
    "zh": {
        "skip": "跳到正文",
        "materials": "材料",
        "search": "查询",
        "search_tests": "查询试验",
        "sources": "来源",
        "usage": "用法",
        "faq": "常见问题",
        "other_lang": "English",
        "copy_label": "复制",
        "copied": "已复制",
        "get_data": "获取数据",
        "paper": "论文（PDF）",
        "records": "条记录",
        "output": "输出",
        "tagline": "最大的公开混凝土数据集",
        "contact": "Yuyue Zhang，普渡大学统计系（Department of Statistics, Purdue University）",
        "report": "报告数值错误或推荐新来源",
        "licence": "数据和代码：CC BY-NC 4.0。每条记录保留其来源 deposit 的许可档。",
    },
}

# One page per material. `where` is the pandas filter shown in the code example; build.py evaluates the same string.
MATERIALS = [
    {
        "slug": "normal-concrete-dataset",
        "search": "normal",
        "name": "Normal concrete",
        "zh": "普通混凝土",
        "where": 'tests["material_family"] == "normal"',
        "var": "normal",
        "title": "Normal concrete mix design dataset: {tests} strength tests | ConcreteBench",
        "dataset": "Normal concrete mix design dataset",
        "what": "normal concrete, with and without supplementary cementitious materials",
        "short": "normal concrete",
        "about": (
            "Ordinary concretes, with and without supplementary cementitious materials. The sources run from "
            "laboratory programmes and literature compilations to site cube tests and ready-mix plant batches. "
            "Pavement, self-compacting and seawater-mixed concretes are marked in <code>material_subfamily</code>."
        ),
        "keywords": [
            "concrete mix design",
            "concrete mix proportions",
            "supplementary cementitious materials",
            "fly ash",
        ],
    },
    {
        "slug": "uhpc-dataset",
        "search": "uhpc",
        "name": "UHPC",
        "zh": "超高性能混凝土（UHPC）",
        "where": 'tests["material_family"] == "UHPC"',
        "var": "uhpc",
        "title": "UHPC dataset: {tests} compressive strength tests | ConcreteBench",
        "dataset": "UHPC compressive strength dataset",
        "what": "ultra-high-performance concrete (UHPC)",
        "short": "ultra-high-performance concrete (UHPC)",
        "about": (
            "Ultra-high-performance concrete uses more components than ordinary concrete, so silica fume, quartz "
            "powder and other inert fillers, limestone and superplasticiser each have their own column. Most UHPC is "
            "made without coarse aggregate, and many sources leave that field out."
        ),
        "keywords": ["UHPC", "ultra-high-performance concrete", "silica fume", "quartz powder"],
    },
    {
        "slug": "geopolymer-concrete-dataset",
        "search": "geopolymer",
        "name": "Geopolymer and alkali-activated",
        "zh": "地聚物与碱激发混凝土",
        "where": 'tests["material_family"] == "geopolymer"',
        "var": "geopolymer",
        "title": "Geopolymer concrete dataset: {tests} strength tests | ConcreteBench",
        "dataset": "Geopolymer and alkali-activated concrete dataset",
        "what": "geopolymer and alkali-activated concrete",
        "short": "geopolymer and alkali-activated concrete",
        "about": (
            "The <code>activator</code> column holds the sodium hydroxide and sodium silicate solution in kg/m³, "
            "next to fly ash, slag and the other precursors. Sources count water in two ways: the total, or only the "
            "water added on top of the activator solution. <code>flag_geo_water_is_extra</code> marks the second kind."
        ),
        "keywords": ["geopolymer concrete", "alkali-activated concrete", "alkaline activator", "fly ash", "slag"],
    },
    {
        "slug": "recycled-aggregate-concrete-dataset",
        "search": "recycled",
        "name": "Recycled aggregate",
        "zh": "再生骨料混凝土",
        "where": 'tests["material_family"] == "recycled"',
        "var": "recycled",
        "title": "Recycled aggregate concrete dataset: {tests} strength tests | ConcreteBench",
        "dataset": "Recycled aggregate concrete dataset",
        "what": "concrete with recycled aggregate or waste materials",
        "short": "recycled aggregate concrete",
        "about": (
            "Concretes made with recycled aggregate, and a smaller group with other waste materials as aggregate. "
            "Natural and recycled fractions are summed in <code>coarse_agg</code> and <code>fine_agg</code>; where a "
            "source gives the split, it is kept in <code>notes</code>."
        ),
        "keywords": ["recycled aggregate concrete", "RAC", "recycled concrete aggregate", "waste materials"],
    },
    {
        "slug": "mortar-3d-printed-concrete-dataset",
        "search": "mortar",
        "name": "Mortar and 3D-printed concrete",
        "zh": "砂浆与 3D 打印混凝土",
        "where": 'tests["material_family"] == "mortar"',
        "var": "mortar",
        "title": "Mortar and 3D-printed concrete dataset: {tests} tests | ConcreteBench",
        "dataset": "Mortar and 3D-printed concrete dataset",
        "what": "mortar and 3D-printed concrete",
        "short": "mortar and 3D-printed concrete",
        "about": (
            "Cement mortars, and {printed} tests of 3D-printed concrete from the RILEM TC 304-ADC interlaboratory "
            'study, marked <code>material_subfamily == "3DP"</code>. Coarse aggregate is left empty or zero, as the '
            "sources report it."
        ),
        "keywords": ["mortar", "3D-printed concrete", "3D concrete printing", "additive manufacturing"],
    },
    {
        "slug": "fiber-reinforced-concrete-dataset",
        "search": "fibre",
        "name": "Fibre-reinforced",
        "zh": "纤维混凝土",
        "where": 'tests["material_family"] == "fiber"',
        "var": "fibre",
        "title": "Fiber-reinforced concrete dataset: {tests} strength tests | ConcreteBench",
        "dataset": "Fibre-reinforced concrete dataset",
        "what": "fibre-reinforced (fiber-reinforced) concrete",
        "short": "fiber-reinforced concrete",
        "about": (
            "Concretes with steel, basalt, polymer, natural and nano-scale fibres. Fibre type and dosage are not "
            "among the 13 mix columns: sources describe them too differently to share one. Each row names the "
            "original file it came from, where the fibre data can be read."
        ),
        "keywords": ["fiber-reinforced concrete", "fibre-reinforced concrete", "FRC", "steel fibre", "basalt fibre"],
    },
    {
        "slug": "self-compacting-concrete-dataset",
        "search": "scc",
        "name": "Self-compacting and high-performance",
        "zh": "自密实与高性能混凝土",
        "where": (
            '(tests["material_family"] == "HPC") | tests["material_subfamily"].isin(["SCC", "SCC_high_strength"])'
        ),
        "var": "scc_hpc",
        "title": "Self-compacting concrete dataset: {tests} SCC and HPC tests | ConcreteBench",
        "dataset": "Self-compacting and high-performance concrete dataset",
        "what": "self-compacting concrete (SCC) and high-performance concrete (HPC)",
        "short": "self-compacting and high-performance concrete",
        "about": (
            "This page joins two groups: every test in the HPC family, and the self-compacting concretes marked "
            "<code>SCC</code> in the normal family. The code below selects both, so the {overlap} SCC tests of the "
            "normal family are also counted on the normal concrete page."
        ),
        "keywords": ["self-compacting concrete", "self-consolidating concrete", "SCC", "high-performance concrete"],
    },
]

MATERIAL_PAGE = {
    "description": (
        "Filter tests of {short} by age and strength, see the source and reported mix of each, and download them as "
        "CSV. Free for research."
    ),
    "lead": (
        "{tests} independent compressive-strength tests of {what}, from {deposits} public deposits and at least "
        "{papers} papers or datasets. Filter them by age and strength, see the mix in kg/m³ where the source reports "
        "it, and download your selection as CSV."
    ),
    "picture": (
        "A cut concrete cube in which every stone is a public dataset. The {deposits} coloured ones have tests of "
        "{short}."
    ),
    "summary": (
        "{tests} independent compressive-strength tests of {what}, collected from {deposits} public deposits and at "
        "least {papers} papers or datasets. Mix proportions in kg/m³, age in days, strength in MPa, one row per test."
    ),
}

FIELDS = [
    ("fc_MPa", "Compressive strength"),
    ("age_d", "Age"),
    ("cement", "Cement"),
    ("slag", "Slag"),
    ("fly_ash", "Fly ash"),
    ("silica_fume", "Silica fume"),
    ("limestone", "Limestone powder"),
    ("calcined_clay", "Calcined clay"),
    ("other_scm", "Other SCMs"),
    ("water", "Water"),
    ("sp", "Superplasticiser"),
    ("coarse_agg", "Coarse aggregate"),
    ("fine_agg", "Fine aggregate"),
    ("inert_filler", "Inert filler"),
    ("activator", "Alkaline activator"),
    ("specimen_shape", "Specimen shape"),
    ("specimen_size_mm", "Specimen size"),
    ("curing_regime", "Curing regime"),
    ("curing_T", "Curing temperature"),
]

SOURCES = {
    "title": "{deposits} public concrete datasets: size, licence, link | ConcreteBench",
    "description": (
        "A list of {deposits} public datasets with concrete compressive strength data: title, authors, repository, "
        "licence, size and link. All are combined in ConcreteBench."
    ),
    "h1": "{deposits} public concrete datasets",
    "lead": (
        "These are the public datasets of concrete compressive strength that ConcreteBench combines, and it is built "
        "on the work of the people who published them. Each one is linked to its original deposit. If you use rows "
        "that came from a deposit, please credit it: <code>cb.cite(tests)</code> returns the attribution texts."
    ),
}

# The search page. A material is one or two values of a column; build.py makes the filter that the page runs and the
# pandas filter that it shows from the same entry. In `found`, %t and %s are the counts of tests and of sources.
SEARCH_MATERIALS = [
    ("normal", "Normal concrete", "普通混凝土", "material_family", ["normal"]),
    ("uhpc", "UHPC", "超高性能混凝土（UHPC）", "material_family", ["UHPC"]),
    ("hpc", "High-performance concrete", "高性能混凝土（HPC）", "material_family", ["HPC"]),
    ("scc", "Self-compacting concrete", "自密实混凝土（SCC）", "material_subfamily", ["SCC", "SCC_high_strength"]),
    ("geopolymer", "Geopolymer and alkali-activated", "地聚物与碱激发混凝土", "material_family", ["geopolymer"]),
    ("recycled", "Recycled aggregate", "再生骨料混凝土", "material_family", ["recycled"]),
    ("rubber", "Rubberised concrete", "橡胶混凝土", "deposit_id", ["MENDELEY_hpnrd55h4c_v2"]),
    ("fibre", "Fibre-reinforced", "纤维混凝土", "material_family", ["fiber"]),
    ("mortar", "Mortar, 3D-printed included", "砂浆（含 3D 打印）", "material_family", ["mortar"]),
    ("3dp", "3D-printed", "3D 打印混凝土", "material_subfamily", ["3DP"]),
    ("foam", "Foamed concrete", "泡沫混凝土", "material_family", ["foam"]),
    ("other", "Other cement-based", "其他水泥基材料", "material_family", ["other"]),
]

SEARCH = {
    "en": {
        "path": "search/",
        "title": "Search concrete mixes by strength, age and material | ConcreteBench",
        "description": (
            "Pick a material, an age and a strength range to see the matching concrete tests, with source and "
            "reported mix in kg/m³. Download them as CSV."
        ),
        "h1": "Search concrete mixes by strength, age and material",
        "lead": (
            "Choose a material, an age and a strength range to list the matching tests, each with the public dataset "
            "it came from and, where the source reports it, its mix in kg/m³. The selection downloads as a CSV file."
        ),
        "material": "Material",
        "any": "Any material",
        "age": "Age, days",
        "strength": "Compressive strength, MPa",
        "from": "from",
        "to": "to",
        "contains": "Contains",
        "parts": {
            "slag": "slag",
            "fly_ash": "fly ash",
            "silica_fume": "silica fume",
            "limestone": "limestone",
            "calcined_clay": "calcined clay",
        },
        "mix_only": "Only tests that report the mix",
        "all": "Include the {left_out} tests that carry a quality flag",
        "why": "what the flags mark",
        "sort": "Order",
        "orders": {
            "": "As in the dataset",
            "fc": "Strength, lowest first",
            "-fc": "Strength, highest first",
            "age": "Age, lowest first",
            "-age": "Age, highest first",
        },
        "clear": "Clear",
        "csv": "Download CSV",
        "head": ["Material", "Age, d", "Strength, MPa", "Mix, kg/m³", "Specimen", "Source"],
        "more": "Show {} more",
        "code_title": "The same selection in Python",
        "code": "The snippet follows your choices and returns the same tests with every column of the dataset.",
        "note": (
            "Values are as the source reports them, and an empty cell means not reported. Components reported as "
            "zero are left out of the table and kept in the CSV file. The data are free for non-commercial use "
            "(CC BY-NC 4.0); please credit the datasets behind your selection."
        ),
        "noscript": "This page needs JavaScript. The same table can be searched on Hugging Face.",
        "loading": "Loading the tests…",
        "failed": "The tests could not be loaded. Reload the page, or open the table on Hugging Face.",
        "found": "%t from %s",
        "test": ["{} test", "{} tests"],
        "source": ["{} public dataset", "{} public datasets"],
        "none": "No test matches. Widen the age or the strength range.",
        "crossed": "No test matches: a lower limit is above its upper limit.",
        "credit": "Datasets to credit: {}",
        "credit_head": ["Dataset", "Repository", "Licence", "Tests"],
        "shapes": {"cube": "cube", "cylinder": "cylinder", "prism": "prism", "other_AR": "other"},
        "subfamilies": {
            "3DP": "3D-printed",
            "pavement": "pavement",
            "SCC": "self-compacting",
            "SCC_high_strength": "self-compacting, high strength",
            "seawater_mixed": "seawater-mixed",
            "EPS_lightweight_block": "lightweight EPS block",
        },
        "families": {
            "normal": "Normal concrete",
            "UHPC": "UHPC",
            "HPC": "High-performance",
            "geopolymer": "Geopolymer",
            "recycled": "Recycled aggregate",
            "fiber": "Fibre-reinforced",
            "mortar": "Mortar",
            "foam": "Foamed",
            "other": "Other cement-based",
        },
        "mix": {
            "cement": "cement",
            "slag": "slag",
            "fly_ash": "fly ash",
            "silica_fume": "silica fume",
            "limestone": "limestone",
            "calcined_clay": "calcined clay",
            "other_scm": "other SCM",
            "water": "water",
            "sp": "superplasticiser",
            "coarse_agg": "coarse agg.",
            "fine_agg": "fine agg.",
            "inert_filler": "filler",
            "activator": "activator",
        },
    },
    "zh": {
        "path": "zh/search/",
        "title": "混凝土配合比查询：按材料、龄期、强度筛选 | ConcreteBench",
        "description": (
            "按材料、龄期和强度范围查 {default} 个混凝土抗压强度试验，直接看配合比（kg/m³）和数据出处，"
            "结果可下载为 CSV。"
        ),
        "h1": "按材料、龄期和强度查混凝土试验",
        "lead": (
            "选材料、龄期和强度范围，列出符合条件的试验，每个都带配合比（kg/m³）和它来自哪个公开数据集。"
            "选出来的结果可以下载为 CSV 文件。"
        ),
        "material": "材料",
        "any": "全部材料",
        "age": "龄期（天）",
        "strength": "抗压强度（MPa）",
        "from": "从",
        "to": "到",
        "contains": "含有",
        "parts": {
            "slag": "矿渣",
            "fly_ash": "粉煤灰",
            "silica_fume": "硅灰",
            "limestone": "石灰石粉",
            "calcined_clay": "煅烧黏土",
        },
        "mix_only": "只看报告了配合比的试验",
        "all": "包括带质量标记的 {left_out} 个试验",
        "why": "标记是什么（英文）",
        "sort": "排序",
        "orders": {
            "": "数据集里的顺序",
            "fc": "强度从低到高",
            "-fc": "强度从高到低",
            "age": "龄期从短到长",
            "-age": "龄期从长到短",
        },
        "clear": "清除",
        "csv": "下载 CSV",
        "head": ["材料", "龄期（天）", "强度（MPa）", "配合比（kg/m³）", "试件", "来源"],
        "more": "再显示 {} 个",
        "code_title": "用 Python 得到同样的结果",
        "code": "代码会跟着上面的选择变化，返回同一批试验，并带上数据集的全部列。",
        "note": (
            "数值与来源报告的一致，空白表示来源没有报告。报告为 0 的组分在表格里省略，在 CSV 里保留。"
            "数据可免费用于非商业用途（CC BY-NC 4.0），使用时请署名所选试验背后的数据集。"
        ),
        "noscript": "这个页面需要 JavaScript。同一张表也可以在 Hugging Face 上查。",
        "loading": "正在加载试验……",
        "failed": "试验没有加载成功。请刷新页面，或在 Hugging Face 上打开这张表。",
        "found": "%t，来自 %s",
        "test": ["{} 个试验", "{} 个试验"],
        "source": ["{} 个公开数据集", "{} 个公开数据集"],
        "none": "没有符合条件的试验。把龄期或强度范围放宽一些。",
        "crossed": "没有符合条件的试验：下限比上限还大。",
        "credit": "需要署名的数据集：{} 个",
        "credit_head": ["数据集", "平台", "许可", "试验"],
        "shapes": {"cube": "立方体", "cylinder": "圆柱体", "prism": "棱柱体", "other_AR": "其他"},
        "subfamilies": {
            "3DP": "3D 打印",
            "pavement": "路面",
            "SCC": "自密实",
            "SCC_high_strength": "高强自密实",
            "seawater_mixed": "海水拌合",
            "EPS_lightweight_block": "EPS 轻质砌块",
        },
        "families": {
            "normal": "普通混凝土",
            "UHPC": "UHPC",
            "HPC": "高性能混凝土",
            "geopolymer": "地聚物",
            "recycled": "再生骨料",
            "fiber": "纤维混凝土",
            "mortar": "砂浆",
            "foam": "泡沫混凝土",
            "other": "其他水泥基",
        },
        "mix": {
            "cement": "水泥",
            "slag": "矿渣",
            "fly_ash": "粉煤灰",
            "silica_fume": "硅灰",
            "limestone": "石灰石粉",
            "calcined_clay": "煅烧黏土",
            "other_scm": "其他掺合料",
            "water": "水",
            "sp": "减水剂",
            "coarse_agg": "粗骨料",
            "fine_agg": "细骨料",
            "inert_filler": "填料",
            "activator": "激发剂",
        },
    },
}
