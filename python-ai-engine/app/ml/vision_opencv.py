import numpy as np

from app.schemas import VisionCheckInResponse

try:
    import cv2

    CV2_AVAILABLE = True
except Exception:
    cv2 = None
    CV2_AVAILABLE = False


def verify_checkin_image(image_bytes: bytes) -> VisionCheckInResponse:
    """
    Uses OpenCV to verify an attendance check-in image sent from Laravel:
      - Decodes JPEG/PNG bytes
      - Computes Laplacian variance (sharpness/blur check)
      - Computes HSV brightness score
      - Runs Haar Cascade frontal face detection
    """
    if not CV2_AVAILABLE:
        return VisionCheckInResponse(
            face_detected=False,
            faces_count=0,
            image_quality_score=0.0,
            blur_score=0.0,
            brightness_score=0.0,
            verified=False,
            notes="OpenCV (cv2) is not installed in this Python environment.",
        )

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return VisionCheckInResponse(
            face_detected=False,
            faces_count=0,
            image_quality_score=0.0,
            blur_score=0.0,
            brightness_score=0.0,
            verified=False,
            notes="Invalid or corrupted image file.",
        )

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    blur_score = round(min(100.0, (blur_var / 150.0) * 100.0), 2)

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mean_v = float(np.mean(hsv[:, :, 2]))
    # Ideal brightness centered around 130/255
    brightness_score = round(max(0.0, 100.0 - abs(mean_v - 130.0) * 0.75), 2)

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))
    faces_count = int(len(faces))
    face_detected = faces_count > 0

    quality_score = round(blur_score * 0.5 + brightness_score * 0.5, 2)
    verified = face_detected and faces_count == 1 and quality_score >= 35.0

    if not face_detected:
        notes = "No face detected in check-in photo."
    elif faces_count > 1:
        notes = f"Multiple faces ({faces_count}) detected; single employee expected."
    elif quality_score < 35.0:
        notes = "Image is too blurry or poorly lit for reliable verification."
    else:
        notes = "Single face detected with acceptable image clarity and lighting."

    h, w = img.shape[:2]
    return VisionCheckInResponse(
        face_detected=face_detected,
        faces_count=faces_count,
        image_quality_score=quality_score,
        blur_score=blur_score,
        brightness_score=brightness_score,
        verified=verified,
        notes=notes,
        metadata={"width": w, "height": h, "laplacian_variance": round(blur_var, 2)},
    )
