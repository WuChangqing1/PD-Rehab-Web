# 指标接口与数据口径

## 版本与原则

`app-native-adapter-v1` 是服务器只读适配版本；`common-timing-v1` 是新增公共计时定义。两者不替换 App 原生 `metrics-*`，也不修改现有 Web 钢琴算法。

每项返回 `key / value / unit / availability / numerator / denominator / definition`。无样本、未记录、样本不足分别标记；真实零保留为零。原始 JSON、微秒、计数分子分母和 SHA-256 保持不变。

## 原生统计

比率使用原始整数分子除以分母。分母为零返回 `NO_SAMPLES`。均值为 `sum_us / samples / 1000` 毫秒；中位数为 `median_numerator_us / median_denominator / 1000`；P95 使用 App 已存 nearest-rank 结果。App 原生 CV 为样本标准差除均值，至少10样本，`cv_ppm / 1000000`；不得用 Web 总体 CV 替换。

切换成本使用无辅助切换项与非切换项反应时中位数之差，保留符号；两类各至少5项，由 App 原算法控制。按住时长只纳入有效尝试里配对的 DOWN/UP，暂停及取消使未闭合的配对失效。

## 公共计时

服务器从上传的 `children.attempts/events` 重算。仅 VALID 尝试；正确反应取 HIT 的 `rt_us`；节拍保留有方向误差与绝对误差两组；双区取右键区起按减左键区起按；不是解剖手别。每组输出样本数、均值、总体标准差、通用 CV，复用原有 Web `_mean/_std/_cv`。

App 新增 `common_timing`，全部整数保存均值和总体方差的分数，单独版本化。总体方差为 `(n*sum(x²)-sum(x)²)/n²`；至少2样本、均值绝对值达到近零门限才给通用 CV。通用底层函数通过正负样本验证数学一致性；实际输出中，有方向节拍误差与双区有方向误差的通用CV明确标记为不适用，只提供均值和总体标准差。不能把通用统计替代专用节拍评分。

两个仓库使用相同的 `common-timing-v1.json` 黄金样本；单位换算精度和 ppm 舍入分别验证。历史无原始事件时不补造。

## 比较条件

钢琴会话要求任务、任务/指标/传输版本完整，并且每个已完成块都有 App 生成的比较键。按块 ordinal 排序后组成比较组；随机会话ID不进入比较条件。比较键本身包含难度、参数、设备、时钟、音频路由、布局、提示与辅助条件。缺失键、部分完成和已知条件变化时不连线。来源不同及公式不同不合并曲线。

曲目及舞蹈先展示已有指标；只有能验证同一内容、版本、速度及完成条件时才允许连接趋势。旧舞蹈没有速度上下文的记录不猜测速度。新 App 补采集有效播放时实际使用过的速度列表，倍速不改动已有播放时长及覆盖时长算法。

视频播放覆盖时长仅表示已观察到的视频区间；与关节活动范围、动作质量和手指运动幅度无等价关系。视频评估沿用原服务器真实分析与质量门控。

## API

`GET /integration/v1/records/{record_id}/metrics?patient_id=UUID` 返回单条指标。

`GET /integration/v1/metric-series?patient_id=UUID&limit=30&offset=0` 返回有界分页结构化记录；可按 `record_type` 筛选。服务端逐条读取大载荷，前端显式加载更多，不取回所有原始视频或JSON绘图。

`POST /integration/v1/video-assessments` 使用 multipart：patient_id、device_id、local_profile_id、request_id、module、video。手指需 hand=LEFT/RIGHT；姿态需 exercise_type 和 execution_mode。请求 ID 和内容、参数绑定，重试不重复创建。每患者至多一项排队/运行视频任务。

`GET /integration/v1/video-assessments?patient_id=UUID`、`GET /integration/v1/video-assessments/{id}` 回读持久化状态及结果。`POST /integration/v1/video-assessments/{id}/cancel` 仅取消 PENDING；RUNNING 与完成历史受保护。

所有接口必须带已有登录凭证。所有读取检查患者权限，上传检查当前操作者的设备档案绑定；不能依靠知道 UUID 读取别人的数据。上传限制不超过50MB及系统配置；文件路径不返回客户端。视频任务不伪造推理成功。

## 单手评估及持久化

新增显式 `FINGER_TAPPING_LEFT / FINGER_TAPPING_RIGHT` 类型，仅要求声明的那只手完成，不改变原有双手评估完成规则。视频结果保存到原 AssessmentSession/FingerTappingResult 或 PoseSession 表，因此既有Web报告仍可读取。新增 `mobile_video_assessments` 仅保存操作任务及结果回读封装，迁移版本 `v7d9f1a3b5c7`。

App姿态上传额外使用 `app-in-frame-v1` 门控，目标部位需在画面内且可见；只作用于带有该采集标记的新App会话，不更改已有Web算法或历史结果。
