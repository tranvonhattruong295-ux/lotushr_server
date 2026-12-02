import base64
from pathlib import Path
import cv2
import numpy as np

MODELS_DIR = Path(__file__).resolve().parent.parent / "ai_models"
YUNET_PATH = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
SFACE_PATH = MODELS_DIR / "face_recognition_sface_2021dec.onnx"

SFACE_COSINE_THRESHOLD = 0.363

_detector = None
_recognizer = None


def _get_models():
    global _detector, _recognizer
    if _detector is None:
        if not YUNET_PATH.exists():
            raise RuntimeError(f"Thiếu file model nhận diện: {YUNET_PATH}")
        _detector = cv2.FaceDetectorYN.create(
            str(YUNET_PATH),
            "",
            (320, 320),
            score_threshold=0.60,
            nms_threshold=0.3,
            top_k=5000,
        )
    if _recognizer is None:
        if not SFACE_PATH.exists():
            raise RuntimeError(f"Thiếu file model trích xuất khuôn mặt: {SFACE_PATH}")
        _recognizer = cv2.FaceRecognizerSF.create(str(SFACE_PATH), "")
    return _detector, _recognizer


def decode_base64_to_bgr(data_url: str) -> np.ndarray:
    if not data_url:
        raise ValueError("Dữ liệu ảnh trống. Vui lòng bật camera và thử lại.")
    encoded = data_url.split(",", 1)[1] if "," in data_url else data_url
    try:
        raw_bytes = base64.b64decode(encoded)
    except Exception as exc:
        raise ValueError("Không thể giải mã dữ liệu ảnh chụp từ camera.") from exc

    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise ValueError("Ảnh chụp không hợp lệ hoặc bị hỏng.")
    return image


def _check_image_quality(image: np.ndarray) -> None:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    brightness = float(np.mean(gray))
    if brightness < 45.0:
        raise ValueError(
            "Ánh sáng quá yếu (hình ảnh bị tối). Vui lòng bật thêm đèn hoặc hướng mặt về phía nguồn sáng."
        )
    if brightness > 235.0:
        raise ValueError(
            "Ánh sáng quá chói hoặc bị ngược sáng. Vui lòng điều chỉnh góc ngồi tránh đèn chiếu thẳng."
        )

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if blur_score < 20.0:
        raise ValueError(
            "Hình ảnh bị mờ hoặc nhòe. Vui lòng giữ yên đầu và kiểm tra lại ống kính camera."
        )


def extract_face_embedding(data_url: str) -> tuple[list[float], float]:
    image = decode_base64_to_bgr(data_url)
    _check_image_quality(image)

    detector, recognizer = _get_models()
    h, w = image.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(image)

    if faces is None or len(faces) == 0:
        raise ValueError(
            "Không phát hiện khuôn mặt trong khung hình. Vui lòng nhìn thẳng vào giữa camera và đảm bảo không bị che khuất."
        )

    sorted_faces = sorted(faces, key=lambda f: float(f[2] * f[3]), reverse=True)
    best_face = sorted_faces[0]
    face_w, face_h = float(best_face[2]), float(best_face[3])
    confidence = float(best_face[-1])

    if len(sorted_faces) > 1:
        second_area = float(sorted_faces[1][2] * sorted_faces[1][3])
        if second_area > (face_w * face_h) * 0.45:
            raise ValueError(
                "Phát hiện nhiều hơn 1 khuôn mặt trong khung hình. Vui lòng chỉ để một mình bạn trước camera."
            )

    if face_w < w * 0.14 or face_h < h * 0.18:
        raise ValueError(
            "Khuôn mặt quá nhỏ (bạn đang đứng quá xa camera). Vui lòng đưa mặt lại gần hơn."
        )

    if confidence < 0.80:
        raise ValueError(
            "Khuôn mặt chưa thấy rõ (có thể bị nghiêng mặt, đeo khẩu trang/kính râm hoặc thiếu sáng). Vui lòng nhìn thẳng vào camera."
        )

    aligned = recognizer.alignCrop(image, best_face)
    feature = recognizer.feature(aligned)

    embedding = feature.flatten().astype(float).tolist()
    return embedding, confidence


def compare_embeddings(
    registered_embedding: list[float], live_embedding: list[float]
) -> tuple[bool, float, float]:
    _, recognizer = _get_models()
    vec_a = np.asarray(registered_embedding, dtype=np.float32).reshape(1, -1)
    vec_b = np.asarray(live_embedding, dtype=np.float32).reshape(1, -1)

    cosine_score = float(
        recognizer.match(vec_a, vec_b, cv2.FaceRecognizerSF_FR_COSINE)
    )
    matched = cosine_score >= SFACE_COSINE_THRESHOLD

    if matched:
        similarity = min(
            99.9,
            75.0 + ((cosine_score - SFACE_COSINE_THRESHOLD) / (0.85 - SFACE_COSINE_THRESHOLD)) * 24.9,
        )
    else:
        similarity = max(0.0, (cosine_score / SFACE_COSINE_THRESHOLD) * 74.0)

    return matched, round(similarity, 1), round(cosine_score, 4)
