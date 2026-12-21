"""The words of the website: titles, descriptions, copy. {placeholders} are numbers that build.py fills from data/."""

HOME = {
    "en": {
        "title": "ConcreteBench: largest open concrete compressive strength dataset",
        "description": (
            "{rows} records of concrete mix proportions and compressive strength from {deposits} public deposits, "
            "de-duplicated into {tests} tests. Parquet, CSV, Python loader."
        ),
        "h1": "The largest open dataset of concrete mix designs and compressive strengths",
        "lead": (
            "ConcreteBench puts {rows} compressive-strength records from {deposits} public deposits into one table: "
            "mix proportions in kg/m³, age in days, strength in MPa. Copies of the same test are linked, which leaves "
            "{tests} independent tests, and every record leads back to the deposit and file it came from."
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
        "title": "ConcreteBench：最大的公开混凝土配合比与抗压强度数据集",
        "description": (
            "来自 {deposits} 个公开数据库的 {rows} 条混凝土配合比与抗压强度记录，去重后为 {tests} 个独立试验。"
            "Parquet、CSV 格式，附 Python 加载包，可直接用于机器学习。"
        ),
        "h1": "最大的公开混凝土配合比与抗压强度数据集",
        "lead": (
            "ConcreteBench 把 {deposits} 个公开 deposit 里的 {rows} 条抗压强度记录放进一张表：配合比 kg/m³、"
            "龄期（天）、强度 MPa。同一次试验的副本已经关联起来，去重后是 {tests} 个独立试验；"
            "每条记录都能追到它的来源 deposit 和原始文件。"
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
        "sources": "Sources",
        "usage": "Usage",
        "faq": "FAQ",
        "other_lang": "中文",
        "copy_label": "Copy",
        "copied": "Copied",
        "get_data": "Get the data",
        "records": "records",
        "output": "Output",
        "contact": "Yuyue Zhang, Department of Statistics, Purdue University",
        "report": "Report a value or suggest a source",
        "licence": "Data and code: CC BY-NC 4.0. Each record keeps the licence tier of its source deposit.",
    },
    "zh": {
        "skip": "跳到正文",
        "materials": "材料",
        "sources": "来源",
        "usage": "用法",
        "faq": "常见问题",
        "other_lang": "English",
        "copy_label": "复制",
        "copied": "已复制",
        "get_data": "获取数据",
        "records": "条记录",
        "output": "输出",
        "contact": "Yuyue Zhang，普渡大学统计系（Department of Statistics, Purdue University）",
        "report": "报告数值错误或推荐新来源",
        "licence": "数据和代码：CC BY-NC 4.0。每条记录保留其来源 deposit 的许可档。",
    },
}

# One page per material. `where` is the pandas filter shown in the code example; build.py evaluates the same string.
MATERIALS = [
    {
        "slug": "normal-concrete-dataset",
        "name": "Normal concrete",
        "zh": "普通混凝土",
        "where": 'tests["material_family"] == "normal"',
        "var": "normal",
        "title": "Concrete mix design dataset: {tests} tests | ConcreteBench",
        "h1": "Normal concrete mix design dataset",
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
        "name": "UHPC",
        "zh": "超高性能混凝土（UHPC）",
        "where": 'tests["material_family"] == "UHPC"',
        "var": "uhpc",
        "title": "UHPC compressive strength dataset: {tests} tests | ConcreteBench",
        "h1": "UHPC compressive strength dataset",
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
        "name": "Geopolymer and alkali-activated",
        "zh": "地聚物与碱激发混凝土",
        "where": 'tests["material_family"] == "geopolymer"',
        "var": "geopolymer",
        "title": "Geopolymer concrete dataset: {tests} strength tests | ConcreteBench",
        "h1": "Geopolymer and alkali-activated concrete dataset",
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
        "name": "Recycled aggregate",
        "zh": "再生骨料混凝土",
        "where": 'tests["material_family"] == "recycled"',
        "var": "recycled",
        "title": "Recycled aggregate concrete dataset: {tests} tests | ConcreteBench",
        "h1": "Recycled aggregate concrete dataset",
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
        "name": "Mortar and 3D-printed concrete",
        "zh": "砂浆与 3D 打印混凝土",
        "where": 'tests["material_family"] == "mortar"',
        "var": "mortar",
        "title": "Mortar and 3D-printed concrete dataset: {tests} tests | ConcreteBench",
        "h1": "Mortar and 3D-printed concrete dataset",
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
        "name": "Fibre-reinforced",
        "zh": "纤维混凝土",
        "where": 'tests["material_family"] == "fiber"',
        "var": "fibre",
        "title": "Fiber-reinforced concrete dataset: {tests} tests | ConcreteBench",
        "h1": "Fibre-reinforced concrete dataset",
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
        "name": "Self-compacting and high-performance",
        "zh": "自密实与高性能混凝土",
        "where": (
            '(tests["material_family"] == "HPC") | tests["material_subfamily"].isin(["SCC", "SCC_high_strength"])'
        ),
        "var": "scc_hpc",
        "title": "Self-compacting concrete dataset: {tests} tests | ConcreteBench",
        "h1": "Self-compacting and high-performance concrete dataset",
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
        "{tests} compressive strength tests of {short} from {deposits} public deposits: mix in kg/m³, age, source. "
        "CSV, Parquet, Python loader."
    ),
    "lead": (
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
    "title": "{deposits} public concrete strength datasets in one list | ConcreteBench",
    "description": (
        "A list of {deposits} public datasets with concrete compressive strength data: title, authors, repository, "
        "licence, size and link. All are combined in ConcreteBench."
    ),
    "h1": "{deposits} public datasets of concrete strength",
    "lead": (
        "ConcreteBench is built on the work of the people who published these datasets. Each one is linked to its "
        "original deposit. If you use rows that came from a deposit, please credit it: <code>cb.cite(tests)</code> "
        "returns the attribution texts."
    ),
}
