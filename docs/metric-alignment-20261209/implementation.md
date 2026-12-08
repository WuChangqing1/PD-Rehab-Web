# 实现说明

## 后端

mobile_metric_service.py、schemas/mobile_metrics.py 适配 ExternalPracticeRecord，识别flutter-v4和已知指标版本。未知版本保留原记录但不猜公式。时间单位为毫秒，App原始微秒先换算；零分母单独表示。来源进入比较摘要；完成块按ordinal排序。单条包含明细轨迹，分页不携带大型轨迹。

integration.py新增 /integration/v1/records/{id}/metrics、/metric-series。普通过滤下推SQL，JSON筛选有界扫描500条，next_offset表示已扫描位置，因此空页仍可继续。沿用患者授权。

mobile_video_assessments.py、mobile_video_jobs.py、models/integration.py、迁移v7d9f1a3b5c7新增持久化视频任务。复用原有单实例调度和真实分析器，绑定与操作者检查、50MB上限、摘要幂等、私有随机文件、取消限制、失败清理与启动恢复。结果写原临床表，未建立第二份临床结果体系。App入镜门控在mobile_pose_quality.py，只用于明确带采集标记的新会话。

新增FINGER_TAPPING_LEFT/RIGHT枚举及完成规则；原双手类型仍要求双手。护士崩溃恢复以任务自身的患者关联为私有清理依据，不放宽公开操作权限。

## 前端

ExternalRecordsPanel.vue接入MobileMetricsPanel.vue与MobileMetricCard.vue；followup/mobileMetrics.ts负责标签、图表点、缺失断线及明细轨迹。en-mobile-metrics.json及i18n注册支持英文。类型与format补单手类型。AppDownloadButton.vue只更新为本轮正式签名包路径，旧资源保留。

## App

domain/common_timing_metrics.dart提供整数微秒的可核查共同统计，practice_metrics.dart写common_timing补充字段。dance_training.dart、dance_player_page.dart只补有效观察的速度上下文，不改播放时长或覆盖时长算法。

integration/video_assessment_page.dart提供录制/选择、预览、手别/动作设置、上传、排队、回读和质量拒绝提示；remote_api.dart复用登录与流式上传；remote_pages.dart增加入口。版本0.1.74+76，包名和原签名不变。

## 数据库

新增迁移v7d9f1a3b5c7，前置u6c8e0f2a4b6，只添加mobile_video_assessments及索引；既有29张表不改列、不改行。患者活动任务部分唯一索引覆盖SQLite/PostgreSQL，其他数据库依赖原患者行锁。

生产回滚保留加法新表，不降级数据库、不还原旧备份覆盖上线后数据；旧代码仍可读原表。隔离迁移测试仅允许删除空的新表，非空时拒绝降级。

## 审查修复

已复现并修复护士动作任务恢复异常、缺失样本曲线错误连接、500条筛选空页丢失继续入口、比较组漏来源，以及同步后图表不刷新。回归包含真实数据库501条分页和真实App协议上传触发浏览器刷新。
