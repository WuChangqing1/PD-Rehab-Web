from app.ml.pose.landmarks import Landmark,PoseSeries
from app.ml.pose.analyzer import PoseOutcome
from app.services.mobile_pose_quality import apply_capture_bounds


def test_offscreen_body_cannot_be_accepted_from_visibility_alone():
    frame=[Landmark(.5,-.5,0,1,1) for _ in range(33)]
    series=PoseSeries(30,640,480,2,[frame,frame])
    outcome=PoseOutcome('BALLET_PORT_DE_BRAS',{'unchanged':1},{})
    apply_capture_bounds(outcome,series)
    assert not outcome.accepted
    assert outcome.metrics=={'unchanged':1}
    assert 'APP_BODY_OUT_OF_FRAME' in outcome.gate_failures


def test_visible_in_frame_body_preserves_existing_outcome():
    frame=[Landmark(.5,.5,0,1,1) for _ in range(33)]
    series=PoseSeries(30,640,480,2,[frame,frame])
    outcome=PoseOutcome('BALLET_PORT_DE_BRAS',{}, {})
    apply_capture_bounds(outcome,series)
    assert outcome.accepted
    assert outcome.quality['app_required_body_in_frame_ratio']==1
