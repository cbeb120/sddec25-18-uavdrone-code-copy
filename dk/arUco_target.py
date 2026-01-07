import cv2, numpy as np, math
from collections import namedtuple

LandingPose = namedtuple("LandingPose",
    ["x_m","y_m","z_m","yaw_deg","used_id","reproj_rmse_px","t_cam","R_obj2cam"]
)

def deg180(rad: float) -> float:
    # wrap radians to [-180, +180] degrees robustly
    return ((math.degrees(rad) + 180.0) % 360.0) - 180.0

def _make_aruco_detector(dict_name: str):
    dname = dict_name if dict_name.upper().startswith("DICT_") else "DICT_" + dict_name
    if not hasattr(cv2.aruco, dname):
        raise ValueError(f"Missing ArUco dict {dname}")
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dname))

    # OpenCV >= ~4.7 uses DetectorParameters() + ArucoDetector
    has_new = hasattr(cv2.aruco, "DetectorParameters") and hasattr(cv2.aruco, "ArucoDetector")
    if has_new:
        params = cv2.aruco.DetectorParameters()
        detector = cv2.aruco.ArucoDetector(dictionary, params)
        return dictionary, params, detector
    else:
        # legacy path (≤4.6)
        params = cv2.aruco.DetectorParameters_create()
        return dictionary, params, None

def _detect_markers(gray, dictionary, params, detector):
    if detector is None:
        return cv2.aruco.detectMarkers(gray, dictionary, parameters=params)
    else:
        return detector.detectMarkers(gray)

def detect_single_marker_pose(
    frame_bgr,
    cameraMatrix, distCoeffs,
    R_body_cam: np.ndarray,
    dict_name: str,
    marker_id: int,
    marker_size_m: float,
    min_marker_perim_px: float,
    ensure_positive_z: bool
):
    """
    Detect ONE ArUco marker and return position in BODY_FRD (F,R,D) + yaw [deg].
    Uses estimatePoseSingleMarkers (PnP under the hood) and is compatible with OpenCV 4.12.
    """
    # --- detector (version-adaptive) ---
    dictionary, params, detector = _make_aruco_detector(dict_name)

    # --- detect ---
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    corners, ids, rejected = _detect_markers(gray, dictionary, params, detector)
    if ids is None or len(ids) == 0:
        return None

    # pick requested ID & size filter
    chosen = None
    for c, i in zip(corners, ids.flatten()):
        if int(i) != int(marker_id):
            continue
        if cv2.arcLength(c[0].astype(np.float32), True) >= float(min_marker_perim_px):
            chosen = c
            break
    if chosen is None:
        return None

    # --- pose (PnP) ---
    rvecs, tvecs, _ = cv2.aruco.estimatePoseSingleMarkers([chosen], marker_size_m, cameraMatrix, distCoeffs)
    rvec = rvecs[0].reshape(3)
    tvec = tvecs[0].reshape(3)  # tag origin in CAMERA frame (meters)

    # enforce physically-correct solution (tag in front of camera)
    if ensure_positive_z and tvec[2] < 0:
        rvec = -rvec
        tvec = -tvec

    # rotation
    R_obj2cam, _ = cv2.Rodrigues(rvec)

    # --- reprojection RMSE (use FINAL rvec/tvec) ---
    s = marker_size_m * 0.5
    obj_pts = np.array([[-s,-s,0],[s,-s,0],[s,s,0],[-s,s,0]], dtype=np.float32)
    proj, _ = cv2.projectPoints(obj_pts, rvec, tvec, cameraMatrix, distCoeffs)
    img_pts = chosen[0].astype(np.float32)
    rmse = float(np.sqrt(np.mean(np.sum((proj.reshape(-1,2) - img_pts)**2, axis=1))))

    # map to BODY_FRD
    R_obj2body = R_body_cam @ R_obj2cam
    p_body = (R_body_cam @ tvec.reshape(3,1)).reshape(3)
    x_b, y_b, z_b = float(p_body[0]), float(p_body[1]), float(p_body[2])

    # yaw of TAG about BODY +Z
    yaw_rad = math.atan2(R_obj2body[1,0], R_obj2body[0,0])
    yaw_deg = deg180(yaw_rad)

    return LandingPose(
        x_m=x_b, y_m=y_b, z_m=z_b,
        yaw_deg=yaw_deg,
        used_id=int(marker_id),
        reproj_rmse_px=rmse,
        t_cam=tvec,
        R_obj2cam=R_obj2cam
    )
