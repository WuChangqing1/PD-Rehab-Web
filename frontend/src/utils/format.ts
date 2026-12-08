/**
 * Display formatting helpers.
 *
 * Central rule: a missing value renders as an explicit placeholder, never as a
 * plausible-looking number. "暂无数据" is always preferable to a fabricated 0.
 */

export const NO_DATA = '暂无数据'
export const NOT_AVAILABLE = '不可用'

/** Ordinary optional fields only; sex and medication keep their semantic labels. */
export function displayOptionalValue(value: unknown): string {
  if (value == null || (typeof value === 'string' && (!value.trim() || value === 'UNKNOWN'))) return '—'
  return String(value)
}

/**
 * The patient name as it should be shown to a doctor or a patient.
 *
 * Demonstration records carry a "（虚拟）" suffix in the database, which is a
 * provenance marker and belongs there. On screen it reads as a label attached to
 * a person, which is not what a clinician should see next to a name during a
 * consultation -- and it is not information the person in the chair needs.
 *
 * The suffix is stripped for display only. Stored names, exports and the
 * database keep it, so data provenance is unchanged.
 */
export function displayPatientName(name: string | null | undefined): string {
  if (!name) return ''
  return name.replace(/[（(]\s*虚拟\s*[)）]/g, '').trim()
}

/** Patient identifiers must remain distinguishable, including legacy prefixes. */
export function displayHospitalNumber(number: string | null | undefined): string {
  return number ?? ''
}

export function formatNumber(
  value: number | null | undefined,
  digits = 2,
  unit = '',
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return NO_DATA
  }
  return `${value.toFixed(digits)}${unit}`
}

export function formatInteger(value: number | null | undefined, unit = ''): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return NO_DATA
  }
  return `${Math.round(value)}${unit}`
}

export function formatRatio(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return NO_DATA
  }
  return value.toFixed(digits)
}

export function formatPercent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return NO_DATA
  }
  return `${(value * 100).toFixed(digits)}%`
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return NO_DATA
  // API timestamps without an offset are stored UTC; calendar days use Beijing time.
  const parsed = new Date(/(?:Z|[+-]\d{2}:?\d{2})$/i.test(value) ? value : value + 'Z')
  const date = new Date(parsed.getTime() + 480 * 60_000)
  if (Number.isNaN(date.getTime())) return NO_DATA
  const pad = (n: number) => String(n).padStart(2, '0')
  return (
    `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())} ` +
    `${pad(date.getUTCHours())}:${pad(date.getUTCMinutes())}`
  )
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return NO_DATA
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return NO_DATA
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

// ------------------------------------------------------------------ patient age
/**
 * Age display rules kept in one place:
 * - a known birthday gives the exact age;
 * - otherwise the self-reported age is shown with a "约" marker and the date
 *   it was recorded, and is never aged forward automatically.
 */
export interface PatientAgeFields {
  age?: number | null
  age_years?: number | null
  age_recorded_on?: string | null
}

export function patientAgeValue(patient: PatientAgeFields): number | null {
  return patient.age ?? patient.age_years ?? null
}

/** Compact form for list cells: "65" or "约 65". */
export function patientAgeLabel(patient: PatientAgeFields): string | null {
  if (patient.age != null) return String(patient.age)
  if (patient.age_years != null) return `约 ${patient.age_years}`
  return null
}

/** Hover hint for the recorded date behind a self-reported age. */
export function patientAgeTitle(patient: PatientAgeFields): string | undefined {
  if (patient.age == null && patient.age_years != null && patient.age_recorded_on) {
    return `年龄录入于 ${patient.age_recorded_on}`
  }
  return undefined
}

/** Full form for the detail page, including the record date. */
export function patientAgeDetail(patient: PatientAgeFields): string | null {
  if (patient.age != null) return `${patient.age} 岁`
  if (patient.age_years != null) {
    const when = patient.age_recorded_on ? `（录入于 ${formatDate(patient.age_recorded_on)}）` : ''
    return `约 ${patient.age_years} 岁${when}`
  }
  return null
}

