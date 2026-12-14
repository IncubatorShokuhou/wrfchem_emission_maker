# HTAP_v3 月排放清单 / HTAP_v3 monthly inventory

[中文](#中文) · [English](#english) · [输入数据 / Input data](../README.md)

## 中文

**自动下载。** 在仓库根目录运行下方脚本，需要 Bash 和 curl。默认下载 2018 年、0.5° 数据，另一个年份可作为第一个参数传入，范围为 2000–2018。脚本将 ZIP 和分解谱保存到本目录，并复用已有的非空文件。三层案例以 2018 年 1 月的 HTAP 作为 2023 年 1 月的境外排放代理。

**手动下载。** 在 JRC 数据页展开 **Annual and monthly gridmaps (2000-2018)**，在同一分辨率下为所选年份下载九个污染物的 **Monthly emissions (Mg/month)**。案例复现使用 0.5°。同时从 **NMVOC speciation profiles** 下载 `NMVOC_speciation_HTAP_v3.xls`。程序需要逐月、逐格的排放量，单位为吨每月，下载时注意与年度格点数据、国家统计表和通量产品区分。使用数据时请遵循 JRC 的数据条款并引用原论文。[JRC 数据页](https://edgar.jrc.ec.europa.eu/dataset_htap_v3) · [HTAP_v3 论文](https://doi.org/10.5194/essd-15-2667-2023)

将文件按下方示例放在同一个目录，传给 `--htap-dir`，再通过 `--htap-year` 和 `--htap-voc-workbook` 指定年份和工作簿。每种污染物可保留原 ZIP（内含一个 NetCDF），也可直接放同名的 `.nc`。如果两个文件都存在，程序优先读取 NetCDF。

案例的九个 ZIP 合计约 283 MiB。直接读取 ZIP 时，运行期间会在系统临时目录中解包，约需 1.6 GiB 临时空间。可用 `TMPDIR` 指向空间充足的目录。

## English

**Scripted download.** Run the command below from the repository root with Bash and curl. By default it downloads the 2018 data at 0.5°. Pass a year from 2000 to 2018 as the first argument to select another year. The script saves the ZIPs and speciation workbook in this directory and reuses existing nonempty files. The nested examples use January 2018 HTAP as a proxy for emissions outside MEIC coverage in January 2023.

**Manual download.** Expand **Annual and monthly gridmaps (2000-2018)** on the JRC data page. Select a single resolution and get **Monthly emissions (Mg/month)** for all nine pollutants for the chosen year. Use 0.5° to reproduce the examples. In **NMVOC speciation profiles**, download `NMVOC_speciation_HTAP_v3.xls`. The reader expects monthly emissions in tonnes per grid cell, so distinguish this product from annual grids, country totals, and flux grids. Follow the JRC data terms and cite the original paper. [JRC dataset](https://edgar.jrc.ec.europa.eu/dataset_htap_v3) · [HTAP_v3 paper](https://doi.org/10.5194/essd-15-2667-2023)

Put the files in one directory as shown below and pass that directory to `--htap-dir`. Also specify the inventory year with `--htap-year` and the workbook path with `--htap-voc-workbook`. For each pollutant, keep the ZIP containing one NetCDF member or place the extracted `.nc` with the same basename directly in the directory. The reader prefers the NetCDF when both exist.

The nine example ZIPs total about 283 MiB. When reading the ZIPs, the tool extracts them to the system temporary directory and uses about 1.6 GiB of temporary space. Set `TMPDIR` to a directory with enough space if needed.

```bash
bash scripts/download_htap.sh 2018
```

```text
data/htap/
  edgar_HTAPv3_2018_BC.zip
  edgar_HTAPv3_2018_CO.zip
  edgar_HTAPv3_2018_NH3.zip
  edgar_HTAPv3_2018_NMVOC.zip
  edgar_HTAPv3_2018_NOx.zip
  edgar_HTAPv3_2018_OC.zip
  edgar_HTAPv3_2018_PM10.zip
  edgar_HTAPv3_2018_PM2.5.zip
  edgar_HTAPv3_2018_SO2.zip
  NMVOC_speciation_HTAP_v3.xls
```
