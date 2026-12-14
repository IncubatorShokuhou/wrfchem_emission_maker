# 验证与局限 / Validation and limitations

[中文](#中文) · [English](#english) · [项目首页](../README.md) · [化学机制怎么配](chemistry.md)

## 中文

示例已用 WPS 4.6.0 投影代码逐点核对质量网格，并按 WRF-Chem 4.7.1 的 Registry 检查了 45 个排放字段。三层域的逐日序列均有 73 个连续整点，月循环的两个半日文件合计 24 帧。月代表日文件回读积分后，月总量的最大相对误差约 1.5 × 10⁻⁸。用实际气象初始及边界场启动 WRF-Chem 仍需在模拟环境中验证。

逐日模式在 UTC 月边界直接切换清单。测试中 d01 从 1 月 31 日 23 UTC 到 2 月 1 日 00 UTC 的全域 NOₓ 排放增加约 14.1%。月循环模式逐天复用同一月的 24 帧。沿 MEIC 掩膜交界，d01 月代表日的相邻格 PM₂.₅ 平均通量差除以较大值的中位数约 60%，其余相邻格约 22%。

HTAP_v3 提供九类污染物。当前 RADM2 映射在 d01 有 26 个非零 HTAP 排放字段。该域约 15.8% 的 HTAP NMVOC 质量属于未归并的 GEIA 类别，三层域的比例约为 15.8%–22.1%。一次硫酸盐、硝酸盐及含氯颗粒没有单列清单，航空没有垂直分配。示例关闭了生物源、独立火点、海盐和沙尘，化学初始场和侧边界场需另行配置。 [HTAP_v3 清单及 GEIA 谱](https://edgar.jrc.ec.europa.eu/dataset_htap_v3)

### 陆地国界抽查

另在中朝、中蒙和中越边境设置了三个 10 km 测试域，叠加 Natural Earth 陆地国界。真实国界到 MEIC 掩膜边缘的距离中位数分别为 16.8、11.0 和 17.9 km。测试中最大距离约 42 km。国界附近的排放总量守恒仍可能伴随明显的局地梯度。

[NOₓ 排放与边界地图](../examples/border_audit/border-nox-maps.png) · [相邻格通量跳变对比](../examples/border_audit/border-flux-jumps.png) · [Natural Earth 陆地国界](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-boundary-lines/)

## English

The example mass grid was checked point by point against WPS 4.6.0 projection code. The 45 emission fields were checked against the WRF-Chem 4.7.1 Registry. Each of the three domains has 73 consecutive hourly records in daily mode and 24 records across the two half-day files in representative-day mode. Reading the representative-day files back and integrating to monthly totals gave a maximum relative difference of about 1.5 × 10⁻⁸. WRF-Chem startup with actual meteorological initial and boundary fields still needs verification in the simulation environment.

Daily mode switches inventories at the UTC month boundary. In one test, domain d01 total NOₓ emissions increased about 14.1% from January 31 at 23 UTC to February 1 at 00 UTC. Representative-day mode repeats the same month's 24 records each day. For d01's representative day, the median difference between adjacent cells in mean PM₂.₅ flux, normalized by the higher flux in each pair, was about 60% along the MEIC mask edge and about 22% elsewhere.

HTAP_v3 supplies nine pollutants. The current RADM2 mapping produces 26 nonzero HTAP emission fields on d01. About 15.8% of HTAP NMVOC mass on d01 belongs to GEIA categories outside the current mapping, with about 15.8%–22.1% across the three domains. The inventories omit separate values for primary sulfate, nitrate, and particulate chloride. Aviation emissions are omitted. The example namelists disable biogenic emissions, open fires, sea salt, and dust. Set up chemical initial and lateral boundary conditions separately. [HTAP_v3 inventory and GEIA profiles](https://edgar.jrc.ec.europa.eu/dataset_htap_v3)

### Land border checks

Three 10 km test domains were placed along the China–North Korea, China–Mongolia, and China–Vietnam borders and compared with Natural Earth land boundaries. Median distances from the mapped national borders to the edges of the MEIC masks were 16.8, 11.0, and 17.9 km, respectively. The largest observed distance was about 42 km. A conservative remapping can still produce steep local gradients near borders.

[NOₓ and boundary maps](../examples/border_audit/border-nox-maps.png) · [Adjacent-cell flux differences](../examples/border_audit/border-flux-jumps.png) · [Natural Earth land boundaries](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-boundary-lines/)
