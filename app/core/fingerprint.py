import numpy as np
import cv2
from skimage.morphology import skeletonize
from fastapi import HTTPException
from scipy.spatial.distance import cdist


def preprocess_fingerprint(image_bytes: bytes) -> np.ndarray:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)

    if img is None:
        raise HTTPException(status_code=400, detail="Invalid fingerprint image")

    # Resize for consistency
    img = cv2.resize(img, (256, 256))

    # Contrast enhancement
    img = cv2.equalizeHist(img)

    # Mild blur to suppress noise
    img = cv2.GaussianBlur(img, (3, 3), 0)

    # Adaptive threshold to binary ridges
    binary = cv2.adaptiveThreshold(
        img,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        15,
        5
    )

    # Small morphology cleanup
    kernel = np.ones((3, 3), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

    return binary


def skeletonize_fingerprint(binary: np.ndarray) -> np.ndarray:
    # skimage expects boolean
    skel = skeletonize(binary > 0)
    return skel.astype(np.uint8)


def crossing_number(neighborhood: np.ndarray) -> int:
    """
    neighborhood is 3x3 around a ridge pixel.
    Uses 8-neighbor crossing number.
    """
    p = [
        neighborhood[0, 1],  # p1
        neighborhood[0, 2],  # p2
        neighborhood[1, 2],  # p3
        neighborhood[2, 2],  # p4
        neighborhood[2, 1],  # p5
        neighborhood[2, 0],  # p6
        neighborhood[1, 0],  # p7
        neighborhood[0, 0],  # p8
    ]
    cn = 0
    for i in range(8):
        cn += abs(int(p[i]) - int(p[(i + 1) % 8]))
    return cn // 2


def extract_minutiae_points(skel: np.ndarray):
    """
    Returns ridge endings and bifurcations using crossing number:
    CN=1 -> ending
    CN=3 -> bifurcation
    """
    endings = []
    bifurcations = []

    h, w = skel.shape

    # avoid borders
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if skel[y, x] != 1:
                continue

            n = skel[y - 1:y + 2, x - 1:x + 2]
            cn = crossing_number(n)

            if cn == 1:
                endings.append((x, y))
            elif cn == 3:
                bifurcations.append((x, y))

    return endings, bifurcations


def remove_spurious_minutiae(points, border=10, min_distance=10, image_shape=(256, 256)):
    """
    Remove minutiae near borders and near-duplicates.
    """
    if not points:
        return []

    w, h = image_shape[1], image_shape[0]
    filtered = []

    # border filter
    for x, y in points:
        if x < border or y < border or x >= w - border or y >= h - border:
            continue
        filtered.append((x, y))

    # distance filter
    final_points = []
    for p in filtered:
        keep = True
        for q in final_points:
            if np.hypot(p[0] - q[0], p[1] - q[1]) < min_distance:
                keep = False
                break
        if keep:
            final_points.append(p)

    return final_points


def extract_fingerprint_template(image_bytes: bytes) -> np.ndarray:
    binary = preprocess_fingerprint(image_bytes)
    skel = skeletonize_fingerprint(binary)

    endings, bifurcations = extract_minutiae_points(skel)
    endings = remove_spurious_minutiae(endings, image_shape=skel.shape)
    bifurcations = remove_spurious_minutiae(bifurcations, image_shape=skel.shape)

    # Represent template as a fixed-length vector of normalized minutiae coordinates
    # Take first N of each type after sorting for repeatability
    endings = sorted(endings)[:30]
    bifurcations = sorted(bifurcations)[:30]

    features = []
    for x, y in endings:
        features.extend([x / 256.0, y / 256.0, 1.0])  # type 1 = ending
    for x, y in bifurcations:
        features.extend([x / 256.0, y / 256.0, 3.0])  # type 3 = bifurcation

    # Pad to fixed size
    target_len = 60 * 3  # up to 60 minutiae entries
    if len(features) < target_len:
        features.extend([0.0] * (target_len - len(features)))
    else:
        features = features[:target_len]

    template = np.array(features, dtype=np.float32)
    norm = np.linalg.norm(template)
    if norm == 0:
        raise HTTPException(status_code=400, detail="No usable minutiae extracted from fingerprint")

    return template / norm


def minutiae_match_score(a: np.ndarray, b: np.ndarray) -> float:
    """
    Prototype similarity score using cosine similarity over fixed-length template vector.
    """
    if a.shape != b.shape:
        raise HTTPException(status_code=500, detail="Fingerprint template shape mismatch")

    a_norm = np.linalg.norm(a)
    b_norm = np.linalg.norm(b)
    if a_norm == 0 or b_norm == 0:
        return 0.0

    return float(np.dot(a, b) / (a_norm * b_norm))