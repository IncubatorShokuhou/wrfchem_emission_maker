# 化学机制怎么配 / Chemistry options

[中文](#中文) · [English](#english) · [项目首页 / Project README](../README.md)

## 中文

这份工具写出的 `wrfchemi`，物种名字按 **RADM2 气体 + MADE/SORGAM 颗粒物** 来。MEIC 下载页的 VOC 机制选 **RADM2**。别选 CBIV、CB05、SAPRC，那些文件名对不上，程序读不了。

### 常用搭配

`namelist.input` 里固定这两项：

- `emiss_opt = 3`
- `emiss_inpt_opt = 1`

然后按你要跑的化学方案选 `chem_opt`：

| 你想跑什么 | `chem_opt` | 生成排放时注意 |
| --- | --- | --- |
| RADM2 + MADE/SORGAM（默认案例） | `2` | `--no2-fraction` 用默认 `0.1` 就行 |
| 上面再加水相 | `11`、`41` | 同上 |
| 只要 RADM2 气体 | `1` | 颗粒物字段用不上 |
| CBMZ + MADE/SORGAM | `30`、`35`（含水） | 加 `--no2-fraction 0` |
| CBMZ + MOSAIC（4 档 / 8 档） | `7` / `8` | 加 `--no2-fraction 0` |
| 上面再加水相 | `9` / `10` | 同上 |
| CBMZ + MOSAIC，带 DMS | `31`–`34` | 人为排放同上；DMS 不靠这份文件，用 WRF 的 `dmsemis_opt` |
| 只要 CBMZ 气体 | `6`（带 DMS 用 `5`） | 加 `--no2-fraction 0` |

其他还要设：

- `kemit` 和生成时的 `--levels` 一致，默认都是 `7`
- 逐日排放：`io_style_emissions = 2`
- 代表日排放：`io_style_emissions = 1`

WRF 通过 `auxinput5` 读这些文件。

### 为什么 CBMZ 也能用 RADM2 清单

官方 Emissions Guide 的意思是：排放文件可以先按 RADM2 写好；跑 CBMZ 时，模式自己把气体拆到 Carbon Bond，并把 SORGAM 的模态拆进 MOSAIC 粒径档。前提是 `emiss_inpt_opt = 1`。

具体拆法在 WRF 4.7.1 的 `cbmz_addemiss_anthro` 里。链烷烃 `PAR` 是这样拼的（单位摩尔）：

`PAR = 0.4×ALD + 2.9×HC3 + 4.8×HC5 + 7.9×HC8 + 0.9×KET + 2.8×OLI + 1.8×OLT + 1.0×ORA2`

`ETH`、`OL2`、`OLT`、`OLI`、`TOL`、`XYL`、`HCHO`、`ALD`、`KET`、`CSL`、`ORA2`、`SO2`、`NO`、`CO`、`NH3` 按同名加进去。

这条路径有两个坑：

1. **不读 `E_NO2`。** 所以跑 CBMZ 时要把 NOx 全写进 `E_NO`，也就是 `--no2-fraction 0`。
2. **WRF 4.7.1 也不把 `E_ISO` 加进 CBMZ。** 文件里可以有人为异戊二烯，但进不了机制；生物源异戊二烯用 MEGAN。

### 别用 `emiss_opt = 4` / `emiss_inpt_opt = 101`

那是另一类已经按 CBMZ/MOSAIC（PNNL）填好的排放文件：`E_HC5` 直接当 `PAR`，粗粒子用 `E_ECC`、`E_ORGC`。

User Guide 把 `101` 写成“读入后再把 RADM2 转成 CBMZ”，这和 `Registry/registry.chem` 注释、以及 WRF 4.7.1 源码不一致。源码里 `101` 走的是“文件已经是 CBMZ 格式”的分支。把现在这份 RADM2 文件配成 `4`/`101`，链烷烃和粗粒子都会错。

### 文件里有什么

气体（mol km⁻² h⁻¹）：`E_SO2`、`E_NO`、`E_NO2`、`E_CO`、`E_NH3`，以及 `E_CH4`、`E_ETH`、`E_HC3`、`E_HC5`、`E_HC8`、`E_OL2`、`E_OLT`、`E_OLI`、`E_TOL`、`E_XYL`、`E_HCHO`、`E_ALD`、`E_KET`、`E_ISO`、`E_CSL`、`E_ORA2`。

颗粒物（NetCDF 单位属性写成 `ug/m3 m/s`，也就是 µg m⁻² s⁻¹）：`E_ECI`、`E_ECJ`、`E_ORGI`、`E_ORGJ`、`E_PM25I`、`E_PM25J`、`E_PM_10`。BC→EC，OC→有机气溶胶（质量系数 1.0），PM₂.₅ 减掉 BC/OC 后进 PM25，PM₁₀ 减掉 PM₂.₅ 后进 PM_10，细模态 I/J 按 20%/80% 拆。

清单没有单独给出的字段（一次硫酸盐、硝酸盐、海盐、氯、部分有机组分等）写零。物种转换的假设见 [分配方法](methodology.md)。

MOZART、SAPRC、CB05、GOCART 用另一套排放变量名，这份文件不给它们用。

## English

The `wrfchemi` files use **RADM2 gas names and MADE/SORGAM particle names**. On the MEIC download page, pick **RADM2** for VOC speciation. Do not pick CBIV, CB05, or SAPRC; those member names do not match what this tool reads.

### Usual namelist settings

Keep these two fixed:

- `emiss_opt = 3`
- `emiss_inpt_opt = 1`

Then choose `chem_opt`:

| What you want | `chem_opt` | When generating emissions |
| --- | --- | --- |
| RADM2 + MADE/SORGAM (example default) | `2` | leave `--no2-fraction` at `0.1` |
| Same with aqueous chemistry | `11`, `41` | same |
| RADM2 gas only | `1` | particle fields unused |
| CBMZ + MADE/SORGAM | `30`, `35` (aqueous) | pass `--no2-fraction 0` |
| CBMZ + MOSAIC (4 / 8 bins) | `7` / `8` | pass `--no2-fraction 0` |
| Same with aqueous chemistry | `9` / `10` | same |
| CBMZ + MOSAIC with DMS | `31`–`34` | same anthropogenic settings; DMS is not in this file—use WRF `dmsemis_opt` |
| CBMZ gas only | `6` (`5` with DMS) | pass `--no2-fraction 0` |

Also set:

- `kemit` equal to `--levels` (default `7`)
- daily files: `io_style_emissions = 2`
- representative-day files: `io_style_emissions = 1`

WRF reads the files through `auxinput5`.

### Why a RADM2 inventory works for CBMZ

The Emissions Guide says you can prepare emissions in RADM2 form. For CBMZ, WRF repartitions the gases onto carbon-bond species and bins SORGAM modes into MOSAIC. That path needs `emiss_inpt_opt = 1`.

In WRF 4.7.1, `cbmz_addemiss_anthro` builds paraffin as:

`PAR = 0.4×ALD + 2.9×HC3 + 4.8×HC5 + 7.9×HC8 + 0.9×KET + 2.8×OLI + 1.8×OLT + 1.0×ORA2`

`ETH`, `OL2`, `OLT`, `OLI`, `TOL`, `XYL`, `HCHO`, `ALD`, `KET`, `CSL`, `ORA2`, `SO2`, `NO`, `CO`, and `NH3` pass through under the same names.

Two traps on that path:

1. **`E_NO2` is not added.** Put all NOx into `E_NO` with `--no2-fraction 0`.
2. **WRF 4.7.1 also does not add `E_ISO` into CBMZ.** Anthropogenic isoprene in the file does not enter the mechanism; use MEGAN for biogenic isoprene.

### Do not use `emiss_opt = 4` / `emiss_inpt_opt = 101` with this file

Those settings are for a different file that is already filled as CBMZ/MOSAIC (PNNL): `E_HC5` means `PAR`, and coarse particles use `E_ECC` / `E_ORGC`.

The User Guide text for `101` says WRF adapts RADM2 emissions to CBMZ after reading. That conflicts with `Registry/registry.chem` and the WRF 4.7.1 source, where `101` takes the already-filled CBMZ branch. Pairing this RADM2 file with `4`/`101` breaks paraffin and coarse-particle mapping.

### What is in the file

Gases (mol km⁻² h⁻¹): `E_SO2`, `E_NO`, `E_NO2`, `E_CO`, `E_NH3`, plus `E_CH4`, `E_ETH`, `E_HC3`, `E_HC5`, `E_HC8`, `E_OL2`, `E_OLT`, `E_OLI`, `E_TOL`, `E_XYL`, `E_HCHO`, `E_ALD`, `E_KET`, `E_ISO`, `E_CSL`, `E_ORA2`.

Particles (NetCDF units attribute `ug/m3 m/s`, i.e. µg m⁻² s⁻¹): `E_ECI`, `E_ECJ`, `E_ORGI`, `E_ORGJ`, `E_PM25I`, `E_PM25J`, `E_PM_10`. BC → EC, OC → organic aerosol (mass factor 1.0), PM₂.₅ minus BC/OC → PM25, PM₁₀ minus PM₂.₅ → PM_10, fine modes I/J split 20%/80%.

Fields the inventories do not supply (primary sulfate/nitrate, sea salt, chloride, some organics) are written as zero. Conversion assumptions are in the [methodology](methodology.md).

MOZART, SAPRC, CB05, and GOCART need other emission variable names. This file does not feed those options.
