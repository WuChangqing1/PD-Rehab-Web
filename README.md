# 帕琴律动 · Paqin Rhythm

面向帕金森康复场景的 Web 平台，包含患者档案、视频辅助评估、钢琴节奏与芭蕾动作训练，以及训练日历、趋势分析和报告。工程名为 `PD-Rehab-Web`。

[账号与自动同步上线记录](docs/mobile-accounts-release-20261107.md) · [网站与双端技术文档](docs/帕琴律动-网站与双端集成技术文档-20261106.md)

[在线访问](https://ccqspace.site/pd-rehab/) · [运行与使用说明](运行与使用说明.md) · [中英文切换验收](docs/i18n-local-only-20261022/README.md)

当前支持简体中文与 English。登录页、主界面右上角和训练任务界面提供语言切换，刷新后保留选择。切换保留患者、表单草稿、图表筛选和当前训练状态；患者姓名、医护备注、原始记录不自动翻译。

本系统用于辅助评估、训练记录与科研展示，不能替代专业诊断或标准临床量表。模型与指标按实际可用能力展示，不能据此宣称临床疗效。

## App 下载更新至0.1.75+77

登录页及侧栏下载指向同源新版APK，同时发布App完整安装包更新清单。旧安装包保留。[发布校验与更新说明](docs/app-release-0.1.75-20261209/README.md)。

## 2026-12-09 Web 与 App 指标对齐

随访的软件端记录新增指标趋势、条件筛选、单条明细和自动刷新；App补共同时间统计与播放速度上下文，并提供手指/动作视频评估。保留原始成绩，缺失值不补零；不同来源或条件不合并曲线。新增任务表迁移v7d9f1a3b5c7。真机采集及覆盖安装尚未验收。

[实施、测试与使用说明](docs/metric-alignment-20261209/README.md)。

## 2026-12 缺陷03档案与导航优化

患者基础资料按三行分组，支持多名紧急联系人和独立症状描述；生日自动计算周岁，自述年龄只作有标识的年份估算。用药与康复问卷按条件显示，保留旧资料与并发版本检查。AI康复问答增加侧栏入口；折叠下载按钮仅显示图标。新增数据库迁移`u6c8e0f2a4b6`，旧App接口保持兼容。

详见[九项缺陷验收与截图](docs/defect03-20261207/README.md)、[测试及无损回滚说明](docs/defect03-20261207/verification.md)。测试：前端436通过；后端661通过、2个可选外部源码检查跳过，另发布与资源恢复故障注入4项通过。

## 2026-12 医院康复视频

旧App的课程与URL仍内置在安装包中，原媒体仅保留兼容访问，不出现在新版Web课程清单；本轮不更换APK。

课程库已更换为医院提供的8个视频，第一至第五节按节次排序，另含健脑手指操、良肢位摆放、脑卒中患者康复训练技术。中英文界面展示相同内容；标题保留视频原意，不改变适用疾病。视频在服务器单独存放，仓库只包含校验清单。独立芭蕾动作训练和历史记录保留。

## 2026-11 医院调研反馈更新（v1）

按医院调研反馈完善患者档案与训练记录，共 6 项（对应交接文档 5.1–5.5、5.7）。

**患者档案优化**

- 拆分「起病侧」与「当前受累侧」：两个字段独立维护，互不复制；旧档案保持「未记录」。
- 拆分「是否正在用药」与「开/关期状态」：不再用开/关期推断是否用药；旧数据保持「未记录」。
- 新增年龄快捷录入：可直接填写年龄（0–120），无需点选出生日期，不反推、不伪造生日。仅填年龄时由服务端记录录入日期，列表显示「约 65 岁」、悬停可看录入日期；补录生日后自动清空年龄。
- 新增常用药物字典点选：内置常用帕金森药物草稿字典（标注「待医护审核」），支持搜索与勾选；保留手动输入其他药物，旧药名照常显示。

**病史问卷优化**

- 康复史改造为结构化短问卷：是否接触过康复、训练类型、频次，以版本化 JSON 信封追加在原有长文本之后。原有自由文本完整保留，旧数据照常显示；未填写记为「未记录」而非「无」；详情页解析受支持的v1记录；未知版本、损坏内容或末尾追加文字原样保留。

**训练反馈优化**

- 训练结束弹窗新增主观感受问卷：训练后感觉（轻松 / 适中 / 疲劳）与是否有不适（可留最多 50 字备注），均可跳过；任何操作（含关闭弹窗）都不阻塞成绩保存与「询问 AI」；只做客观记录，不改变训练强度、速度、评分等既有逻辑。
- 数据按当前账号和训练记录隔离存于浏览器 localStorage，不进患者档案、不跨设备同步、不导出；未登录不保存，保存失败会提示但不阻断训练或AI点评。

**技术兼容说明**

- 5.5、5.7 不涉及数据库结构改动：5.5 复用现有康复史长文本字段，5.7 仅存浏览器本地。
- 5.1–5.3 各附一个 Alembic 迁移，仅新增可空或带默认值的列，不修改、不删除任何现有列，不回填、不推断旧数据，旧记录保持「未记录」，对现有数据无破坏性影响。
- 未触碰语音 ASR 与原有 AI 点评链路。

**合并前复查与修复（2026-11-27）**

- 修复康复问卷尾部病史、未知版本/字段和损坏标记往返时可能丢失原文的问题；不删除手工输入的标记。
- 本地训练感受按账号隔离，显示本机存储边界，保存失败有提示；不改变训练评分、难度或AI上下文。
- 补齐英文年龄及康复摘要；同步部署文档遗漏的ASR代理说明。
- 前端422项测试通过；后端全套654项通过、2项按环境条件跳过；根路径与`/pd-rehab/`构建通过。普通话真实ASR验证沿用既有记录，川渝话和真实患者发声仍待实测。
- 3个新迁移合计新增4列：`onset_side`、`medication_use_status`、`age_years`、`age_recorded_on`。生产升级前必须在受保护数据库副本预演并比较旧列/旧记录，不因“只加列”就省略备份与验收。
- 回滚应用时保留新增列，不在有新业务写入后直接降级或覆盖数据库。完整审查和上线边界见[医院反馈PR3审查与发布](docs/hospital-feedback-pr3-20261127.md)。

### 新增功能界面（隔离测试记录）

![患者档案新字段与英文摘要](docs/hospital-feedback-pr3-20261127/screenshots/patient-detail-en.png)

![训练后可跳过的主观感受](docs/hospital-feedback-pr3-20261127/screenshots/training-feedback.png)

以上截图来自隔离数据库，不含线上患者资料。年龄、起病侧、用药情况与问卷保存已通过实际浏览器验证。

## 2026-11-19 医护注册、角色权限与患者姓名

新增[医护注册申请](https://ccqspace.site/pd-rehab/register/staff)，由管理员在“医护管理”审核并分配医生/护士权限。共享工作区内医护可查看患者，护士保留基础录入与采集，专业意见、破坏性操作和账户管理分别授权。App0.1.73支持修改姓名，与Web患者档案双向刷新，保留身份及历史记录。[使用与验收](docs/staff-accounts-20261118/使用与验收.md) · [发布、权限边界与App下载](docs/staff-accounts-20261118/部署与交付.md)。

![医护管理](docs/staff-accounts-20261118/screenshots/online-ADMIN-zh-CN-1440.png)

## 2026-11-13 Web手机号注册与舒缓节奏

登录页新增[患者手机号注册](https://ccqspace.site/pd-rehab/register/phone)，注册后在App使用，不开放Web患者功能页；工作人员登录不变。Web钢琴默认40BPM并增加实际提示提前量，曲目初级同步放慢；左手蓝色、右手橙色，显示真实字母/触屏键。App0.1.69默认舒缓，可切回标准。[从昨天到现在的详细更新](docs/patient-experience-20261113/从昨天到现在的更新说明.md) · [使用与测试](docs/patient-experience-20261113/验收与使用说明.md) · [部署与新版APK](docs/patient-experience-20261113/部署结果.md)。

![Web钢琴左右手提示](docs/patient-experience-20261113/screenshots/online-piano-1440.png)

## 2026-11-13 三门舞蹈课程与短信登录

康复训练新增舞蹈视频课程：新平衡舞步六式（中文，3 段）、Brain and Body（英文，4 段）、Move and Shout（英文，3 段）。中英文界面都可选择全部三门课程，原姿态动作训练保持独立入口。课程视频按所选分段从服务器播放，视频观看页面不保存患者训练记录。

移动端账号 API 支持短信验证码首次登录自动注册，以及本人账号内绑定手机号；原账号密码登录和同步保留，微信关闭。密钥只部署于服务器私有环境，不写入仓库。生产迁移前已在受保护副本验证仅新增三表、24 张旧业务表内容和结构摘要保持一致。[后端验证及部署要求](backend/validation/sms-login-20261113.md)。[上线与真实短信验收记录](docs/media-sms-20261113/交付与验收.md)。已完成生产迁移及真实首次/重复验证码登录，微信保持关闭。

### 舞蹈课程（2026-11-13）

以下课程截图使用隔离浏览器身份，不含线上患者资料。

![三门舞蹈课程](docs/media-sms-20261113/screenshots/courses-zh-desktop.png)

## 历史界面预览

以下为 2026-10-22 版本的浏览器截图，使用独立本地测试环境和测试记录，不含线上真实患者资料。

### 中文登录与工作台

![中文登录](docs/images/current-20261022/login-zh.png)

![工作台](docs/images/current-20261022/dashboard-zh.png)

### 患者档案与评估中心

![患者档案](docs/images/current-20261022/patients-zh.png)

![评估中心](docs/images/current-20261022/assessment-zh.png)

### 钢琴与芭蕾训练

![钢琴练习目录](docs/images/current-20261022/piano-zh.png)

![芭蕾动作训练](docs/images/current-20261022/ballet-zh.png)

### 日历与趋势分析

![训练日历](docs/images/current-20261022/calendar-zh.png)

![趋势分析](docs/images/current-20261022/trends-zh.png)

### English 与移动界面

![English login](docs/images/current-20261022/login-en.png)

![English assessment center](docs/images/current-20261022/assessment-en.png)

<img src="docs/images/current-20261022/followup-en-mobile.png" alt="English follow-up on a mobile viewport" width="390">

## 当前功能

| 模块 | 内容 |
| --- | --- |
| 工作台 | 患者、评估与训练概览，近期活动与功能入口 |
| 患者档案 | 搜索、筛选、新增、编辑、详情；后端自动分配患者编号 |
| 评估中心 | 综合评估、面部表现分析、左右手手指敲击；历史结果查看与未完成评估删除 |
| 钢琴训练 | 14 个练习入口、试听、倒计时、按键提示、事件记录、指标与结果查看 |
| 曲目跟弹 | 分段示范、模仿和练习，琴键字母提示，暂停与结果回顾 |
| 芭蕾训练 | 5 类动作、适用的坐姿或站姿扶椅方式、动作图示、视频采集与姿态指标 |
| 随访与报告 | 按日查看评估和训练；按练习、参数与算法版本分组的趋势图；综合报告 |
| 中英文 | 导航、表单、日历、图表标签、操作提示、控件与已知错误提示切换 |

评估与训练启动时确认患者。未选择患者时可以浏览、试听和选择练习；仅浏览或取消倒计时不应创建训练记录。进行中任务的继续与清除受服务端校验约束；进行中和中断记录不作为日历中的已完成活动。

### 钢琴练习目录

| 项目 / 内部标识 | 主要任务 |
| --- | --- |
| 曲目跟弹 `GUIDED_SONG` | 观看分段示范，按琴键字母模仿和跟弹 |
| 单键节奏 `SINGLE_KEY_RHYTHM` | 根据提示敲击单键；`SFT_CUE_SYNC` 为其听提示按键变体，不重复占用目录入口 |
| 左右手交替 `ALTERNATING_HANDS` | 交替完成左右任务映射 |
| 按键序列 `MAPPED_SEQUENCE` | 按指定顺序完成多键序列 |
| 跟随节拍 `FOLLOW_THE_BEAT` | 将按键时机与目标节拍对齐 |
| 记忆节奏 `MEMORY_RHYTHM` | 记忆提示后复现节奏 |
| 保持节奏 `CFT_RHYTHM_HOLD` | 提示减少后保持稳定节拍 |
| 双手同时敲击 `BIMANUAL_SYNC` | 在同一目标时刻完成双键任务 |
| 强拍识别 `ACCENT_GROUPING` | 根据强弱节拍提示识别分组，不测量按压力度 |
| 节奏变速 `TEMPO_RAMP` | 随目标速度变化调整敲击节奏 |
| 长短音控制 `HOLD_RELEASE` | 控制按下、保持与释放时机 |
| 双手错位节奏 `BIMANUAL_OFFSET` | 根据不同时间偏移完成双手任务 |
| 反向序列 `REVERSE_SEQUENCE` | 逆序复现给定按键序列 |
| 选择性反应 `GO_NO_GO` | 对目标提示响应，对抑制提示保持不按键 |

基础能力测试独立于这 14 个练习，用于个人基线。只有满足真实输入与质量要求的 `HUMAN_KEYBOARD` 校准才参与有效基线；查询层使用 `is_active=True`，不能把程序生成事件得到的校准作为真实个人基线。

钢琴可输出准确率、节拍误差、反应延迟、漏击等适用指标；长短音、变速、同步和抑制任务还有专用指标。普通键盘和触屏不能可靠测量真实力度，也不能验证实际使用了哪根生理手指。

### 芭蕾动作

| 内部标识 | 动作 |
| --- | --- |
| `BALLET_PORT_DE_BRAS` | 芭蕾手臂组合 |
| `BALLET_FIRST_POSITION` | 第一位姿态保持 |
| `BALLET_TENDU` | 伸腿点地；坐姿显示对应改编动作 |
| `BALLET_DEMI_PLIE` | 扶椅浅屈膝 |
| `BALLET_WEIGHT_SHIFT` | 节奏性重心转移 |

姿态分析使用可见关键点、关节角度、对称性与稳定性等实际计算结果，受拍摄质量与动作版本约束；图片用于动作说明，不等同于算法测量证据。

### 视频模型与分析边界

- 手指敲击与姿态分析依赖各自的模型资源和视频质量。缺少模型、有效帧或周期不足时返回相应状态。
- CausalNet 支持网页录制或上传面部录像，自动查找候选片段；操作者确认三个画面后，通过真实三分类权重分析并保存结果。医生可手动调整帧号。自动选帧的实现、实测结果与限制见 [自动选帧说明](docs/auto-face-keyframes.md)。支持手机画面方向校正，实际验证了约 30 FPS 的 4K 原视频。配置与边界见 [CausalNet 接入说明](docs/causalnet-integration.md)。人脸裁剪是显式版本化的适配，尚未证明与未公开的训练裁剪完全一致；不支持疾病预测或实时自动调节训练。
- 旧 MicroFlow-DA 适配保留，其现有源码仍存在 `TEMPORAL_BRANCH_DISCONNECTED` 问题。两种模型由配置选择，当前可用状态以 `/api/system/models` 返回为准。
- PyTorch、dlib、模型权重、患者数据库和上传视频不随仓库提供。面部模型的识别类别、适配与依赖边界见 [MicroFlow 接入说明](docs/microflow_integration.md)。
- 随访趋势只应在相同练习、相同关键参数和可比版本之间比较；测试记录的趋势不代表患者疗效。

## 安装与运行

完整安装、登录、设备要求和有效测试流程见 **[运行与使用说明](运行与使用说明.md)**。建议 Python 3.11、Node.js 22 LTS（至少 22.12）。摄像头使用 HTTPS 或 localhost 安全上下文，钢琴音频需要用户操作后解锁。

```powershell
git clone https://github.com/WuChangqing1/PD-Rehab-Web.git
cd PD-Rehab-Web
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

首次安装时编辑根目录 `.env`，生成独立的 `JWT_SECRET`，设置本地 `BOOTSTRAP_ADMIN_USERNAME`、`BOOTSTRAP_ADMIN_PASSWORD` 和 CORS。已有 `.env` 请保留，不重复覆盖。初始账号只在数据库没有工作人员时创建；修改初始化配置不会重置已有密码。

后端终端：

```powershell
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

前端终端，从项目根目录执行：

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

访问 `http://127.0.0.1:5173`。线上账号由管理员单独提供，仓库不提供线上密码或患者数据库。模型资源安装和自建服务器配置见使用说明；已有数据库升级前先做可恢复备份。

## 构建与测试

2026-11-01 自动选帧验收：前端 **317 项通过**；后端 **514 passed、2 skipped**，跳过项因隔离工作区不含旧 MicroFlow 私有源码。真实 CausalNet 已另外完成原视频自动定位、确认来源校验、推理、保存和回读。仍保留人工确认，不将单段录像作为准确率证据。

2026-10-31 接入验收：前端测试 **307 项**；后端 **495 passed、1 skipped**。后端跳过项需要 Web 测试环境未安装的 PyTorch；真实 CausalNet 权重另外在独立 CPU 工作进程执行原视频推理、API 保存与回读验证。详细记录见 [CausalNet 接入说明](docs/causalnet-integration.md)。

```powershell
npm --prefix frontend run test
npm --prefix frontend run build
$env:VITE_BASE = '/pd-rehab/'
npm --prefix frontend run build -- --outDir dist-under-path
Remove-Item Env:VITE_BASE
```

后端测试在独立测试数据库和输出目录中执行：

```powershell
cd backend
python -m pytest tests -o addopts='' -q -rs
```

本轮浏览器检查覆盖桌面 1440、平板 768、手机 390 像素视口，语言刷新记忆、表单草稿保护、日历与趋势切换，以及暂停状态下的曲目跟弹中英往返。响应式视口检查不能替代真实触控测试：`hover: none` 相关分支需真实触屏设备或 DevTools `setTouchEmulationEnabled`，发布到具体设备时应另行验收。

## 主要路由

```text
/login                              登录
/dashboard                          工作台
/patients                           患者档案
/patients/:id                       患者资料
/assessment                         评估中心
/assessment/sessions/:sessionId      综合评估
/assessment/sessions/:sessionId/results  评估结果
/assessment/micro-expression         面部表现分析
/assessment/finger-tapping           手指敲击评估
/training                           康复训练
/training/piano                     钢琴节奏训练
/training/piano/guided-song          曲目跟弹
/training/movement                  芭蕾动作训练
/follow-up                          随访与报告
/system/model-status                系统状态
```

系统状态页无导航入口；功能测试页为隐藏占位，不属于已完成的评估项目。子路径部署时路由位于 `/pd-rehab/` 下。

## 工程与文档

```text
frontend/        Vue 3 + TypeScript + Vite + Element Plus + ECharts
  src/i18n/      中英文状态、词库与图表标签
  src/piano/     节奏任务、事件处理与曲目跟弹
  src/pages/     患者、评估、训练与随访页面
  tests/         前端规则与交互回归
backend/         FastAPI + SQLAlchemy + Alembic
  app/ml/        手部、姿态、面部模型适配
  tests/         API、指标、生命周期与存储测试
docs/            设计、指标、验收与部署说明
```

- [指标定义](docs/metric_definitions.md)
- [钢琴训练设计](docs/piano_training_plan.md)
- [曲目跟弹升级说明](docs/guided_song_upgrade_report.md)
- [芭蕾动作依据](docs/ballet_training_rationale.md)
- [患者编号分配](docs/patient_number_allocation.md)
- [中英文验收与浏览器截图](docs/i18n-local-only-20261022/README.md)

图片来源信息保留在素材目录与图片来源入口。不要将本地 `.env`、权重、数据库、视频或含真实患者资料的截图提交到公开仓库。
