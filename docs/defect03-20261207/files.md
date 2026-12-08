# 修改文件清单

相对任务开始基线`55f1c3d`。视频二进制与真实数据库不在Git中。

## 文档

- `README.md`
- `docs/defect03-20261207/README.md`
- `docs/defect03-20261207/code-review.md`
- `docs/defect03-20261207/files.md`
- `docs/defect03-20261207/implementation.md`
- `docs/defect03-20261207/plan.md`
- `docs/defect03-20261207/test-results.json`
- `docs/defect03-20261207/verification.md`

## 数据库迁移

- `backend/alembic/versions/u6c8e0f2a4b6_patient_profile.py`

## 后端源码

- `backend/app/api/integration.py`
- `backend/app/api/patients.py`
- `backend/app/db/models/patient.py`
- `backend/app/schemas/patient.py`
- `backend/app/services/patient_service.py`

## 测试

- `backend/tests/test_active_training.py`
- `backend/tests/test_defect03_patient_profile.py`
- `backend/tests/test_defect03_release.py`
- `backend/tests/test_external_login_migration.py`
- `backend/tests/test_hospital_feedback.py`
- `backend/tests/test_integration_hardening.py`
- `backend/tests/test_left_right_compare.py`
- `backend/tests/test_patient_numbers.py`
- `backend/tests/test_schema_bootstrap.py`
- `backend/tests/test_staff_migration.py`
- `backend/tests/test_staff_security.py`
- `frontend/tests/dance_courses.test.ts`
- `frontend/tests/navigation.test.ts`
- `frontend/tests/patient_edit_state.test.ts`
- `frontend/tests/patient_form_controller.test.ts`
- `frontend/tests/patient_numbers.test.ts`
- `frontend/tests/rehab_questionnaire.test.ts`
- `frontend/tests/staff.test.ts`

## 验收截图

- `docs/defect03-20261207/screenshots/after/admin-sidebar.png`
- `docs/defect03-20261207/screenshots/after/age-estimate.png`
- `docs/defect03-20261207/screenshots/after/contacts-three.png`
- `docs/defect03-20261207/screenshots/after/expert-sidebar-collapsed.png`
- `docs/defect03-20261207/screenshots/after/expert-sidebar-expanded.png`
- `docs/defect03-20261207/screenshots/after/history-collapsed.png`
- `docs/defect03-20261207/screenshots/after/history-expanded.png`
- `docs/defect03-20261207/screenshots/after/medication-not-using.png`
- `docs/defect03-20261207/screenshots/after/medication-using.png`
- `docs/defect03-20261207/screenshots/after/online-expert-collapsed.png`
- `docs/defect03-20261207/screenshots/after/online-expert-en-mobile.png`
- `docs/defect03-20261207/screenshots/after/online-new-patient.png`
- `docs/defect03-20261207/screenshots/after/patient-1366.png`
- `docs/defect03-20261207/screenshots/after/patient-1440.png`
- `docs/defect03-20261207/screenshots/after/patient-390.png`
- `docs/defect03-20261207/screenshots/after/patient-768.png`
- `docs/defect03-20261207/screenshots/after/patient-create-desktop.png`
- `docs/defect03-20261207/screenshots/after/patient-create-full.png`
- `docs/defect03-20261207/screenshots/after/patient-detail.png`
- `docs/defect03-20261207/screenshots/after/patient-en-mobile.png`
- `docs/defect03-20261207/screenshots/before/patient-form-before.png`

## 前端源码与资源清单

- `frontend/src/components/AppDownloadButton.vue`
- `frontend/src/components/NavigationIcon.vue`
- `frontend/src/dance/resources-v2.json`
- `frontend/src/i18n/en-defect03-patients.json`
- `frontend/src/i18n/en-extra.json`
- `frontend/src/i18n/index.ts`
- `frontend/src/layouts/MainLayout.vue`
- `frontend/src/pages/DanceCoursesPage.vue`
- `frontend/src/pages/ExpertChatPage.vue`
- `frontend/src/pages/PatientDetailPage.vue`
- `frontend/src/pages/PatientFormPage.vue`
- `frontend/src/pages/TrainingHubPage.vue`
- `frontend/src/patients/editState.ts`
- `frontend/src/patients/rehabQuestionnaire.ts`
- `frontend/src/types/index.ts`

## 发布脚本

- `scripts/releases/defect03-20261207/deploy.py`
- `scripts/releases/defect03-20261207/finalize_static.py`
- `scripts/releases/defect03-20261207/restore_app_media_compat.py`
- `scripts/releases/hospital-videos-20261207/deploy.py`

