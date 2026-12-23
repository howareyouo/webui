"""Face detection (mediapipe) and yaw/multi-face checking (InsightFace)."""

from pathlib import Path

import numpy as np

INSIGHTFACE_ROOT = str(Path(__file__).resolve().parents[2] / "models" / "insightface")


def make_detector():
    import mediapipe as mp
    return mp.solutions.face_detection.FaceDetection(
        model_selection=1, min_detection_confidence=0.5)


def make_pose_checker(model):
    if model == "off":
        return None
    try:
        from insightface.app import FaceAnalysis
    except ImportError:
        print("[pose] insightface missing, pose filter disabled")
        return None
    app = FaceAnalysis(name=model, root=INSIGHTFACE_ROOT, providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(640, 640), det_thresh=0.4)
    return app


def face_pose(app, im):
    faces = app.get(np.asarray(im)[:, :, ::-1])
    if not faces:
        return None
    face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    return abs(float(face.pose[1])), len(faces)


def detect_faces(im, detector):
    res = detector.process(np.asarray(im))
    if not res.detections:
        return []
    w, h = im.size
    faces = []
    for det in res.detections:
        bb = det.location_data.relative_bounding_box
        x0 = max(0.0, bb.xmin) * w
        y0 = max(0.0, bb.ymin) * h
        x1 = min(1.0, bb.xmin + bb.width) * w
        y1 = min(1.0, bb.ymin + bb.height) * h
        faces.append((x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2))
    faces.sort(reverse=True)
    return faces
