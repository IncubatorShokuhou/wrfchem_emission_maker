# WRF-Chem Emission Maker

[中文](#中文) · [English](#english) · [数据 / Data](data/README.md) · [案例 / Examples](examples/README.md)

## 中文

本工具为中国及周边的 WRF-Chem 模拟生成逐时人为排放 `wrfchemi`。中国境内用 MEIC；模拟域伸出 MEIC 覆盖范围时，用 HTAP_v3 补境外。程序从 `namelist.wps` 读取网格，支持多层嵌套，并按源格与目标格的重叠面积做守恒分配。

### 中国区为什么用 MEIC

MEIC 是中国月尺度人为源清单：分行业，VOC 已按 RADM2 分解，有效格约 0.25°，覆盖中国陆域及清单给出的近海格点。中国区模拟的境内排放用这一套，不用全球清单替换。

HTAP_v3 是全球清单，活动水平和污染控制与 MEIC 不是同一套数据。它在这里只填 MEIC 盖不到的地方。程序用当月 MEIC 有效格做掩膜：与掩膜相交的 HTAP 地面源和国内船舶会被去掉，避免和 MEIC 算两次；掩膜以外的 HTAP 保留。国际船舶在整个模拟域内单独保留。沿海和国界按 MEIC 的 0.25° 有效格衔接，交接处可以有明显梯度。

- 模拟域整个落在 MEIC 掩膜里时，只提供 MEIC。掩膜外排放为零。
- 域包含中国以外的陆域、或需要境外排放时，同时提供 HTAP_v3。三层华东案例就是这样，并用 2018 年同月的 HTAP 作为 2023 年境外排放的代理。
- 模拟区不在中国、只需要一套全球清单时，直接处理 HTAP 即可。本工具解决的是境内 MEIC、境外 HTAP 这一套拼接。

### 支持的化学参数化方案

只生成 **RADM2 气相化学 + MADE/SORGAM 气溶胶**（WRF-Chem 4.7.1）的人为排放。`namelist.input` 与排放文件配套使用：

| 参数 | 取值 | 作用 |
| --- | --- | --- |
| `chem_opt` | `2` | RADM2 + MADE/SORGAM |
| `emiss_opt` | `3` | 该机制的人为排放物种 |
| `emiss_inpt_opt` | `1` | 从 `wrfchemi*`（`auxinput5`）读入 |
| `kemit` | 默认 `7`，与 `--levels` 相同 | 排放层数 |
| `io_style_emissions` | 逐日 `2`，代表日 `1` | 按日期读文件，或每日循环 `00z`/`12z` |

MEIC 必须是已按 RADM2 分解的 VOC 产品，成员名如 `RADM2_ETH.nc`。常规污染物为 `SO2`、`NOx`、`CO`、`NH3`、`PM10`、`PM25`、`BC`、`OC`。HTAP 只有 NMVOC 总量，程序用 JRC 的 GEIA 分区质量谱归并到同一组 RADM2 物种，默认亚洲谱（`--htap-voc-region`）。

写出的气体是 `E_SO2`、`E_NO`、`E_NO2`、`E_CO`、`E_NH3`，以及 `E_CH4`、`E_ETH`、`E_HC3`、`E_HC5`、`E_HC8`、`E_OL2`、`E_OLT`、`E_OLI`、`E_TOL`、`E_XYL`、`E_HCHO`、`E_ALD`、`E_KET`、`E_ISO`、`E_CSL`、`E_ORA2`，单位 mol km⁻² h⁻¹。NOx 先按 NO₂ 当量换成摩尔，默认 90% 记入 NO、10% 记入 NO₂（`--no2-fraction`）。

颗粒物是 MADE/SORGAM 的 `E_ECI`、`E_ECJ`、`E_ORGI`、`E_ORGJ`、`E_PM25I`、`E_PM25J`、`E_PM_10`。BC 进入 EC，OC 按质量系数 1.0 进入有机气溶胶，PM₂.₅ 减去 BC 和 OC 的剩余进入 PM25，PM₁₀ 减去 PM₂.₅ 进入 PM_10。细模态 I/J 按 20%/80% 拆分。NetCDF 单位属性为 `ug/m3 m/s`（即 µg m⁻² s⁻¹）。

同一机制里还有清单没有单列来源的变量，文件里写零：`E_TERP`、`E_HONO`、`E_CO2`、`E_HCL`、`E_CH3CL`，以及一次硫酸盐、一次硝酸盐、海盐、氯和生物质燃烧有机气溶胶（`E_SO4I/J`、`E_NO3I/J`、`E_NAAI/J`、`E_CLI/J`、`E_ORGI_A/J`、`E_ORGI_BB/J` 等）。CBMZ、RACM、MOZART、SAPRC，以及 MOSAIC、GOCART，使用另一套排放变量名；那些 `chem_opt` 不读这套 `E_*` 字段。换机制需要另做物种映射。转换假设见 [分配方法](docs/methodology.md)。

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

This tool builds hourly anthropogenic `wrfchemi` files for WRF-Chem simulations over China and its surroundings. MEIC supplies emissions inside China. HTAP_v3 fills the part of the domain outside MEIC coverage. The tool reads the grid from `namelist.wps`, supports nested domains, and conservatively remaps emissions by source–target cell overlap.

### Why MEIC for China

MEIC is the monthly Chinese anthropogenic inventory: sector-resolved, with VOCs already speciated for RADM2, on roughly 0.25° valid cells covering China's land and the near-shore cells the inventory provides. Simulations over China use it for emissions inside that mask. A global inventory is not a substitute for those totals.

HTAP_v3 is a global inventory. Its activity data and control information differ from MEIC, so this tool uses it only where MEIC has no valid cell. Each month's valid MEIC cells form a mask. HTAP land sectors and domestic shipping that overlap the mask are removed, so those emissions are not counted twice. HTAP outside the mask is kept. International shipping is kept over the whole domain. Along coasts and national borders the join follows the 0.25° MEIC cells, and the gradient there can be steep.

- If the whole domain lies inside the MEIC mask, supply MEIC only. Emissions outside the mask are zero.
- If the domain includes land outside China, or the simulation needs emissions from outside China, supply HTAP_v3 as well. The three-nest eastern-China examples do this, and use HTAP for the same month of 2018 as a proxy for 2023 emissions outside MEIC.
- If the domain is outside China and a single global inventory is enough, process HTAP directly. This tool is the China splice: MEIC inside the mask, HTAP outside it.

### Supported chemical parameterization

The files contain anthropogenic emissions for **RADM2 gas chemistry with MADE/SORGAM aerosols** in WRF-Chem 4.7.1. Match `namelist.input` to that package:

| Option | Value | Role |
| --- | --- | --- |
| `chem_opt` | `2` | RADM2 + MADE/SORGAM |
| `emiss_opt` | `3` | Anthropogenic species for that package |
| `emiss_inpt_opt` | `1` | Read `wrfchemi*` through `auxinput5` |
| `kemit` | `7` by default, equal to `--levels` | Number of emission layers |
| `io_style_emissions` | `2` for daily files, `1` for a representative day | Dated files, or the `00z`/`12z` pair repeated each day |

The MEIC ZIP must include VOCs already speciated for RADM2, with members such as `RADM2_ETH.nc`. The conventional pollutants are `SO2`, `NOx`, `CO`, `NH3`, `PM10`, `PM25`, `BC`, and `OC`. HTAP provides bulk NMVOC. The tool lumps it into the same RADM2 groups with JRC's regional GEIA mass profiles. The default region is Asia (`--htap-voc-region`).

Gas variables are `E_SO2`, `E_NO`, `E_NO2`, `E_CO`, `E_NH3`, and `E_CH4`, `E_ETH`, `E_HC3`, `E_HC5`, `E_HC8`, `E_OL2`, `E_OLT`, `E_OLI`, `E_TOL`, `E_XYL`, `E_HCHO`, `E_ALD`, `E_KET`, `E_ISO`, `E_CSL`, `E_ORA2`, in mol km⁻² h⁻¹. NOx mass is converted from NO₂ equivalents; 90% is assigned to NO and 10% to NO₂ by default (`--no2-fraction`).

Particle variables follow MADE/SORGAM: `E_ECI`, `E_ECJ`, `E_ORGI`, `E_ORGJ`, `E_PM25I`, `E_PM25J`, and `E_PM_10`. BC becomes EC. OC becomes organic aerosol with a mass factor of 1.0. PM₂.₅ minus BC and OC becomes PM25. PM₁₀ minus PM₂.₅ becomes PM_10. Fine modes I/J are split 20%/80%. The NetCDF units attribute is `ug/m3 m/s` (µg m⁻² s⁻¹).

The mechanism also expects species the inventories do not supply. Those variables are written as zero: `E_TERP`, `E_HONO`, `E_CO2`, `E_HCL`, `E_CH3CL`, plus primary sulfate and nitrate, sea salt, chloride, and biomass-burning organic aerosol (`E_SO4I/J`, `E_NO3I/J`, `E_NAAI/J`, `E_CLI/J`, `E_ORGI_A/J`, `E_ORGI_BB/J`). CBMZ, RACM, MOZART, SAPRC, MOSAIC, and GOCART use different emission variable names. Those `chem_opt` settings do not read this `E_*` set. Another mechanism needs its own species map. Conversion assumptions are in the [methodology](docs/methodology.md).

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
