"""Extra capture gate for new App uploads; existing Web measurements unchanged."""
import math
from app.ml.pose.analyzer import REQUIRES_LEGS,REQUIRES_TRUNK,LEG_JOINTS,TRUNK_JOINTS
from app.ml.pose.landmarks import CORE_JOINTS,MIN_LANDMARK_VISIBILITY
from app.ml.pose.metrics import ANALYSIS_CONFIG


def apply_capture_bounds(outcome,series):
    joints=LEG_JOINTS if outcome.exercise_key in REQUIRES_LEGS else TRUNK_JOINTS if outcome.exercise_key in REQUIRES_TRUNK else CORE_JOINTS
    def visible(frame):
        if frame is None or any(i>=len(frame) for i in joints):return False
        return all(math.isfinite(frame[i].x) and math.isfinite(frame[i].y) and
            0<=frame[i].x<=1 and 0<=frame[i].y<=1 and
            frame[i].visibility is not None and frame[i].visibility>=MIN_LANDMARK_VISIBILITY
            for i in joints)
    ratio=sum(visible(frame) for frame in series.frames)/len(series.frames) if series.frames else 0
    threshold=float(ANALYSIS_CONFIG['min_valid_frame_ratio'])
    outcome.quality.update(app_capture_gate_version='app-in-frame-v1',app_required_body_in_frame_ratio=ratio,
        app_required_body_in_frame_threshold=threshold)
    if ratio<threshold and 'APP_BODY_OUT_OF_FRAME' not in outcome.gate_failures:
        outcome.gate_failures.append('APP_BODY_OUT_OF_FRAME')
        outcome.warnings.append('目标身体部位未完整入镜，请调整镜头后重新录制。')
