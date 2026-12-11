import type {MobileMetricRecord} from './mobileMetrics.ts'
import type { AssessmentSession, FingerTappingResult, PianoSession, PoseSession } from '../types/index.ts'

export interface GuidedTrainingSummary {
  id:string; patient_id:string; status:string; started_at:string; completed_at:string|null
  source:string; song_id:string|null; selected_hand:string|null; difficulty:string|null; bpm:number|null
  segment_1_bpm:number|null; segment_2_bpm:number|null
  metrics:Record<string,number|string|boolean|null>; version:string|null
}
export interface FollowUpData {
  patient_id:string; start_date:string; end_date:string; offset_minutes:number; is_showcase:boolean
  exercise_names:Record<string,string>
  assessments:AssessmentSession[]; tapping:FingerTappingResult[]; piano:PianoSession[]; pose:PoseSession[]
  guided:GuidedTrainingSummary[]
  external?:ExternalActivitySummary[];app_session_ids?:string[]
}

export interface ExternalActivitySummary {
 id:string;source_record_id:string;record_type:string;category:'piano'|'guided'|'dance'|'other';status:string;completed:boolean
 at:string|null;received_at:string;source:string;task_id:string|null;metric_record:MobileMetricRecord|null
}