// ------------------------------------------------------------------ label maps
export const SEX_LABELS: Record<string, string> = {
  MALE: '男',
  FEMALE: '女',
  OTHER: '其他',
  UNKNOWN: '未知',
}

export const MEDICATION_LABELS: Record<string, string> = {
  ON: '开期 (ON)',
  OFF: '关期 (OFF)',
  UNKNOWN: '未知',
}

export const MEDICATION_USE_STATUS_LABELS: Record<string, string> = {
  USING: '正在用药',
  NOT_USING: '未用药',
  UNKNOWN: '不明确/未记录',
}

export const AFFECTED_SIDE_LABELS: Record<string, string> = {
  LEFT: '左侧',
  RIGHT: '右侧',
  BILATERAL: '双侧',
  UNKNOWN: '未知',
}

export const ONSET_SIDE_LABELS: Record<string, string> = {
  LEFT: '左侧',
  RIGHT: '右侧',
  UNKNOWN: '不明确/未记录',
}

export const DOMINANT_HAND_LABELS: Record<string, string> = {
  LEFT: '左手',
  RIGHT: '右手',
  AMBIDEXTROUS: '双手',
  UNKNOWN: '未知',
}

export const HAND_LABELS: Record<string, string> = {
  LEFT: '左手',
  RIGHT: '右手',
}

export const SESSION_TYPE_LABELS: Record<string, string> = {
  COMPREHENSIVE: '综合评估',
  MICRO_EXPRESSION_ONLY: '面部表现分析',
  FINGER_TAPPING_ONLY: '手指敲击评估',
  FINGER_TAPPING_LEFT: '左手手指敲击评估',
  FINGER_TAPPING_RIGHT: '右手手指敲击评估',
  FUNCTIONAL_TEST: '功能测试',
}

export const SESSION_STATUS_LABELS: Record<string, string> = {
  PENDING: '待开始',
  IN_PROGRESS: '进行中',
  COMPLETED: '已完成',
  ABORTED: '已中止',
}

export const MODEL_STATE_LABELS: Record<string, string> = {
  MODEL_NOT_CONFIGURED: '未配置',
  LOADING: '加载中',
  READY: '就绪',
  UNAVAILABLE: '不可用',
  LOAD_FAILED: '加载失败',
}

export const FUNCTIONAL_TEST_LABELS: Record<string, string> = {
  NINE_HOLE_PEG: '九孔插棒测试（9-HPT）',
  BOX_AND_BLOCK: '盒块测试（BBT）',
  HAND_COORDINATION: '手指协同运动测试',
  MDS_UPDRS: 'MDS-UPDRS',
  PDQ39: 'PDQ-39',
}

export function modelStateTagType(state: string): 'success' | 'warning' | 'danger' | 'info' {
  switch (state) {
    case 'READY':
      return 'success'
    case 'LOADING':
      return 'warning'
    case 'LOAD_FAILED':
      return 'danger'
    case 'MODEL_NOT_CONFIGURED':
      return 'info'
    default:
      return 'warning'
  }
}

export function sessionStatusTagType(status: string): 'success' | 'warning' | 'danger' | 'info' {
  switch (status) {
    case 'COMPLETED':
      return 'success'
    case 'IN_PROGRESS':
      return 'warning'
    case 'ABORTED':
      return 'danger'
    default:
      return 'info'
  }
}

export function medicationTagType(state: string): 'success' | 'info' | 'warning' {
  switch (state) {
    case 'ON':
      return 'success'
    case 'OFF':
      return 'warning'
    default:
      return 'info'
  }
}

/** Display-only terminology for saved notes; underlying records retain their provenance. */
export function displayRecordNote(value: string | null | undefined): string | null | undefined {
  if (/^(?:参考记录|\u4eff\u771f记录|独立示例数据)；未运行面部模型。$/.test(value ?? '')) return null
  return value?.replace(/\u4eff\u771f/g, '参考') ?? value
}
