# WRF-Chem Emission Maker

[中文](#中文) · [English](#english) · [数据](data/README.md) · [案例](examples/README.md) · [化学机制](docs/chemistry.md)

## 中文

本程序将月尺度人为源清单分配到 WRF 网格，生成 WRF-Chem 所需的逐时 `wrfchemi` 文件。网格取自 `namelist.wps`，支持多层嵌套；源格与目标格之间按重叠面积守恒分配。适用区域为中国及周边。

中国境内排放采用 MEIC。MEIC 为分行业的中国月格点清单，VOC 已按 RADM2 机制分解；全球清单不能替代境内人为源总量与空间结构。模拟域超出 MEIC 覆盖时，以 HTAP_v3 补充境外排放：程序以当月 MEIC 有效格为掩膜，掩膜内保留 MEIC，掩膜外保留 HTAP，重叠部分剔除以免重复计数；国际船舶排放在全计算域内单独保留。域完全落在 MEIC 覆盖内时，仅需 MEIC。

输出物种按 RADM2 气相化学与 MADE/SORGAM 气溶胶命名，面向 WRF-Chem 4.7.1。下载 MEIC 时 VOC 机制须选 RADM2。同一套文件亦可用于 CBMZ 及 CBMZ/MOSAIC：`emiss_opt = 3`、`emiss_inpt_opt = 1`；若采用 CBMZ，生成时需设 `--no2-fraction 0`。可用的 `chem_opt`、物种清单与注意事项见 [化学机制](docs/chemistry.md)。空间拼接、时间与垂直分配见 [分配方法](docs/methodology.md)；检验与局限见 [验证](docs/validation.md)。

本程序只处理人为源。气象场、化学初边条件，以及生物源、火点、海盐和沙尘等，需按具体个例另行配置。

### 安装

Python 3.10 或更高版本：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
wrf-emissions --help
```

亦可使用 `python -m wrf_emissions`。

### 数据与试算

1. 按 [MEIC 说明](data/meic/README.md) 准备清单 ZIP（算例使用 `data/meic/meic_v2p0.zip`）。需要境外排放时，再按 [HTAP 说明](data/htap/README.md) 准备九种污染物及 NMVOC 分解谱。
2. 下列命令生成北京附近单域、跨月边界的逐日排放：

```bash
wrf-emissions --wps examples/meic_only/namelist.wps \
  --meic data/meic/meic_v2p0.zip --meic-sectors total \
  --mode daily --output results/meic-only
```

更换区域时修改 `--wps`、MEIC 对应年月与 `--output`。嵌套域命令及接入 WRF-Chem 的步骤见 [案例](examples/README.md)。

### 运行模式

| 模式 | 用途 | 输出 |
| --- | --- | --- |
| `--mode daily` | 按 UTC 日期生成逐时排放 | 每域每日一个 `wrfchemi_d<domain>_<date>`，含结束时刻 |
| `--mode monthly` | 指定月份的代表日，供逐日循环 | 每域 `wrfchemi_00z_d<domain>` 与 `wrfchemi_12z_d<domain>` |

`--meic-year` 可覆盖清单年份；`--meic-sectors` 取 `total`、`sectors` 或 `auto`。启用 HTAP 时须同时给出 `--htap-dir`、`--htap-year` 与 `--htap-voc-workbook`。日变化、周变化与垂直廓线由 [config.ini](config.ini) 控制；`--levels` 须与 WRF 的 `kemit` 一致，默认均为 7。每次运行写出 `conservation.json`，记录重映射前后的月总量。

## English

This program maps monthly anthropogenic inventories onto the WRF grid and writes hourly `wrfchemi` files for WRF-Chem. The grid is taken from `namelist.wps`, including nested domains. Mass is conserved by apportioning each source cell according to its overlap with target cells. The intended application is China and its surroundings.

Emissions inside China come from MEIC, a sector-resolved monthly gridded inventory with VOCs already speciated for RADM2. A global inventory does not replace the domestic anthropogenic totals or their spatial structure. Outside MEIC coverage, HTAP_v3 supplies the remainder: valid MEIC cells form a monthly mask; MEIC is kept inside the mask, HTAP outside it, and overlapping land-sector and domestic-shipping contributions are removed. International shipping is retained over the full domain. When the domain lies entirely within MEIC coverage, MEIC alone is sufficient.

Output species follow RADM2 gas-phase chemistry and MADE/SORGAM aerosols for WRF-Chem 4.7.1. On the MEIC download page, select RADM2 for VOC speciation. The same files can drive CBMZ and CBMZ/MOSAIC with `emiss_opt = 3` and `emiss_inpt_opt = 1`; for CBMZ, set `--no2-fraction 0` at generation time. Supported `chem_opt` values, species lists, and caveats are in [Chemistry](docs/chemistry.md). Spatial splicing and temporal–vertical allocation are in [Methodology](docs/methodology.md); checks and limits are in [Validation](docs/validation.md).

The program prepares anthropogenic emissions only. Meteorology, chemical initial and boundary conditions, and sources such as biogenics, open fires, sea salt, and dust are configured separately for each case.

### Installation

Python 3.10 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
wrf-emissions --help
```

The same entry point is available as `python -m wrf_emissions`.

### Data and a first run

1. Prepare the MEIC ZIP ([instructions](data/meic/README.md); examples use `data/meic/meic_v2p0.zip`). For emissions outside China, prepare the nine HTAP pollutants and the NMVOC workbook ([instructions](data/htap/README.md)).
2. The command below builds daily emissions for a single domain near Beijing across a month boundary:

```bash
wrf-emissions --wps examples/meic_only/namelist.wps \
  --meic data/meic/meic_v2p0.zip --meic-sectors total \
  --mode daily --output results/meic-only
```

For another domain, change `--wps`, the MEIC months, and `--output`. Nested-domain commands and WRF-Chem coupling are in [Examples](examples/README.md).

### Run modes

| Mode | Purpose | Output |
| --- | --- | --- |
| `--mode daily` | Hourly emissions for UTC dates | One `wrfchemi_d<domain>_<date>` per day and domain, including the end time |
| `--mode monthly` | Representative day for a given month, reused daily | `wrfchemi_00z_d<domain>` and `wrfchemi_12z_d<domain>` per domain |

`--meic-year` overrides the inventory year; `--meic-sectors` is `total`, `sectors`, or `auto`. HTAP requires `--htap-dir`, `--htap-year`, and `--htap-voc-workbook` together. Hourly, weekly, and vertical profiles are set in [config.ini](config.ini). `--levels` must match WRF `kemit` (default 7). Each run writes `conservation.json` with monthly totals before and after remapping.

## 目录 / Layout

| Path | Contents |
| --- | --- |
| [`data/`](data/README.md) | MEIC and HTAP acquisition and placement |
| [`examples/`](examples/README.md) | Example commands, namelists, reference output |
| [`docs/`](docs/chemistry.md) | Chemistry options, methodology, validation |
| [`wrf_emissions/`](wrf_emissions/) | Source code |
| [`config.ini`](config.ini) | Default diurnal, weekly, and vertical profiles |
| [`tests/`](tests/) | Inventory-free smoke tests |
| `results/` | Local run output (ignored by Git) |

Inventory archives and generated NetCDF files remain local and are not tracked.

## 测试 / Tests

```bash
python -m unittest discover -s tests -v
```
