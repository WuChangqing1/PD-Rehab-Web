# 缺陷03执行计划

**目标**：完成九项缺陷，保护历史数据和跨端兼容。
**架构**：复用Vue表单、差异PATCH和现有服务；新增患者联系人子表及可空症状列。
**规格**：产品经理《帕金森-康复平台-缺陷03.pdf》及本次用户详细执行要求；决策见implementation.md。

## 全局约束
不改模型、训练算法、APK及权限；不删除旧枚举/字段/迁移；新字段必须真实持久化；未知临床值不推测；所有新增文案双语。

## 任务1：后端与迁移
- [x] 在backend/tests补充联系人、症状、旧字段兼容、空值、冲突、性别和姓名校验测试，先见失败再实现。
- [x] backend/app/db/models/patient.py新增symptom_description与联系人关系；schemas/patient.py新增emergency_contacts结构。
- [x] patient_service.py同一事务持久化、版本检查；兼容第一联系人映射；integration.py字段白名单和旧客户端路径审查。
- [x] 新Alembic revision，历史单联系人按原文迁移、不猜关系。验证空库与旧库升级，测试通过后独立提交。

## 任务2：档案表单与详情
- [x] editState.ts深快照、深比较、姓名性别校验、年龄和生日纯函数；对应patient_edit_state等测试先失败再实现。
- [x] PatientFormPage.vue基本信息三行、联系人列表、症状、用药条件、五段病史、其他训练描述、备注标题。
- [x] rehabQuestionnaire.ts兼容V1扩展描述，未知文本保留、不重序列化无关修改；详情页展示全部新增字段。
- [x] TypeScript类型和i18n完整；表单不发送隐藏药物的改动，不清空原值。测试通过后独立提交。

## 任务3：导航与下载
- [x] MainLayout.vue增加expert菜单、高亮；NavigationIcon.vue增加staff/expert SVG。
- [x] AppDownloadButton.vue compact仅图标，title/aria-label保留，原APKURL不变。
- [x] 导航/组件回归测试、角色验证；提交。

## 任务4：验收与发布
- [x] npm run test / npm run build、相关pytest；新库与旧库隔离迁移。
- [x] 真实浏览器持久化、3联系人增改删、历史性别/问卷、脏表单取消、权限、双语、1440/1366/768/390布局。
- [x] 脱敏截图、测试结果和逐项验收表；独立代码审查。
- [x] 生产受保护副本演练、数据库在线备份、加法迁移、仅目标服务发布；线上只读验证与其他服务基线对比。
- [x] main推送、README和回滚说明更新。

## 重点失败场景
旧客户端只写第一联系人不应抹掉其他联系人；联系人清空与未提交不同；问卷未知字段/尾随文本完整保留；年龄0与生日闰年和时区；隐藏药物不能当当前用药展示。
