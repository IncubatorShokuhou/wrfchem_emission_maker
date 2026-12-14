# MEIC 月排放清单 / MEIC monthly inventory

[中文](#中文) · [English](#english) · [输入数据 / Input data](../README.md)

## 中文

1. 进入 MEIC 的数据下载页，获取中国月排放的 **GRIDMAP 网格产品**，选择模拟所需年月，并获取常规污染物和已按 **RADM2** 分解的 VOC。需要申请权限时，按平台指引办理。复现本项目案例需要 **2023 年**的 MEIC v2.0 全国合计数据。若平台上找不到对应产品，请向 MEIC 数据提供方确认获取方式。使用时遵循平台的数据条款。 [MEIC 下载页](http://meicmodel.org.cn/?page_id=560)
2. 将 ZIP 放入本目录。案例按 `data/meic/meic_v2p0.zip` 查找，实际文件名也可由 `--meic` 指定。如果按月或按组分分别下载，将原始的 NetCDF 文件合在一个 ZIP，保留成员文件名。程序直接读取 ZIP 中的原生 GMT NetCDF，成员可位于子目录中。
3. 检查每个所需月份和行业的 ZIP 成员。全国合计使用 `total`，例如 `2023_01_total_SO2.nc`、`2023_01_total_PM25.nc`、`2023_01_total_RADM2_ETH.nc`。按行业运行时，需要农业 `agriculture`、工业 `industry`、电力 `power`、居民 `residential` 和交通 `transportation` 的完整数据。保留原生网格及缺测值定义，以供程序建立 MEIC 覆盖掩膜。

每月每行业需要以下 24 个字段。可用下方命令从仓库根目录检查案例 ZIP。

## English

1. Obtain the Chinese monthly **GRIDMAP** product from the MEIC download page for the required months and years. Select the conventional pollutants and VOCs speciated for **RADM2**. Follow the portal's access instructions if permission is required. The examples use **2023** national-total data from MEIC v2.0. Contact the MEIC data provider if the matching product is unavailable in the portal. Follow the provider’s terms when using the inventory. [MEIC download page](http://meicmodel.org.cn/?page_id=541&lang=en)
2. Place the ZIP in this directory. The examples use `data/meic/meic_v2p0.zip`. Use `--meic` to point to any other filename or location. If downloads are split by month or species, collect the original NetCDF files into one ZIP and preserve their member filenames. The tool reads the native GMT NetCDF members directly, including members in subdirectories.
3. Check ZIP members for every required month and sector. The national total uses `total`, as in `2023_01_total_SO2.nc`, `2023_01_total_PM25.nc`, and `2023_01_total_RADM2_ETH.nc`. For sector-resolved runs, supply complete data for `agriculture`, `industry`, `power`, `residential`, and `transportation`. Preserve the native grid and its missing-value definition so the tool can build the MEIC coverage mask.

Each month and sector needs the 24 fields below. Run the command from the repository root to inspect the example ZIP.

| 文件名后缀 / Filename suffix | 字段 / Fields |
| --- | --- |
| `<species>.nc` | `SO2`, `NOx`, `CO`, `NH3`, `PM10`, `PM25`, `BC`, `OC` |
| `RADM2_<species>.nc` | `CH4`, `ETH`, `HC3`, `HC5`, `HC8`, `OL2`, `OLT`, `OLI`, `TOL`, `XYL`, `HCHO`, `ALD`, `KET`, `ISO`, `CSL`, `ORA2` |

```bash
python -m zipfile -l data/meic/meic_v2p0.zip
```
