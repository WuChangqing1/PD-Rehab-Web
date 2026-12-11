import unifiedFollowup from './en-unified-followup.json'
import mobileMetrics from './en-mobile-metrics.json'
import { ref } from 'vue'
import { createTranslator, normalizeLocale, persistLocale, readLocale, type Locale } from './core'
import general from './en-general.json'
import piano from './en-piano.json'
import patients from './en-patients.json'
import extra from './en-extra.json'
import errors from './en-errors.json'
import dynamic from './en-dynamic.json'
import models from './en-models.json'
import registration from './en-registration.json'
import staff from './en-staff.json'
import hospital from './en-hospital.json'
import asr from './en-asr.json'
import defect03Patients from './en-defect03-patients.json'

function storage(): Storage | undefined { try { return typeof localStorage === 'undefined' ? undefined : localStorage } catch { return undefined } }
export const locale = ref<Locale>(readLocale(storage()))
const translate = createTranslator({ ...general, ...piano, ...patients, ...extra, ...errors, ...dynamic, ...models, ...registration, ...staff, ...hospital, ...asr, ...defect03Patients, ...mobileMetrics, ...unifiedFollowup,
  '康复视频课程': 'Rehabilitation videos', '浏览康复课程': 'Browse rehabilitation videos', '面部、颈部、上肢、手部、下肢等康复视频。': 'Exercises for the face, neck, arms, hands and lower limbs.',
  'App下载': 'Download App',
  '、': ', ', '语言': 'Language', '切换为英文': 'Switch to English', '切换为中文': 'Switch to Chinese',
})
export function t(value: unknown): string { return translate(value, locale.value) }
export function setLocale(value: unknown): void {
  locale.value = normalizeLocale(value)
  persistLocale(storage(), locale.value)
  if (typeof document !== 'undefined') document.documentElement.lang = locale.value === 'en' ? 'en' : 'zh-CN'
}
export function pageTitle(title: unknown): string { return title ? `${t(title)} · ${t('帕琴律动')}` : t('帕琴律动') }
