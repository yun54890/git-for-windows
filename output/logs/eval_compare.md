# 检索对照（Hit@5）

- 生成时间：2026-12-24 20:10:15
- 语料快照：1574 块（collection `git_corpus`，chunk_size=1000，chunk_overlap=180）
- 嵌入模型：`models\bge-small-zh-v1.5`；top_k=5，候选池=45
- 计时口径：每题只计一次检索耗时（ms），模型/索引预热 203.1 ms 不计入

## 策略汇总

| 策略 | 说明 | Hit@5 | Hit@5 率 | 全证据覆盖 | 平均耗时 ms | 最大耗时 ms |
|---|---|---|---|---|---|---|
| baseline | 原问向量检索（top5，不按 kind 过滤、不去重） | 8/14 | 57.1% | 7/14 | 25.2 | 32.3 |
| improved | 改进策略（按题面 kind 过滤 + 候选 45 + 按 record_id 去重） | 11/14 | 78.6% | 10/14 | 36.6 | 51.7 |
| kind_only | 原问 + 按题面 kind 过滤（top5，不扩池、不去重） | 10/14 | 71.4% | 9/14 | 30.6 | 43.2 |
| dedupe_only | 原问 + 候选 45 + 按 record_id 去重 | 9/14 | 64.3% | 8/14 | 30.2 | 39.3 |

## 逐题对照：baseline（原问向量检索） vs improved（当前线上策略）

| 题号 | kind | 基线 | 改进 | 变化 | 基线 top5（record_id(distance)） | 改进 top5（record_id(distance)） | 基线 ms | 改进 ms |
|---|---|---|---|---|---|---|---|---|
| G01 | manual | HIT | HIT | 保持命中 | manual:08.1(0.272)、manual:08.1(0.3262)、manual:03.6(0.3464)、manual:07.1(0.3504)、manual:07.5(0.3555) | manual:08.1(0.272)、manual:03.6(0.3464)、manual:07.1(0.3504)、manual:07.5(0.3555)、manual:05.2(0.3564) | 28.4 | 38.9 |
| G02 | manual | HIT | HIT | 保持命中 | issue:5130(0.3353)、issue:5867(0.3386)、issue:5867(0.3485)、manual:08.1(0.3669)、manual:08.1(0.3902) | manual:08.1(0.3669)、manual:07.5(0.4042)、manual:02.2(0.4258)、manual:07.8(0.4389)、manual:09.1(0.4395) | 24.7 | 36.1 |
| G03 | manual | MISS | HIT | miss→hit | manual:02.2(0.2062)、manual:02.2(0.2141)、manual:07.2(0.2146)、manual:07.2(0.22)、manual:02.2(0.2361) | manual:02.2(0.2062)、manual:07.2(0.2146)、manual:02.4(0.2455)、manual:A3-5(0.2668)、manual:07.7(0.2672) | 26.7 | 32.7 |
| G04 | manual | HIT | HIT | 保持命中 | manual:07.7(0.2155)、manual:07.7(0.2155)、manual:07.7(0.2226)、manual:02.4(0.2549)、manual:02.4(0.2566) | manual:07.7(0.2155)、manual:02.4(0.2549)、manual:09.1(0.2759)、manual:09.2(0.2836)、manual:02.2(0.2844) | 24.0 | 34.6 |
| G05 | manual | HIT | HIT | 保持命中 | manual:03.6(0.2141)、manual:03.6(0.2724)、manual:03.6(0.2875)、manual:03.6(0.2898)、manual:03.6(0.3028) | manual:03.6(0.2141)、manual:A3-10(0.3188)、manual:07.6(0.3279)、manual:07.8(0.3319)、manual:A3-6(0.3401) | 25.5 | 34.2 |
| G06 | manual | MISS | MISS | 保持未命中 | manual:07.7(0.417)、manual:02.6(0.4178)、manual:07.8(0.4264)、manual:06.5(0.4278)、manual:06.3(0.4338) | manual:07.7(0.417)、manual:02.6(0.4178)、manual:07.8(0.4264)、manual:06.5(0.4278)、manual:06.3(0.4338) | 20.4 | 33.3 |
| G07 | manual | MISS | MISS | 保持未命中 | manual:03.2(0.3584)、manual:10.7(0.37)、manual:07.13(0.3765)、manual:A3-10(0.3812)、manual:03.6(0.383) | manual:03.2(0.3584)、manual:10.7(0.37)、manual:07.13(0.3765)、manual:A3-10(0.3812)、manual:03.6(0.383) | 25.3 | 30.3 |
| G08 | manual | HIT | HIT | 保持命中 | manual:07.11(0.3074)、manual:07.11(0.3106)、manual:07.11(0.3132)、manual:07.11(0.3133)、manual:07.11(0.314) | manual:07.11(0.3074)、manual:07.8(0.387)、manual:02.2(0.401)、manual:10.2(0.402)、manual:A3-4(0.4023) | 20.9 | 35.5 |
| G09 | manual | HIT | HIT | 保持命中 | manual:10.3(0.3509)、manual:02.6(0.3801)、manual:05.3(0.4389)、manual:02.6(0.4476)、manual:A3-6(0.4635) | manual:10.3(0.3509)、manual:02.6(0.3801)、manual:05.3(0.4389)、manual:A3-6(0.4635)、manual:09.1(0.4654) | 19.9 | 35.4 |
| G10 | manual | HIT | HIT | 保持命中 | manual:08.2(0.2713)、manual:02.2(0.2714)、manual:08.2(0.2735)、manual:08.1(0.275)、manual:02.2(0.2787) | manual:08.2(0.2713)、manual:02.2(0.2714)、manual:08.1(0.275)、manual:09.1(0.2824)、manual:10.7(0.2907) | 27.5 | 37.3 |
| G11 | issue | MISS | HIT | miss→hit | manual:02.2(0.2799)、manual:06.3(0.2807)、manual:09.1(0.2807)、manual:02.2(0.2816)、manual:02.2(0.2925) | issue:1437(0.2941)、issue:4404(0.3192)、issue:6410(0.3264)、issue:2197(0.3265)、issue:4530(0.3288) | 32.3 | 51.7 |
| G12 | issue | MISS | MISS | 保持未命中 | issue:1242(0.454)、manual:03.1(0.4605)、manual:06.2(0.4638)、manual:03.1(0.4652)、manual:03.2(0.466) | issue:1242(0.454)、issue:4530(0.4972)、issue:418(0.4992)、issue:2038(0.5001)、issue:4744(0.5104) | 30.9 | 40.8 |
| G13 | issue | MISS | HIT | miss→hit | issue:1993(0.3329)、issue:2038(0.3433)、issue:2760(0.3527)、manual:A3-5(0.3601)、manual:07.8(0.3633) | issue:1993(0.3329)、issue:2038(0.3433)、issue:2760(0.3527)、issue:4530(0.359)、issue:3559(0.3834) | 23.5 | 35.7 |
| G14 | issue | HIT | HIT | 保持命中 | issue:418(0.3234)、issue:2197(0.3262)、issue:2197(0.328)、issue:2038(0.3367)、issue:1993(0.3438) | issue:418(0.3234)、issue:2197(0.3262)、issue:2038(0.3367)、issue:1993(0.3438)、issue:2760(0.3492) | 22.4 | 36.0 |

