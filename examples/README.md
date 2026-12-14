# 排放生成案例 / Emission generation examples

[中文](#中文) · [English](#english) · [项目首页 / Project README](../README.md)

## 中文

先完成[安装](../README.md#安装和运行)，再按[数据说明](../data/README.md)准备清单。从仓库根目录执行下方命令。

| 案例 | WPS 输入 | WRF 输入 | 预期输出 |
| --- | --- | --- | --- |
| 1. 华东及周边三层嵌套，逐日 MEIC + HTAP | [namelist.wps](namelist.wps) | [逐日 namelist.input](daily/namelist.input) | 2023-01-06 至 01-08 每域每天 24 帧，01-09 每域另有 00 UTC 末帧，共 12 个排放文件。[守恒报告](daily/output/conservation.json) |
| 2. 同一网格，1 月代表日 MEIC + HTAP | [namelist.wps](namelist.wps) | [代表日 namelist.input](monthly/namelist.input) | 每域两个 12 帧文件，共 6 个文件，固定按 UTC 小时逐日循环。[守恒报告](monthly/output/conservation.json) |
| 3. 北京周边单域，跨月逐日 MEIC | [namelist.wps](meic_only/namelist.wps) | 接入 WRF 时按单域配置 | 2023-01-31 的 24 帧和 02-01 的 00 UTC 末帧，共 2 个文件。守恒报告分别列出 1 月和 2 月。 |

### 怎么读 namelist.wps

- `&share` 中的 `max_dom` 是域数，`start_date` 和 `end_date` 按域排列，使用 UTC。逐日模式要求从 00 UTC 开始，结束时刻对齐整点并写入末帧。逐日模式中的 `--start`、`--end` 分别覆盖所有域的起止时刻。代表日模式用 `--month` 选择排放月份，并从 WPS 读取模拟起始日期写入文件元数据。
- `&geogrid` 中的 `map_proj`、`ref_lat`、`ref_lon`、`truelat1`、`truelat2`、`stand_lon` 定义投影和定位。外层域的 `dx`、`dy` 以米为单位。支持 ARW 固定网格的 `lambert`、`mercator`、`polar`。
- `e_we`、`e_sn` 决定尺寸，例如案例 3 的 31 × 31 交错尺寸对应 30 × 30 排放质量格。嵌套域用 `parent_id`、`parent_grid_ratio`、`i_parent_start` 和 `j_parent_start` 继承父域的位置及分辨率。案例 1、2 的嵌套比分别是 3 和 3，分辨率为 30、10、约 3.33 km。
- 排放工具直接从 `&share` 和 `&geogrid` 构建网格。已有 WPS 输出时，可以传入 `--geo-em-dir`，用各域的 `geo_em.d0*.nc` 核对质量格坐标。运行 WPS 时再按环境配置 `geog_data_path`、气象驱动和 Vtable。

生成前可运行[网格检查命令](#检查-wps-网格--inspect-the-wps-grid)，确认工具读到的 UTC 日期、各域间距和排放网格尺寸。生成命令的 `--wps` 使用同一个文件。

### 检查输出并接入 WRF-Chem

查看每次运行生成的 `conservation.json`。其中按 UTC 月份、域、清单和行业列出月总量，比较 `source_overlap` 和 `mapped` 即可核对空间分配。也可用下面的 Python 命令查看一个排放文件的时间帧、网格大小、排放层和 NO₂ 字段单位。

案例 1、2 将对应的 `namelist.input` 和生成的 `wrfchemi*` 放到 WRF 运行目录，保留文件名。案例 3 仅演示排放预处理。如果需要用 WRF 跑案例 3，以逐日模板为参考，把域数、日期、水平尺寸、网格间距及其他分域选项与单域 WPS 和气象输入对齐。WRF 使用 `auxinput5` 逐时读取，逐日模式的 `io_style_emissions = 2`，代表日模式为 `1`。默认有 7 个排放层，修改 `--levels` 时同步修改 `kemit`。运行 `real.exe` 前，按实际气象输入核对 `num_metgrid_levels`、`num_metgrid_soil_levels` 和 `num_land_cat`。

## English

Complete the [installation](../README.md#install-and-run) and follow the [data instructions](../data/README.md). Run the commands below from the repository root.

| Case | WPS input | WRF input | Expected output |
| --- | --- | --- | --- |
| 1. Three eastern China nests, daily MEIC + HTAP | [namelist.wps](namelist.wps) | [Daily namelist.input](daily/namelist.input) | 24 frames per day and domain on January 6–8, 2023, plus the final 00 UTC frame on January 9 for each domain. 12 emission files in total. [Conservation report](daily/output/conservation.json) |
| 2. Same grid, January representative day with MEIC + HTAP | [namelist.wps](namelist.wps) | [Representative-day namelist.input](monthly/namelist.input) | Two 12-frame files per domain, 6 files in total, repeated at the same UTC hours each day. [Conservation report](monthly/output/conservation.json) |
| 3. Single domain near Beijing, daily MEIC across a month boundary | [namelist.wps](meic_only/namelist.wps) | Configure one WRF domain if running the model | 24 frames on January 31, 2023 and the final 00 UTC frame on February 1. Two emission files and separate January and February entries in the conservation report. |

### Reading namelist.wps

- In `&share`, `max_dom` is the number of domains. `start_date` and `end_date` are UTC timestamps listed in domain order. Daily mode starts at 00 UTC and includes the final timestamp on the hour. Its `--start` and `--end` override the respective WPS dates for all domains. Representative-day mode takes the inventory month from `--month` and records the WPS simulation start in the file metadata.
- In `&geogrid`, `map_proj`, `ref_lat`, `ref_lon`, `truelat1`, `truelat2`, and `stand_lon` describe the projection and placement. The outer domain's `dx` and `dy` are in metres. Supported fixed-grid ARW projections are `lambert`, `mercator`, and `polar`.
- `e_we` and `e_sn` set the dimensions. Case 3 uses 31 × 31 staggered dimensions, giving a 30 × 30 emission mass grid. For a nest, `parent_id`, `parent_grid_ratio`, `i_parent_start`, and `j_parent_start` set the spacing and placement relative to its parent. Cases 1 and 2 use successive ratios of 3, giving 30, 10, and approximately 3.33 km spacing.
- The emission tool builds the grid directly from `&share` and `&geogrid`. If WPS output is available, pass `--geo-em-dir` to check mass-grid coordinates against the `geo_em.d0*.nc` files. For a WPS run, configure `geog_data_path`, the meteorological inputs, and the appropriate Vtable for your environment.

Run the [grid inspection command](#检查-wps-网格--inspect-the-wps-grid) to confirm the parsed UTC dates, spacing, and mass-grid dimensions before generating emissions. Pass the same file to `--wps` in the generation command.

### Checking output and using it in WRF-Chem

Each run writes a `conservation.json` report. Compare `source_overlap` with `mapped` to check spatial remapping for each UTC month, domain, inventory, and sector. The Python command below displays timestamps, grid dimensions, vertical layers, and NO₂ units for one emission file.

For cases 1 and 2, place the matching `namelist.input` and generated `wrfchemi*` files in the WRF run directory, preserving their filenames. Case 3 demonstrates emission preprocessing. To run it in WRF, adapt the daily template to match the dates, dimensions, grid spacing, and other per-domain options for the single-domain WPS and meteorological inputs. WRF reads hourly emissions via `auxinput5`. Daily mode uses `io_style_emissions = 2` and representative-day mode uses `1`. The default is 7 emission layers. Set `kemit` to match any change to `--levels`. Before running `real.exe`, check `num_metgrid_levels`, `num_metgrid_soil_levels`, and `num_land_cat` against the actual meteorological inputs.

## 案例命令 / Example commands

### 检查 WPS 网格 / Inspect the WPS grid

```bash
python - <<'PY'
from wrf_emissions.grid import as_list, read_domains

namelist, domains = read_domains("examples/namelist.wps")
dates = namelist["share"]
starts = as_list(dates["start_date"])
ends = as_list(dates["end_date"])
for domain, start, end in zip(domains, starts, ends):
    print(f"d{domain.number:02}: {domain.nx} × {domain.ny}, {domain.dx / 1000:.3f} km")
    print(f"  {start} to {end} UTC")
PY
```

### 1. 三层嵌套逐日 / Three nests, daily

```bash
wrf-emissions --wps examples/namelist.wps \
  --meic data/meic/meic_v2p0.zip \
  --htap-dir data/htap --htap-year 2018 \
  --htap-voc-workbook data/htap/NMVOC_speciation_HTAP_v3.xls \
  --mode daily --output results/daily
```

### 2. 三层嵌套代表日 / Three nests, representative day

```bash
wrf-emissions --wps examples/namelist.wps \
  --meic data/meic/meic_v2p0.zip \
  --htap-dir data/htap --htap-year 2018 \
  --htap-voc-workbook data/htap/NMVOC_speciation_HTAP_v3.xls \
  --mode monthly --month 2023-01 --output results/monthly
```

### 3. 单域跨月 / Single domain across a month boundary

```bash
wrf-emissions --wps examples/meic_only/namelist.wps \
  --meic data/meic/meic_v2p0.zip --meic-sectors total \
  --mode daily --output results/meic-only
```

### 查看 NetCDF / Inspect a NetCDF file

```bash
python - <<'PY'
from netCDF4 import Dataset, chartostring

with Dataset("results/meic-only/wrfchemi_d01_2023-01-31_00:00:00") as dataset:
    no2 = dataset["E_NO2"]
    print(chartostring(dataset["Times"][:]))
    print(dict(zip(no2.dimensions, no2.shape)))
    print(no2.units)
PY
```

[分配方法 / Methodology](../docs/methodology.md) · [验证与局限 / Validation and limitations](../docs/validation.md) · [边境 NOₓ 地图 / Border NOₓ maps](border_audit/border-nox-maps.png)
