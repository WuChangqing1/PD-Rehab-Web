# 帕琴律动 · Paqin Rhythm

**面向医护工作流的帕金森数字康复 Web 平台，与琴伴 Android App 共用统一后端。**

**简体中文** · [English](README.en.md)

[在线平台](https://ccqspace.site/pd-rehab/) · [Android App 下载](https://ccqspace.site/pd-rehab/assets/app-releases/0.1.75-77/qinban-0.1.75-android-universal.apk) · [运行与使用说明](运行与使用说明.md) · [App 仓库](https://github.com/CapriChris/PianoForParkinson)

患者档案、视频辅助评估、节奏与动作训练、随访报告和跨端记录，在同一患者上下文中完成。支持中英文界面；患者姓名、病史、医护备注和原始记录保持原文。

> 用于辅助评估、康复训练记录与研究展示，不能替代专业诊断、标准临床量表或医护判断。模型就绪、测试通过和示例曲线不等于临床有效性证据。

![中英文登录与App下载入口](docs/images/readme-20261210/login-zh.png)

## 核心功能

| 模块 | 当前能力 |
| --- | --- |
| 患者档案 | 自动编号；姓名、性别、生日/自述年龄；起病侧与受累侧；用药情况与开关期；症状描述、多个紧急联系人、病史与康复问卷；并发编辑校验 |
| 评估中心 | 综合评估、面部表现分析、手指敲击；直接查看历史结果；视频录制/上传、质量检查和结果保存 |
| 钢琴与曲目 | 14个练习入口、分段示范与模仿、倒计时、字母/触屏按键提示、左右手分色、事件记录及任务指标 |
| 动作训练 | 5类芭蕾动作、适用的坐姿/扶稳站姿、视频采集、姿态及动作指标 |
| 康复视频 | 医院提供的8个视频，第一至第五节按顺序排列；两种界面语言展示同一课程库 |
| 随访与报告 | 训练日历、单日活动、同条件趋势和综合报告；App同步记录、计划进度、指标详情与趋势 |
| 跨端视频 | 查看App上传的面部录像、授权播放/下载；手指与动作视频任务的上传、排队、取消及结果回读 |
| AI康复问答 | 平台操作及康复知识问答、训练后提问入口、Enter发送/Shift+Enter换行；可配置实时语音转文字 |
| 账号与权限 | 医护注册申请、管理员审核、医生/护士权限及患者级访问校验；患者手机号注册供App使用 |

Web主要供医护使用。患者手机号注册不开放Web患者功能页。医护管理、专业意见、删除和录像操作遵循角色、患者授权及记录归属校验，不代表所有账号具有相同权限。

## 界面预览

以下为 **2026-12-10当前源码的本地隔离环境截图**。档案及指标使用虚构测试资料，不含线上患者数据，不作为疗效或模型准确率证据；本地模型状态可能与生产配置不同。

### 患者档案与评估

![患者档案：自动编号与基本信息分组](docs/images/readme-20261210/patient-form-zh.png)

![评估中心](docs/images/readme-20261210/assessment-zh.png)

### 钢琴训练与医院视频

![钢琴练习目录](docs/images/readme-20261210/piano-zh.png)

![医院康复视频课程](docs/images/readme-20261210/courses-zh.png)

Web课程观看页只播放视频，不自动保存为患者训练记录；App跟练记录有独立的播放时长与覆盖统计，不能将观看覆盖率当作动作质量。

### App同步指标

![Web与App统一训练日历](docs/unified-followup-20261211/screenshots/calendar-zh.png)

![统一趋势分析](docs/unified-followup-20261211/screenshots/trends-app-zh.png)

![真实零值、缺失样本与带单位的指标详情](docs/unified-followup-20261211/screenshots/record-detail.png)

入口：**随访与报告 → 选择患者 → 训练日历 / 趋势分析 / 综合报告**。Web与App记录统一展示，来源作为筛选项；计划进度及全部历史检索在综合报告内。支持任务、类型、日期、版本、来源和比较条件筛选。原始App载荷保留，缺失值不补零，不同来源/条件/版本不强行连线；新同步记录按轮询刷新，翻页时保留历史位置。

## Android 下载与更新

当前Web下载版本：**琴伴0.1.75，构建77**。APK为队友发布的通用预发布包，支持ARM64、ARMv7和x86_64。

- [同源APK下载](https://ccqspace.site/pd-rehab/assets/app-releases/0.1.75-77/qinban-0.1.75-android-universal.apk)
- [App完整APK更新清单](https://ccqspace.site/pd-rehab/assets/app-releases/latest-android.json)
- [上游GitHub发布页](https://github.com/CapriChris/PianoForParkinson/releases/tag/v0.1.75)
- [发布校验、缓存配置及回滚记录](docs/app-release-0.1.75-20261209/README.md)

支持更新器的App可在“设置 → 关于本版本 → 检查更新”使用完整APK更新；旧版本若没有更新器，需要先手动覆盖安装。原包名、签名和构建号已校验，**真机覆盖安装及数据保留仍需验收**。此流程不是Shorebird代码热补丁。

## 本地安装与运行

需要 **Python 3.11、Node.js 22.12或更高版本、npm**。SQLite可用于本地开发；后端使用FastAPI、SQLAlchemy及Alembic，前端使用Vue 3、TypeScript、Vite、Element Plus和ECharts。

以下为Windows PowerShell命令，从新目录开始；已有工程先保存自己的改动，不覆盖已有配置或数据库。

```powershell
git clone https://github.com/WuChangqing1/PD-Rehab-Web.git
cd PD-Rehab-Web
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

编辑根目录`.env`，至少设置独立的`JWT_SECRET`、本地初始账号`BOOTSTRAP_ADMIN_USERNAME`和`BOOTSTRAP_ADMIN_PASSWORD`。不要使用示例密钥部署生产。初始账号只在数据库没有工作人员时创建，修改环境变量不会重置已有账号密码。

启动后端：

```powershell
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

另开终端，从仓库根目录启动前端：

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

访问`http://127.0.0.1:5173`，使用自己配置的本地账号。API文档在`http://127.0.0.1:8000/docs`，健康及模型状态分别为`/api/system/health`、`/api/system/models`。端口冲突时检查`VITE_DEV_BACKEND`，避免请求误发给其他项目。

首次获取依赖需要联网；摄像头和麦克风需要HTTPS或localhost安全上下文及用户授权；音频播放需要用户操作解锁。完整环境、登录、设备和测试方法见[运行与使用说明](运行与使用说明.md)。

## 模型、指标与数据边界

仓库不提供患者数据库、上传录像、模型权重、私有模型源码或供应商密钥。基础页面可运行，视频分析需要另行配置真实资源；缺资源时报告相应状态，不伪造结果。

| 能力 | 配置与限制 |
| --- | --- |
| 面部表现 | CausalNet真实权重、预处理及依赖单独配置；候选片段定位、关键画面确认/调整与三分类结果，分数不是疾病概率；见[CausalNet接入](docs/causalnet-integration.md)与[自动选帧](docs/auto-face-keyframes.md) |
| 手指敲击 | 需要实际算法及MediaPipe手部资源、有效视频和质量门控；新App单手类型不改变旧双手评估规则 |
| 动作姿态 | 需要MediaPipe姿态资源；新App视频按任务检查目标部位入镜，质量拒绝不是正常低分 |
| 旧MicroFlow-DA | 保留兼容适配，其时序分支限制见[接入说明](docs/microflow_integration.md)，不能据此宣称所有模型均可用 |
| 问答与语音 | 分别配置模型供应商与ASR服务；密钥只留在私有后端环境；真实患者/川渝方言表现需专门实测 |

普通键盘/触屏不可靠测量按压力度或解剖手指。个人有效基线按真实输入和质量要求筛选，查询层使用`is_active=True`。共同计时统计与App原生成绩分开保留；同名指标也需核对单位、分母、版本和采集条件。

## 训练目录

| 钢琴内部标识 | 任务 |
| --- | --- |
| `GUIDED_SONG` | 曲目跟弹、分段示范与模仿 |
| `SINGLE_KEY_RHYTHM` | 单键节奏；`SFT_CUE_SYNC`为听提示变体，不重复占用目录入口 |
| `ALTERNATING_HANDS` | 左右任务交替 |
| `MAPPED_SEQUENCE` | 按键序列 |
| `FOLLOW_THE_BEAT` | 跟随节拍 |
| `MEMORY_RHYTHM` | 记忆节奏 |
| `CFT_RHYTHM_HOLD` | 提示减少后保持节奏 |
| `BIMANUAL_SYNC` | 双键同时敲击 |
| `ACCENT_GROUPING` | 强拍分组识别，不是力度测量 |
| `TEMPO_RAMP` | 节奏变速 |
| `HOLD_RELEASE` | 长短音控制 |
| `BIMANUAL_OFFSET` | 双手错位节奏 |
| `REVERSE_SEQUENCE` | 反向序列 |
| `GO_NO_GO` | 选择性反应与抑制 |

| 动作内部标识 | 动作 |
| --- | --- |
| `BALLET_PORT_DE_BRAS` | 芭蕾手臂组合 |
| `BALLET_FIRST_POSITION` | 第一位姿态保持 |
| `BALLET_TENDU` | 伸腿点地，适用坐姿改编 |
| `BALLET_DEMI_PLIE` | 扶椅浅屈膝，不支持坐姿 |
| `BALLET_WEIGHT_SHIFT` | 节奏性重心转移 |

## 测试与发布验证

```powershell
npm --prefix frontend test
npm --prefix frontend run build
# 进入已激活Python环境的backend目录后：
python -m pytest tests -o addopts='' -q -rs
```

子路径生产构建：

```powershell
$env:VITE_BASE = '/pd-rehab/'
npm --prefix frontend run build -- --outDir dist-under-path
Remove-Item Env:VITE_BASE
```

前端测试 **447 项**，README更新时重新运行。后端最近一次全量回归记录为2026-12-11：692通过、2个可选外部源码检查跳过；本轮统一随访已运行后端完整回归。详见[跨端验收](docs/metric-alignment-20261209/verification.md)。

截图与桌面/平板/手机视口检查不能替代真实触屏测试。`hover: none`分支需真机或DevTools的`setTouchEmulationEnabled`验证；Android录制权限、覆盖安装、数据保留及临床表现仍单独验收。数据库升级前备份并隔离演练，保留新增数据，不能清库或覆盖旧库解决兼容问题。

## 主要路由

子路径部署时在以下路由前加`/pd-rehab`。

```text
/login                                  登录与App下载
/register/staff                         医护注册申请
/register/phone                         患者手机号注册
/dashboard                              工作台
/patients                               患者档案
/assessment                             评估中心
/assessment/micro-expression            面部表现分析
/assessment/finger-tapping              手指敲击
/training/piano                         钢琴训练
/training/piano/guided-song              曲目跟弹
/training/dance                         医院康复视频
/training/movement                      动作训练
/follow-up                              随访与报告
/expert                                 AI康复问答
/staff                                  医护管理，按权限显示
/system/model-status                    系统状态
```

系统状态页无导航入口；隐藏的功能测试占位页不作为已完成的评估能力。

## 工程与交接文档

```text
frontend/       Vue页面、训练交互、国际化、图表与前端测试
backend/        API、权限、数据模型、真实模型适配与后端测试
backend/alembic/ 数据库增量迁移
deploy/         项目专用部署配置
scripts/        工具与有边界的发布脚本
docs/           指标、交接、截图、测试及回滚记录
```

- [统一日历、趋势和报告：使用及验收](docs/unified-followup-20261211/README.md)
- [App同学：本轮改动与逐项测试交接](docs/metric-alignment-20261209/给App同学-本轮改动与测试交接-20261209.md)
- [Web/App指标契约与原始指标矩阵](docs/metric-alignment-20261209/README.md)
- [档案与导航缺陷03修复](docs/defect03-20261207/README.md)
- [医院反馈与历史兼容审查](docs/hospital-feedback-pr3-20261127.md)
- [医护账号与权限使用](docs/staff-accounts-20261118/使用与验收.md)
- [指标定义](docs/metric_definitions.md) · [钢琴设计](docs/piano_training_plan.md) · [动作依据](docs/ballet_training_rationale.md)

旧版本的测试、截图及发布记录仍保留在`docs/`，不作为当前状态重复陈述。第三方代码和媒体按各自来源及授权使用，来源信息保留在素材目录。不要提交`.env`、密钥、权重、数据库、患者录像或含真实患者资料的截图。