## 消融：每项改动各自的贡献

| 题号 | baseline | kind_only | dedupe_only | improved |
|---|---|---|---|---|
| G01 | HIT | HIT（manual:08.1,manual:08.1,manual:03.6,manual:07.1,manual:07.5） | HIT（manual:08.1,manual:03.6,manual:07.1,manual:07.5,manual:05.2） | HIT |
| G02 | HIT | HIT（manual:08.1,manual:08.1,manual:07.5,manual:02.2,manual:07.8） | HIT（issue:5130,issue:5867,manual:08.1,issue:1948,issue:3706） | HIT |
| G03 | MISS | MISS（manual:02.2,manual:02.2,manual:07.2,manual:07.2,manual:02.2） | HIT（manual:02.2,manual:07.2,manual:02.4,manual:A3-5,manual:07.7） | HIT |
| G04 | HIT | HIT（manual:07.7,manual:07.7,manual:07.7,manual:02.4,manual:02.4） | HIT（manual:07.7,manual:02.4,manual:09.1,manual:09.2,manual:02.2） | HIT |
| G05 | HIT | HIT（manual:03.6,manual:03.6,manual:03.6,manual:03.6,manual:03.6） | HIT（manual:03.6,manual:A3-10,manual:07.6,manual:07.8,manual:A3-6） | HIT |
| G06 | MISS | MISS（manual:07.7,manual:02.6,manual:07.8,manual:06.5,manual:06.3） | MISS（manual:07.7,manual:02.6,manual:07.8,manual:06.5,manual:06.3） | MISS |
| G07 | MISS | MISS（manual:03.2,manual:10.7,manual:07.13,manual:A3-10,manual:03.6） | MISS（manual:03.2,manual:10.7,manual:07.13,manual:A3-10,manual:03.6） | MISS |
| G08 | HIT | HIT（manual:07.11,manual:07.11,manual:07.11,manual:07.11,manual:07.11） | HIT（manual:07.11,manual:07.8,manual:02.2,manual:10.2,manual:A3-4） | HIT |
| G09 | HIT | HIT（manual:10.3,manual:02.6,manual:05.3,manual:02.6,manual:A3-6） | HIT（manual:10.3,manual:02.6,manual:05.3,manual:A3-6,manual:09.1） | HIT |
| G10 | HIT | HIT（manual:08.2,manual:02.2,manual:08.2,manual:08.1,manual:02.2） | HIT（manual:08.2,manual:02.2,manual:08.1,manual:09.1,manual:10.7） | HIT |
| G11 | MISS | HIT（issue:1437,issue:1437,issue:4404,issue:6410,issue:2197） | MISS（manual:02.2,manual:06.3,manual:09.1,issue:1437,manual:02.4） | HIT |
| G12 | MISS | MISS（issue:1242,issue:4530,issue:418,issue:2038,issue:1242） | MISS（issue:1242,manual:03.1,manual:06.2,manual:03.2,manual:07.11） | MISS |
| G13 | MISS | HIT（issue:1993,issue:2038,issue:2760,issue:4530,issue:4530） | MISS（issue:1993,issue:2038,issue:2760,manual:A3-5,manual:07.8） | HIT |
| G14 | HIT | HIT（issue:418,issue:2197,issue:2197,issue:2038,issue:1993） | HIT（issue:418,issue:2197,issue:2038,issue:1993,issue:2760） | HIT |
