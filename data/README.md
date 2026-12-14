# 输入数据 / Input data

[中文](#中文) · [English](#english) · [项目首页 / Project README](../README.md)

## 中文

| 目录 | 内容 | 必需 |
| --- | --- | --- |
| [`meic/`](meic/README.md) | MEIC 月格点清单 ZIP，含 RADM2 组分 | 是 |
| [`htap/`](htap/README.md) | HTAP_v3 月格点清单及 JRC 的 NMVOC 分解谱 | 需要 HTAP 补充排放时 |

目录内的 README 给出数据来源、下载和放置步骤。清单文件保存在本地，由 Git 忽略。已有共享存储时，用命令行参数指定实际路径即可，无需复制数据。生成的 `wrfchemi*` 和守恒报告写到 `--output` 指定的目录，案例统一使用仓库根目录下的 `results/`。

## English

| Directory | Contents | Required |
| --- | --- | --- |
| [`meic/`](meic/README.md) | MEIC monthly gridded ZIP with RADM2 species | Yes |
| [`htap/`](htap/README.md) | HTAP_v3 monthly gridded inventory and JRC NMVOC speciation workbook | When supplementing emissions with HTAP |

The directory READMEs cover sources, downloads, and file placement. Inventory files stay local and Git ignores them. For data on shared storage, point the CLI at the existing files. The tool writes `wrfchemi*` and a conservation report to the directory passed to `--output`. The examples use `results/` at the repository root.
