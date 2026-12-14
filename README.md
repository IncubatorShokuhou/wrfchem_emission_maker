# WRF-Chem Emission Maker

[中文](#中文) · [English](#english) · [数据](data/README.md) · [案例](examples/README.md) · [化学机制怎么配](docs/chemistry.md)

## 中文

给中国及周边的 WRF-Chem 跑人为排放用：读你的 `namelist.wps`，把月清单做成逐时 `wrfchemi`，支持嵌套域，按重叠面积守恒分配。

**中国境内用 MEIC。** 这是中国自己的月清单，分行业，VOC 已按 RADM2 拆好。全球清单（比如单独用 HTAP）替不了这块。

**域伸出中国、需要境外排放时，再加 HTAP_v3。** 程序用 MEIC 有效格当掩膜：掩膜里用 MEIC，外面用 HTAP，重叠部分去掉，避免算两次。国际船舶单独保留。整个域都在 MEIC 里就只给 MEIC。

**排放文件按 RADM2 + MADE/SORGAM 写。** MEIC 下载时 VOC 机制选 RADM2。同一份文件也能给 CBMZ、CBMZ/MOSAIC 用：`emiss_opt = 3`、`emiss_inpt_opt = 1`，跑 CBMZ 时加 `--no2-fraction 0`。常用 `chem_opt`、坑和物种细节见 [化学机制怎么配](docs/chemistry.md)。

### 安装

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
wrf-emissions --help
```

需要 Python 3.10+。也可用 `python -m wrf_emissions`。

### 准备数据并跑起来

1. 按 [MEIC 说明](data/meic/README.md) 准备 ZIP（案例用 `data/meic/meic_v2p0.zip`）。要补境外排放再按 [HTAP 说明](data/htap/README.md) 下载。
2. 快速试跑（北京附近单域、跨月逐日）：

```bash
wrf-emissions --wps examples/meic_only/namelist.wps \
  --meic data/meic/meic_v2p0.zip --meic-sectors total \
  --mode daily --output results/meic-only
```

换成自己的区域：把 `--wps`、MEIC 年月和 `--output` 改掉即可。[案例说明](examples/README.md) 里有嵌套域命令和接入 WRF 的步骤。

### 两种模式

| 模式 | 干什么 | 输出 |
| --- | --- | --- |
| `--mode daily` | 按日期做逐时排放 | 每天一个 `wrfchemi_d…_日期` |
| `--mode monthly` | 做某个月的代表日，天天循环用 | 每域 `wrfchemi_00z_d…` 和 `wrfchemi_12z_d…` |

常用开关：`--meic-year`、`--meic-sectors`（`total` / `sectors` / `auto`）；要 HTAP 就一起给 `--htap-dir`、`--htap-year`、`--htap-voc-workbook`；时间/垂直廓线改 [config.ini](config.ini)；`--levels` 要和 WRF 的 `kemit` 一致（默认 7）。每次会写 `conservation.json` 方便对总量。

本工具只做人为排放。气象、化学初边值、生物源、火点、海盐、沙尘等另外配。[分配方法](docs/methodology.md) · [验证与局限](docs/validation.md) · [化学机制怎么配](docs/chemistry.md)

## English

Builds hourly anthropogenic `wrfchemi` files for WRF-Chem over China and nearby areas. It reads your `namelist.wps`, supports nests, and remaps by overlapping area without losing mass.

**Use MEIC inside China.** It is the Chinese monthly inventory, with sectors and RADM2 VOCs. A global inventory alone does not replace it.

**Add HTAP_v3 when the domain needs emissions outside MEIC.** Valid MEIC cells are the mask: MEIC inside, HTAP outside, overlap removed so nothing is double-counted. International shipping is kept. If the whole domain sits inside MEIC, MEIC alone is enough.

**Files are written as RADM2 + MADE/SORGAM.** On the MEIC download page, choose RADM2 for VOCs. The same files also work with CBMZ and CBMZ/MOSAIC: set `emiss_opt = 3`, `emiss_inpt_opt = 1`, and pass `--no2-fraction 0` for CBMZ. See [Chemistry options](docs/chemistry.md) for `chem_opt` values and caveats.

### Install

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
wrf-emissions --help
```

Python 3.10+. Same entry point: `python -m wrf_emissions`.

### Data and a first run

1. Prepare the MEIC ZIP ([instructions](data/meic/README.md); examples use `data/meic/meic_v2p0.zip`). Add HTAP if you need emissions outside China ([instructions](data/htap/README.md)).
2. Quick start near Beijing, daily across a month boundary:

```bash
wrf-emissions --wps examples/meic_only/namelist.wps \
  --meic data/meic/meic_v2p0.zip --meic-sectors total \
  --mode daily --output results/meic-only
```

For your own case, change `--wps`, the MEIC months, and `--output`. [Examples](examples/README.md) cover nested domains and WRF setup.

### Two modes

| Mode | Use | Output |
| --- | --- | --- |
| `--mode daily` | Hourly emissions by date | One `wrfchemi_d…_date` per day |
| `--mode monthly` | One representative day, reused every day | `wrfchemi_00z_d…` and `wrfchemi_12z_d…` per domain |

Useful flags: `--meic-year`, `--meic-sectors` (`total` / `sectors` / `auto`); for HTAP pass `--htap-dir`, `--htap-year`, and `--htap-voc-workbook` together; edit profiles in [config.ini](config.ini); keep `--levels` equal to WRF `kemit` (default 7). Each run writes `conservation.json`.

This tool only prepares anthropogenic emissions. Meteorology, chemical ICs/BCs, biogenics, fires, sea salt, and dust are separate. [Methodology](docs/methodology.md) · [Validation](docs/validation.md) · [Chemistry options](docs/chemistry.md)

## 目录 / Layout

| 路径 | 内容 |
| --- | --- |
| [`data/`](data/README.md) | MEIC / HTAP 怎么下、怎么放 |
| [`examples/`](examples/README.md) | 案例命令、namelist、参考结果 |
| [`docs/`](docs/chemistry.md) | 化学机制、分配方法、验证 |
| [`wrf_emissions/`](wrf_emissions/) | 程序代码 |
| [`config.ini`](config.ini) | 默认日变化、周变化、垂直廓线 |
| [`tests/`](tests/) | 不依赖清单的冒烟测试 |
| `results/` | 本地输出（Git 忽略） |

清单 ZIP 和生成的 NetCDF 只留在本地，不进 Git。

## 测试 / Tests

```bash
python -m unittest discover -s tests -v
```
