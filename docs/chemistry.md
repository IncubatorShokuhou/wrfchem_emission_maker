# 化学机制与排放配置 / Chemistry and emission options

[中文](#中文) · [English](#english) · [项目首页](../README.md)

## 中文

输出 `wrfchemi` 中的人为源物种按 RADM2 气相化学与 MADE/SORGAM 气溶胶命名，对应 WRF-Chem 4.7.1。MEIC 须使用已按 RADM2 分解的 VOC 产品；CBIV、CB05、SAPRC99、SAPRC07 的 ZIP 成员名与本程序不一致，无法直接读取。

### namelist 与 `chem_opt`

人为排放入口建议固定为：

- `emiss_opt = 3`（RADM2 / MADE-SORGAM 排放变量表，含 `E_PM_10`）
- `emiss_inpt_opt = 1`（按 RADM2/SORGAM 格式读入；对 CBMZ，模式在读入后再做 Carbon Bond 归并及 MOSAIC 粒径分配）

| 化学方案 | `chem_opt` | 生成排放时的补充要求 |
| --- | --- | --- |
| RADM2 + MADE/SORGAM | `2` | `--no2-fraction` 默认 `0.1` |
| RADM2 + MADE/SORGAM（含水） | `11`、`41` | 同上 |
| 仅 RADM2 气相 | `1` | 气溶胶排放字段不被使用 |
| CBMZ + MADE/SORGAM | `30`；含水为 `35` | `--no2-fraction 0` |
| CBMZ + MOSAIC（4 / 8 档） | `7` / `8` | `--no2-fraction 0` |
| CBMZ + MOSAIC（含水） | `9` / `10` | `--no2-fraction 0` |
| CBMZ + MOSAIC，含 DMS | `31`–`34` | 人为源同上；DMS 不由本文件提供，使用 WRF 的 `dmsemis_opt` |
| 仅 CBMZ 气相 | `6`；含 DMS 为 `5` | `--no2-fraction 0` |

`kemit` 与生成时的 `--levels` 一致，默认均为 7。逐日文件取 `io_style_emissions = 2`，代表日文件取 `1`。WRF 经 `auxinput5` 读入。

MOZART、SAPRC、CB05、GOCART 使用其他排放变量名，本文件不适用于这些 `chem_opt`。

### RADM2 清单用于 CBMZ / MOSAIC

WRF-Chem Emissions Guide 指出：人为排放可按 RADM2 格式准备；选用 Carbon Bond 类机制时，模式默认将气体再分配到相应机制，并将 SORGAM 模态排放分配到 MOSAIC 的 4 或 8 个粒径档，除非 `emiss_inpt_opt` 另有指定。对本程序生成的文件，应使用 `emiss_inpt_opt = 1`。

在 WRF 4.7.1 的 `cbmz_addemiss_anthro` 中，当 `emiss_inpt_opt` 为 1（或 102）时，链烷烃 `PAR`（摩尔）由下式合成：

`PAR = 0.4×ALD + 2.9×HC3 + 4.8×HC5 + 7.9×HC8 + 0.9×KET + 2.8×OLI + 1.8×OLT + 1.0×ORA2`

`ETH`、`OL2`、`OLT`、`OLI`、`TOL`、`XYL`、`HCHO`、`ALD`、`KET`、`CSL`、`ORA2`、`SO2`、`NO`、`CO`、`NH3` 按同名变量加入。该分支不加入 `E_NO2`，因此 CBMZ 算例应将 NOx 全部写入 `E_NO`（`--no2-fraction 0`）。同版本该子程序亦不加入 `E_ISO`：文件中的人为异戊二烯不会进入 CBMZ 气相；生物源异戊二烯仍由 MEGAN 等方案提供。

`emiss_opt = 4` 与 `emiss_inpt_opt = 101` 对应另一类已按 CBMZ/MOSAIC（PNNL）格式填写的排放文件：其中 `E_HC5` 表示 `PAR`，粗粒子使用 `E_ECC`、`E_ORGC` 等，且不按 SORGAM 的 I 模态权重分配。`Registry/registry.chem` 将 101 注释为 CBMZ/MOSAIC 的 PNNL 格式；WRF 4.7.1 源码在该选项下走“文件已是 CBMZ 格式”的分支。User Guide 将 101 表述为“读入后再把 RADM2 排放改写成 CBMZ/MOSAIC”，与 Registry 注释及源码不符。本程序输出的 RADM2/SORGAM 文件不应与 `emiss_opt = 4` 或 `emiss_inpt_opt = 101` 联用。

### 输出物种

气体（mol km⁻² h⁻¹）：`E_SO2`、`E_NO`、`E_NO2`、`E_CO`、`E_NH3`，以及 `E_CH4`、`E_ETH`、`E_HC3`、`E_HC5`、`E_HC8`、`E_OL2`、`E_OLT`、`E_OLI`、`E_TOL`、`E_XYL`、`E_HCHO`、`E_ALD`、`E_KET`、`E_ISO`、`E_CSL`、`E_ORA2`。NOx 由 NO₂ 当量质量换算为摩尔；RADM2 路径默认 90% 记入 NO、10% 记入 NO₂，CBMZ 路径见上。

颗粒物（NetCDF 单位属性为 `ug/m3 m/s`，即 µg m⁻² s⁻¹）：`E_ECI`、`E_ECJ`、`E_ORGI`、`E_ORGJ`、`E_PM25I`、`E_PM25J`、`E_PM_10`。BC 记入 EC；OC 按质量系数 1.0 记入有机气溶胶；PM₂.₅ 扣除 BC 与 OC 后记入 PM25；PM₁₀ 扣除 PM₂.₅ 后记入 PM_10；细模态 I/J 按 20%/80% 分配。`chem_opt` 为 `7`–`10` 或 `31`–`34` 时，由 WRF 再分配到 MOSAIC 粒径档。

清单未单独给出的一次硫酸盐、一次硝酸盐、海盐、氯及部分有机组分等字段写为零。归并假设见 [分配方法](methodology.md)。

## English

Anthropogenic species in the `wrfchemi` files follow RADM2 gas-phase chemistry and MADE/SORGAM aerosols for WRF-Chem 4.7.1. MEIC must be the RADM2-speciated VOC product. ZIP members from CBIV, CB05, SAPRC99, or SAPRC07 do not match the filenames this program reads.

### Namelist and `chem_opt`

Use:

- `emiss_opt = 3` (RADM2 / MADE-SORGAM emission table, including `E_PM_10`)
- `emiss_inpt_opt = 1` (read as RADM2/SORGAM; for CBMZ, WRF then repartitions gases onto carbon-bond species and bins SORGAM modes into MOSAIC)

| Mechanism | `chem_opt` | Extra requirement at generation |
| --- | --- | --- |
| RADM2 + MADE/SORGAM | `2` | default `--no2-fraction 0.1` |
| RADM2 + MADE/SORGAM with aqueous chemistry | `11`, `41` | same |
| RADM2 gas phase only | `1` | aerosol emission fields unused |
| CBMZ + MADE/SORGAM | `30`; aqueous `35` | `--no2-fraction 0` |
| CBMZ + MOSAIC (4 / 8 bins) | `7` / `8` | `--no2-fraction 0` |
| CBMZ + MOSAIC with aqueous chemistry | `9` / `10` | `--no2-fraction 0` |
| CBMZ + MOSAIC with DMS | `31`–`34` | same anthropogenic settings; DMS is not in this file—use WRF `dmsemis_opt` |
| CBMZ gas phase only | `6`; with DMS `5` | `--no2-fraction 0` |

`kemit` must equal `--levels` (default 7). Use `io_style_emissions = 2` for daily files and `1` for representative-day files. WRF reads the files through `auxinput5`.

MOZART, SAPRC, CB05, and GOCART use other emission variable names; these files do not support those `chem_opt` values.

### Using a RADM2 inventory with CBMZ / MOSAIC

The WRF-Chem Emissions Guide states that anthropogenic emissions may be prepared in RADM2 form. For carbon-bond mechanisms, the model repartitions emitted gases and maps SORGAM modal emissions onto MOSAIC’s 4 or 8 size bins unless `emiss_inpt_opt` specifies otherwise. For files from this program, use `emiss_inpt_opt = 1`.

In WRF 4.7.1 `cbmz_addemiss_anthro`, when `emiss_inpt_opt` is 1 (or 102), paraffin `PAR` (moles) is formed as:

`PAR = 0.4×ALD + 2.9×HC3 + 4.8×HC5 + 7.9×HC8 + 0.9×KET + 2.8×OLI + 1.8×OLT + 1.0×ORA2`

`ETH`, `OL2`, `OLT`, `OLI`, `TOL`, `XYL`, `HCHO`, `ALD`, `KET`, `CSL`, `ORA2`, `SO2`, `NO`, `CO`, and `NH3` are added under the same names. That branch does not add `E_NO2`, so CBMZ cases must place all NOx moles in `E_NO` (`--no2-fraction 0`). The same subroutine also does not add `E_ISO`: anthropogenic isoprene in the file does not enter CBMZ; biogenic isoprene remains the responsibility of MEGAN or an equivalent scheme.

`emiss_opt = 4` with `emiss_inpt_opt = 101` is for a different inventory already filled in CBMZ/MOSAIC (PNNL) form, where `E_HC5` means `PAR` and coarse particles use `E_ECC`, `E_ORGC`, and related fields without SORGAM I-mode weights. `Registry/registry.chem` documents 101 as the PNNL CBMZ/MOSAIC format; WRF 4.7.1 takes the already-filled CBMZ branch for that option. The User Guide wording that 101 adapts RADM2 emissions to CBMZ/MOSAIC after reading conflicts with the Registry comments and the source. Do not pair this program’s RADM2/SORGAM output with `emiss_opt = 4` or `emiss_inpt_opt = 101`.

### Species written

Gases (mol km⁻² h⁻¹): `E_SO2`, `E_NO`, `E_NO2`, `E_CO`, `E_NH3`, and `E_CH4`, `E_ETH`, `E_HC3`, `E_HC5`, `E_HC8`, `E_OL2`, `E_OLT`, `E_OLI`, `E_TOL`, `E_XYL`, `E_HCHO`, `E_ALD`, `E_KET`, `E_ISO`, `E_CSL`, `E_ORA2`. NOx mass is converted from NO₂ equivalents; the RADM2 path defaults to 90% NO and 10% NO₂, while the CBMZ path follows the paragraph above.

Particles (NetCDF units attribute `ug/m3 m/s`, i.e. µg m⁻² s⁻¹): `E_ECI`, `E_ECJ`, `E_ORGI`, `E_ORGJ`, `E_PM25I`, `E_PM25J`, `E_PM_10`. BC is assigned to EC; OC to organic aerosol with mass factor 1.0; PM₂.₅ minus BC and OC to PM25; PM₁₀ minus PM₂.₅ to PM_10; fine modes I/J split 20%/80%. For `chem_opt` `7`–`10` and `31`–`34`, WRF then bins these fields into MOSAIC.

Primary sulfate, primary nitrate, sea salt, chloride, and related organic fields without inventory input are written as zero. Conversion assumptions are in [Methodology](methodology.md).
