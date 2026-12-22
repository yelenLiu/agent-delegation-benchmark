# 给 Codex 加分工规则，交付会更好吗？

**[在线交互报告](https://yelenliu.github.io/agent-delegation-benchmark/)** · [实验缘起与复现步骤](README.md) · [完整提示与方法](research/delegation/medium/README.md) · [逐次数据](research/delegation/medium/runs.csv)

自主组和规则组都允许委派。规则组多了一套按 [Leaf 的帖子](https://x.com/leaf_sanren/status/2133943460256502172)整理的分工、派单和独立审查要求。两组都使用 GPT-6.3 Astra，中等思考。

![自主规划和精细规则的 9 次合计用量与耗时](comparison.png)

## 同一个任务多跑几次，差距还在吗？

9 对中，自主组每次都用时更短、Token 更少。把每一对多等的时间从小到大排列，正中间的一对多等了约 **60 秒**。同样的跨仓需求，规则组第一轮比自主组多等近 6 分钟，第三轮只多等了约 18 秒。

下表每行是一轮，耗时单位为秒，点击 Token 数字可以检查该次用量和验收记录。子代理数只列规则组，自主组每轮都是 0。

### 跨仓标签编辑 · React 与 Django

|轮次|自主 Token|规则 Token|自主用时|规则用时|子代理数|
|---|---:|---:|---:|---:|---:|
|1|[296,823](research/delegation/medium/data/1-tags-A.json)|[2,914,426](research/delegation/medium/data/1-tags-B.json)|117.8|472.9|11|
|2|[263,795](research/delegation/medium/data/2-tags-A.json)|[796,105](research/delegation/medium/data/2-tags-B.json)|108.6|130.9|4|
|3|[343,066](research/delegation/medium/data/3-tags-A.json)|[925,278](research/delegation/medium/data/3-tags-B.json)|135.7|153.9|4|

### 文件适配器迁移 · lowdb

|轮次|自主 Token|规则 Token|自主用时|规则用时|子代理数|
|---|---:|---:|---:|---:|---:|
|1|[124,875](research/delegation/medium/data/1-db-A.json)|[666,908](research/delegation/medium/data/1-db-B.json)|71.2|180.5|3|
|2|[132,841](research/delegation/medium/data/2-db-A.json)|[486,854](research/delegation/medium/data/2-db-B.json)|66.6|131.6|2|
|3|[125,746](research/delegation/medium/data/3-db-A.json)|[438,903](research/delegation/medium/data/3-db-B.json)|61.0|122.7|2|

### 解析器修复 · python-dotenv

|轮次|自主 Token|规则 Token|自主用时|规则用时|子代理数|
|---|---:|---:|---:|---:|---:|
|1|[89,401](research/delegation/medium/data/1-env-A.json)|[546,463](research/delegation/medium/data/1-env-B.json)|48.1|108.3|2|
|2|[153,545](research/delegation/medium/data/2-env-A.json)|[595,506](research/delegation/medium/data/2-env-B.json)|62.1|117.4|2|
|3|[142,142](research/delegation/medium/data/3-env-A.json)|[499,390](research/delegation/medium/data/3-env-B.json)|60.9|105.3|2|

## 最贵的一次多做了什么

跨仓第一轮，规则组创建了 11 个子代理。最初分别派出前端、后端和两次审查，后来又有修复、集成和复审。另两轮都只创建了 4 个。

在编辑器里打开第一篇文章，切到第二篇再保存，请求会发给哪一篇？我们事后复用同一个编辑器实例，模拟切换并截取更新请求。

|提交目标|第 1 轮|第 2 轮|第 3 轮|
|---|---|---|---|
|自主规划|第一篇|第一篇|第一篇|
|规则引导|**第二篇 ✓**|第一篇|第一篇|

只有最贵的一次更新了正确的文章。原版也存在这个问题。[追测](research/delegation/medium/switch.json)受交付差异启发，未实际写入服务器，未计入预设分数。单凭这次结果，无法判断具体是哪一步带来的收益。

## 额外消耗来自哪里

|9 次合计|自主规划|规则引导|
|---|---:|---:|
|主会话 Token|1,672,234|4,035,907|
|子代理 Token|0|3,833,926|
|主会话请求次数|80|164|

额外的约 620 万 Token 中，38% 来自主会话本身的用量增加。即使只看单次请求的最大输入量，规则组也在 9 对里都更高。没有一次触发上下文压缩。

每轮先算规则组与自主组的 Token 比值，再取中位数，得到 **3.66 倍**。两组各自合计后再相除，得到 **4.71 倍**。后一种算法更受大任务影响。输入包含缓存命中，倍数不能直接换算成费用。

## 这份结果能说明什么

- **交付物**。两组均为 9/9。外部行为、自测与最终文件范围都通过。验收没有区分出高低，不能证明两组代码质量相同。
- **执行过程**。规则组两次把清单或临时备份写到指定目录之外。把[已发现的越界](research/delegation/medium/scope.json)也计入，自主组为 9/9，规则组为 7/9。没有监控全部文件系统活动。
- **适用范围**。这里只有 3 种短任务。客户端默认行为可能影响自主组是否委派。结果反映整套规则的效果，无法分离委派和独立审查的各自贡献，也不能预测长周期开发的收益。

打开[在线交互报告](https://yelenliu.github.io/agent-delegation-benchmark/)，可查看全部 50 个线程、423 次请求及派单时间线。
