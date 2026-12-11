# Paqin Rhythm · 帕琴律动

**A Parkinson’s digital rehabilitation Web platform for healthcare workflows, sharing a backend with the Qinban Android App.**

[简体中文](README.md) · **English**

[Live platform](https://ccqspace.site/pd-rehab/) · [Download Android App](https://ccqspace.site/pd-rehab/assets/app-releases/0.1.75-77/qinban-0.1.75-android-universal.apk) · [Setup and user guide (Chinese)](运行与使用说明.md) · [App repository](https://github.com/CapriChris/PianoForParkinson)

Patient records, video-assisted assessments, rhythm and movement training, follow-up reports, and synchronized App records use a shared patient context. The interface supports Chinese and English. Patient names, medical histories, clinical notes, and original records remain in their original language.

> Supports assessment assistance, rehabilitation record keeping, and research demonstrations. It does not replace diagnosis, validated clinical scales, or healthcare judgment. Ready models, passing tests, and example charts do not establish clinical effectiveness.

![English login and App download](docs/images/readme-20261210/login-en.png)

## Features

| Module | Available functionality |
| --- | --- |
| Patient records | Server-assigned identifiers; demographics and reported age; onset/affected side; medication use and ON/OFF status; symptoms, multiple emergency contacts, medical history, rehabilitation questionnaire, and concurrent-edit checks |
| Assessment center | Comprehensive assessment, facial-expression analysis, and finger tapping; historical results; video capture/upload, quality checks, and persisted results |
| Piano and guided songs | 14 exercise entries, segmented demonstrations and imitation, countdowns, letter/touch prompts, distinct left/right colors, event capture, and task-specific metrics |
| Movement training | Five ballet-derived exercises, supported seated/standing modes, video capture, and pose/movement metrics |
| Rehabilitation videos | Eight hospital-provided videos, with lessons 1–5 in order; both interface languages expose the same catalogue |
| Follow-up and reports | Calendar, daily activity, comparable trends, reports, synchronized App records, plan progress, and metric details |
| Cross-client video | Authorized playback/download of App facial recordings; finger/pose upload tasks, queueing, cancellation, and result readback |
| AI rehabilitation Q&A | Platform and rehabilitation knowledge assistance, post-training questions, Enter to send and Shift+Enter for a new line; configurable streaming speech-to-text |
| Accounts and access | Healthcare registration applications, administrator approval, doctor/nurse permissions, and patient-level authorization; phone registration for App patients |

The Web application primarily serves healthcare staff. Patient phone registration does not open a patient Web dashboard. Staff administration, clinical opinions, deletion, and recording operations retain role, patient-access, and record-ownership checks.

## Screenshots

Captured from the **current source in a local isolated environment on December 10, 2026**. Records and metrics use fictional test fixtures, never production patient data. These images are interface examples, not evidence of treatment benefit or model accuracy. Local model configuration may differ from production.

### Patient records and assessments

![Patient form and grouped demographic fields](docs/images/readme-20261210/patient-form-en.png)

![Assessment center](docs/images/readme-20261210/assessment-en.png)

### Hospital rehabilitation videos

![Hospital rehabilitation video catalogue](docs/images/readme-20261210/courses-en.png)

The Web viewing page plays videos without automatically saving a patient training session. App practice records separately track observed playback and coverage; video coverage is not movement quality.

### Synchronized App metrics

![App metric trends](docs/unified-followup-20261211/screenshots/report-en.png)

Open **Follow-up and reports → Select a patient → Training calendar / Trend analysis / Summary report**. Web and App activities share these three views, with an optional source filter. Plans and all-history lookup are retained inside the report. Filter by task, record type, date, version, source, and comparison conditions. Original App payloads are preserved. Missing values do not become zero, and incompatible sources/conditions/versions are not joined into a trend. Incoming records refresh through polling; browsing history retains its position.

## Android download and updates

The current Web download is **Qinban 0.1.75, build 77**, the upstream universal prerelease APK for ARM64, ARMv7, and x86_64.

- [Same-origin APK](https://ccqspace.site/pd-rehab/assets/app-releases/0.1.75-77/qinban-0.1.75-android-universal.apk)
- [Full APK update manifest](https://ccqspace.site/pd-rehab/assets/app-releases/latest-android.json)
- [Upstream GitHub release](https://github.com/CapriChris/PianoForParkinson/releases/tag/v0.1.75)
- [Artifact checks, cache policy, and rollback record (Chinese)](docs/app-release-0.1.75-20261209/README.md)

Apps that include the updater can use **Settings → About this version → Check for updates**. Older builds without it first require a manual upgrade. Package identity, certificate, and build number were verified; **physical-device upgrade and data-retention acceptance remain outstanding**. This is a full APK update, not a Shorebird code patch.

## Local setup

Requires **Python 3.11, Node.js 22.12 or newer, and npm**. SQLite supports local development. The backend uses FastAPI, SQLAlchemy, and Alembic; the frontend uses Vue 3, TypeScript, Vite, Element Plus, and ECharts.

Windows PowerShell, starting in a new directory:

```powershell
git clone https://github.com/WuChangqing1/PD-Rehab-Web.git
cd PD-Rehab-Web
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit the root `.env`: configure a unique `JWT_SECRET` and your local `BOOTSTRAP_ADMIN_USERNAME` and `BOOTSTRAP_ADMIN_PASSWORD`. Keep existing configurations and databases intact. Bootstrap accounts are created only when there are no staff users; changing an environment variable does not reset an existing password.

Backend terminal:

```powershell
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another terminal, from the repository root:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open `http://127.0.0.1:5173` and sign in with your local account. API documentation is at `http://127.0.0.1:8000/docs`; health and model status are `/api/system/health` and `/api/system/models`. If a port is occupied, configure `VITE_DEV_BACKEND` so requests do not reach a different project.

Dependency installation requires network access. Cameras and microphones require HTTPS or localhost, browser permissions, and suitable hardware. Audio playback requires a user gesture. See the [detailed setup, login, device, and test guide (Chinese)](运行与使用说明.md).

## Models and interpretation boundaries

Patient databases, uploaded videos, model weights, private model source, and provider credentials are not included. Basic pages can run without every model; actual video inference requires separately configured resources. Missing resources produce explicit availability/error states, never fabricated results.

| Capability | Configuration and limits |
| --- | --- |
| Facial expressions | Configure CausalNet weights, preprocessing, and dependencies separately. Candidate spotting, keyframe review/adjustment, and three-class outputs are supported; class scores are not disease probabilities. See [integration](docs/causalnet-integration.md) and [automatic keyframes](docs/auto-face-keyframes.md). |
| Finger tapping | Requires the analysis implementation, MediaPipe hand resources, valid video, and quality gates. New single-hand App sessions preserve existing two-hand assessment rules. |
| Pose | Requires MediaPipe pose resources. New App captures check whether the task’s required body parts are in frame. Quality rejection is not a valid low score. |
| Legacy MicroFlow-DA | Compatibility integration remains; its temporal-branch limitation is documented in the [integration notes](docs/microflow_integration.md). Do not assume all model options are ready. |
| Q&A and speech | Configure the language-model and ASR providers separately. Credentials stay in private backend configuration. Actual patient speech and Sichuan/Chongqing dialect performance require dedicated validation. |

Ordinary keyboards/touchscreens do not reliably measure physical force or anatomical finger identity. Valid personal baselines require genuine input and quality checks; queries use `is_active=True`. Supplemental common timing does not overwrite native App scores. Matching metric names alone do not establish comparable units, denominators, versions, or capture conditions.

## Exercise catalogue

| Piano identifier | Task |
| --- | --- |
| `GUIDED_SONG` | Segmented demonstration, imitation, and guided song practice |
| `SINGLE_KEY_RHYTHM` | Single-key rhythm; `SFT_CUE_SYNC` is an auditory-cue variant, not an additional catalogue entry |
| `ALTERNATING_HANDS` | Alternating left/right task mappings |
| `MAPPED_SEQUENCE` | Mapped key sequence |
| `FOLLOW_THE_BEAT` | Beat synchronization |
| `MEMORY_RHYTHM` | Rhythm recall |
| `CFT_RHYTHM_HOLD` | Rhythm maintenance with reduced cues |
| `BIMANUAL_SYNC` | Simultaneous two-key responses |
| `ACCENT_GROUPING` | Accent grouping, not force measurement |
| `TEMPO_RAMP` | Changing-tempo practice |
| `HOLD_RELEASE` | Press, hold, and release timing |
| `BIMANUAL_OFFSET` | Offset two-hand rhythms |
| `REVERSE_SEQUENCE` | Reverse-order sequence |
| `GO_NO_GO` | Selective response and inhibition |

| Movement identifier | Exercise |
| --- | --- |
| `BALLET_PORT_DE_BRAS` | Port de bras |
| `BALLET_FIRST_POSITION` | First-position hold |
| `BALLET_TENDU` | Tendu, with an applicable seated adaptation |
| `BALLET_DEMI_PLIE` | Supported shallow knee bend; seated mode is not supported |
| `BALLET_WEIGHT_SHIFT` | Rhythmic weight shift |

## Tests and release evidence

```powershell
npm --prefix frontend test
npm --prefix frontend run build
# In backend/, with the Python environment activated:
python -m pytest tests -o addopts='' -q -rs
```

Subpath production build:

```powershell
$env:VITE_BASE = '/pd-rehab/'
npm --prefix frontend run build -- --outDir dist-under-path
Remove-Item Env:VITE_BASE
```

The frontend suite contains **447 passing tests**, rerun for this README update. The latest recorded full backend run is dated December 11, 2026: 692 passed and two optional external-source checks skipped. The unified follow-up release ran the complete backend suite. See the [cross-client verification record](docs/metric-alignment-20261209/verification.md).

Viewport checks do not replace touch-device testing. Exercise `hover: none` branches on real devices or with DevTools `setTouchEmulationEnabled`. Android camera permissions, upgrade retention, and clinical performance require separate acceptance. Back up databases and rehearse migrations in isolation; never clear a database or overwrite newer records to resolve compatibility issues.

## Routes

Prefix these routes with `/pd-rehab` for the hosted subpath deployment.

```text
/login                                  Login and App download
/register/staff                         Healthcare registration application
/register/phone                         Patient phone registration
/dashboard                              Dashboard
/patients                               Patient records
/assessment                             Assessment center
/assessment/micro-expression            Facial-expression analysis
/assessment/finger-tapping              Finger tapping
/training/piano                         Piano training
/training/piano/guided-song              Guided songs
/training/dance                         Hospital rehabilitation videos
/training/movement                      Movement training
/follow-up                              Follow-up and reports
/expert                                 AI rehabilitation Q&A
/staff                                  Staff administration, permission-dependent
/system/model-status                    System status
```

The system-status page has no navigation entry. The hidden functional-test placeholder is not a completed assessment module.

## Repository and handoff

```text
frontend/        Vue pages, interaction, localization, charts, and frontend tests
backend/         APIs, access control, data models, model adapters, and tests
backend/alembic/  Incremental database migrations
deploy/          Project-specific deployment configuration
scripts/         Utilities and scoped release scripts
docs/            Metrics, handoffs, screenshots, verification, and rollback records
```

Detailed engineering documents below are currently in Chinese:

- [Unified follow-up usage and verification](docs/unified-followup-20261211/README.md)
- [App teammate handoff and step-by-step acceptance](docs/metric-alignment-20261209/给App同学-本轮改动与测试交接-20261209.md)
- [Web/App metric contracts and source inventory](docs/metric-alignment-20261209/README.md)
- [Patient form and navigation fixes](docs/defect03-20261207/README.md)
- [Hospital feedback and compatibility review](docs/hospital-feedback-pr3-20261127.md)
- [Healthcare accounts and permissions](docs/staff-accounts-20261118/使用与验收.md)
- [Metric definitions](docs/metric_definitions.md) · [Piano design](docs/piano_training_plan.md) · [Movement rationale](docs/ballet_training_rationale.md)

Historical tests, screenshots, and release records remain in `docs/`; they are not repeated as current claims. Third-party code and media retain their own source and usage terms. Never commit credentials, `.env` files, model weights, patient databases/videos, or screenshots containing real patient information.
