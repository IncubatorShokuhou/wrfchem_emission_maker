# WRF-Chem Emission Maker

[中文](#中文) · [English](#english) · [数据 / Data](data/README.md) · [案例 / Examples](examples/README.md)

## 中文

本工具把 MEIC 和可选的 HTAP_v3 月格点人为排放转换成逐时 `wrfchemi` 文件。它从 `namelist.wps` 读取 WRF 网格，支持多层嵌套，并按源网格与目标网格的重叠面积保守分配。输出面向 WRF-Chem 4.7.1 的 RADM2 + MADE/SORGAM（`chem_opt = 2`、`emiss_opt = 3`、`emiss_inpt_opt = 1`）。

### 安装和运行

1. 用 Python 3.10 或以上版本安装工具。在仓库根目录执行[安装命令](#安装命令--installation-commands)。
2. 按 [MEIC 数据说明](data/meic/README.md)准备 ZIP，案例使用 `data/meic/meic_v2p0.zip`。需要补充 MEIC 覆盖外的排放时，再按 [HTAP 数据说明](data/htap/README.md)下载九种污染物和 NMVOC 分解谱。本项目的三层案例用 2018 年同月的 HTAP_v3 作为 2023 年境外排放的代理。
3. 用下方[快速开始命令](#快速开始命令--quick-start-command)生成北京周边单域的跨月逐日排放。要换成自己的区域，用 `--wps` 指定对应的 `namelist.wps`，准备覆盖模拟年月的 MEIC 清单，并用 `--output` 指定结果目录。[案例说明](examples/README.md)包含 namelist 字段讲解、嵌套域命令、NetCDF 检查和 WRF-Chem 接入步骤。

### 模式和参数

| 模式 | 时间来源 | 每域输出 | WRF-Chem 模板 |
| --- | --- | --- | --- |
| `--mode daily` | WPS UTC 日期，或显式传入 `--start`、`--end` | 每 UTC 日一个 `wrfchemi_d<domain>_<date>`，包含结束时刻 | [逐日 namelist.input](examples/daily/namelist.input) |
| `--mode monthly` | `--month YYYY-MM` 选取清单月份 | 两个文件 `wrfchemi_00z_d<domain>` 和 `wrfchemi_12z_d<domain>`，每日循环 | [代表日 namelist.input](examples/monthly/namelist.input) |

- MEIC 默认按所处理月份的年份取数据，可用 `--meic-year` 替换清单年份。`--meic-sectors` 选用全国合计（`total`）、分行业（`sectors`）或自动选择（`auto`，默认）。
- 启用 HTAP 时，一起提供 `--htap-dir`、`--htap-year`、`--htap-voc-workbook`。仅用 MEIC 时，覆盖范围外的排放为零。
- `--htap-voc-region` 默认用 `Asia` 的 NMVOC 分解谱，也可选 `Europe`、`North America` 或 `Other`。`--no2-fraction` 默认是 0.1，表示 NOₓ 中 NO₂ 的摩尔分数。
- 每次输出 `conservation.json`，记录各域、各清单和各行业的空间重映射月总量。生成的 `wrfchemi` 默认是压缩的 `NETCDF4_CLASSIC`，也可用 `--netcdf-format NETCDF3_64BIT_OFFSET`。
- 修改 [config.ini](config.ini) 或用 `--config` 指向自定义文件。全国合计 MEIC 使用 `[total]`，分行业 MEIC 与 HTAP 使用对应行业段。`hourly` 为当地时间 00–23 点共 24 项，`weekly` 为周日至周六共 7 项且只用于逐日模式，`vertical` 从最低排放层向上。各组系数自动归一化。默认 `--levels 7`，需与 WRF 的 `kemit` 一致。

代码覆盖人为排放预处理。气象输入、化学初始及侧边界场，以及生物源、独立火点、海盐和沙尘等需按模拟另行配置。[分配方法](docs/methodology.md) · [验证与局限](docs/validation.md)

## English

This tool converts gridded monthly anthropogenic emissions from MEIC and optionally HTAP_v3 into hourly `wrfchemi` files. It reads the WRF grid from `namelist.wps`, supports nested domains, and conservatively distributes emissions by source–target cell overlap. The output targets WRF-Chem 4.7.1 with RADM2 + MADE/SORGAM (`chem_opt = 2`, `emiss_opt = 3`, `emiss_inpt_opt = 1`).

### Install and run

1. Install the tool using Python 3.10 or newer. Run the [installation commands](#安装命令--installation-commands) from the repository root.
2. Follow the [MEIC instructions](data/meic/README.md) to obtain the ZIP. Examples use `data/meic/meic_v2p0.zip`. To supplement emissions outside MEIC coverage, follow the [HTAP instructions](data/htap/README.md) to download all nine pollutants and the NMVOC speciation workbook. The nested examples use HTAP_v3 from the same month of 2018 as a proxy for 2023 emissions outside MEIC coverage.
3. Run the [quick-start command](#快速开始命令--quick-start-command) to generate daily emissions across a month boundary for one domain near Beijing. For your own setup, pass its `namelist.wps` to `--wps`, prepare MEIC data for the required months, and choose an `--output` directory. The [examples](examples/README.md) explain the namelist fields, nested-domain commands, NetCDF checks, and WRF-Chem setup.

### Modes and options

| Mode | Time settings | Output per domain | WRF-Chem template |
| --- | --- | --- | --- |
| `--mode daily` | WPS UTC dates or explicit `--start` and `--end` | One `wrfchemi_d<domain>_<date>` per UTC day, including the end timestamp | [Daily namelist.input](examples/daily/namelist.input) |
| `--mode monthly` | `--month YYYY-MM` selects the inventory month | `wrfchemi_00z_d<domain>` and `wrfchemi_12z_d<domain>`, repeated each day | [Representative-day namelist.input](examples/monthly/namelist.input) |

- MEIC uses the year of the month being processed. Set `--meic-year` to use a different inventory year. With `--meic-sectors`, choose the national total (`total`), individual sectors (`sectors`), or automatic selection (`auto`, the default).
- To enable HTAP, provide `--htap-dir`, `--htap-year`, and `--htap-voc-workbook` together. A MEIC-only run assigns zero emissions outside MEIC coverage.
- `--htap-voc-region` selects the NMVOC speciation profile. It defaults to `Asia` and also supports `Europe`, `North America`, and `Other`. `--no2-fraction` sets the molar fraction of NO₂ in NOₓ and defaults to 0.1.
- Each run writes `conservation.json` with monthly spatial remapping totals by domain, inventory, and sector. The default emission file format is compressed `NETCDF4_CLASSIC`. Use `--netcdf-format NETCDF3_64BIT_OFFSET` for NetCDF3.
- Edit [config.ini](config.ini) or pass a separate file via `--config`. National-total MEIC uses `[total]`, while sector-level MEIC and HTAP use their corresponding sections. `hourly` has 24 local-hour weights from 00 to 23. `weekly` has seven weights, Sunday to Saturday, and applies to daily mode. `vertical` starts at the lowest emission layer. Each profile is normalized. The default of `--levels 7` must match WRF's `kemit`.

The tool preprocesses anthropogenic emissions. Meteorology, chemical initial and lateral boundary conditions, and sources such as biogenic emissions, open fires, sea salt, and dust are configured separately for the simulation. [Methodology](docs/methodology.md) · [Validation and limitations](docs/validation.md)

## 安装命令 / Installation commands

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
wrf-emissions --help
```

`python -m wrf_emissions` 也可调用同一入口。 / The installed CLI is also available as `python -m wrf_emissions`.

## 快速开始命令 / Quick-start command

```bash
wrf-emissions --wps examples/meic_only/namelist.wps \
  --meic data/meic/meic_v2p0.zip --meic-sectors total \
  --mode daily --output results/meic-only
```

[三套案例的完整命令 / Full commands for all three examples](examples/README.md#案例命令--example-commands)

## 目录结构 / Repository layout

| 路径 / Path | 内容 / Contents |
| --- | --- |
| [`data/meic/`](data/meic/README.md) | MEIC 下载说明与本地原始清单 / MEIC download instructions and local inventories |
| [`data/htap/`](data/htap/README.md) | HTAP_v3 下载说明与本地清单、分解谱 / HTAP_v3 download instructions, local inventories, and speciation workbook |
| [`examples/`](examples/README.md) | WPS/WRF 配置、案例命令、参考守恒报告及图件 / WPS and WRF settings, example commands, reference reports, and figures |
| [`docs/`](docs/methodology.md) | 分配方法与验证记录 / Methodology and validation |
| [`scripts/`](scripts/download_htap.sh) | HTAP_v3 下载脚本 / HTAP_v3 downloader |
| [`wrf_emissions/`](wrf_emissions/) | 网格、清单转换、时间分配和 NetCDF 输出 / Grids, inventory conversion, temporal allocation, and NetCDF output |
| [`config.ini`](config.ini) | 默认时间和垂直分配系数 / Default temporal and vertical profiles |
| [`pyproject.toml`](pyproject.toml) | Python 打包和 CLI 入口 / Python packaging and CLI entry point |
| [`tests/`](tests/) | 无需清单的冒烟测试 / Inventory-free smoke tests |
| `results/` | 案例生成的本地输出，由 Git 忽略 / Local example output, ignored by Git |

Git 保留说明、配置、参考守恒报告与图件。原始清单和生成的 NetCDF 保存在本地。 / Git tracks documentation, settings, reference reports, and figures. Inventory files and generated NetCDF files stay local.

## 测试 / Tests

```bash
python -m unittest discover -s tests -v
```
