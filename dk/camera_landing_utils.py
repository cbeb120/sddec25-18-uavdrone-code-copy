import cv2
import numpy as np
from arUco_target import detect_single_marker_pose
import time
import atexit
from picamera2 import Picamera2

# Camera exposure settings for bright environments (reduce motion blur)
# Lower exposure time = sharper images when moving, but needs good lighting
EXPOSURE_TIME_US = 2000
MARKER_ID = 2
MARKER_SIZE_M = 0.10  # Physical size of the ArUco marker in meters
MARKER_DICTIONARY = "DICT_5X5_100"
MIN_MARKER_PERIM_PX = 10

# Global camera instance management
_global_camera_instance = None


def setup_camera(resolution=(1080, 1080), exposure_us=EXPOSURE_TIME_US, gain=1.0):
    """
    Initialize camera (Picamera2 preferred, fallback to VideoCapture).
    
    Args:
        resolution: Tuple (width, height) for camera resolution
        exposure_us: Exposure time in microseconds
        gain: Analogue gain (1.0-8.0)
    
    Returns:
        cam: Picamera2 object or None
    """
    global _global_camera_instance
    
    # If we already have a camera instance, clean it up first
    if _global_camera_instance is not None:
        print("Cleaning up existing camera instance...")
        cleanup_camera(_global_camera_instance)
        _global_camera_instance = None
    
    # Attempt to clean up any existing camera instances first
    try:
        import gc
        gc.collect()  # Force cleanup of any previous camera instances
        time.sleep(0.1)  # Give hardware time to reset
    except Exception:
        pass
    
    try:
        cam = Picamera2()
        cam.configure(cam.create_still_configuration(main={"format": "RGB888", "size": resolution}))
        
        # Set fast exposure for bright environments to reduce motion blur
        cam.set_controls({
            "AwbEnable": True,           # Keep auto white balance
            "AeEnable": True,            # Enable auto exposure
            # "ExposureTime": exposure_us, # Fast shutter (microseconds)
            "AnalogueGain": gain,        # Moderate gain (1.0-8.0, lower = less noise)
        })
        
        cam.start()
        print(f"Using Picamera2 for capture (ExposureTime={exposure_us}us, Gain={gain})")
        
        # Warm up - important to let exposure settle
        for _ in range(10):
            _ = cam.capture_array()
            time.sleep(0.05)
            
        # Store the global camera instance
        _global_camera_instance = cam
        return cam
        
    except Exception as e:
        print(f"Picamera2 init failed: {e}")
        
        # Attempt recovery by trying to cleanup any stale camera state
        if cam is not None:
            try:
                cam.close()
            except Exception:
                pass
        
        # Try one more time after cleanup
        try:
            print("Attempting camera recovery...")
            time.sleep(1.0)  # Give more time for hardware reset
            
            cam = Picamera2()
            cam.configure(cam.create_still_configuration(main={"format": "RGB888", "size": resolution}))
            
            cam.set_controls({
                "AwbEnable": True,
                "AeEnable": True,
                # "ExposureTime": exposure_us,
                "AnalogueGain": gain,
            })
            
            cam.start()
            print(f"Camera recovery successful! Using Picamera2 for capture (ExposureTime={exposure_us}us, Gain={gain})")
            
            # Warm up
            for _ in range(10):
                _ = cam.capture_array()
                time.sleep(0.05)
                
            # Store the global camera instance
            _global_camera_instance = cam
            return cam
            
        except Exception as recovery_error:
            print(f"Camera recovery also failed: {recovery_error}")
            cam = None
    
    # # Fallback to OpenCV VideoCapture
    # cap = cv2.VideoCapture(0)
    # if not cap.isOpened():
    #     raise RuntimeError("Could not open camera with VideoCapture")
    # print("Using VideoCapture for capture")
    # # Warm up
    # for _ in range(5):
    #     cap.read()
    #     time.sleep(0.1)
    
    return cam


def capture_frame(cam):
    """
    Capture a single BGR frame from the camera.
    
    Args:
        cam: Picamera2 object or None
        cap: VideoCapture object or None
    
    Returns:
        frame: BGR frame as numpy array, or None if capture failed
    """
    try:
        frame_rgb = cam.capture_array()  # Picamera2 returns RGB
        frame = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        return frame
    except Exception as e:
        print(f"Failed to capture from Picamera2: {e}")
        return None

def cleanup_camera(cam):
    """
    Clean up camera resources.
    
    Args:
        cam: Picamera2 object or None
    """
    global _global_camera_instance
    
    if cam is None:
        return
        
    try:
        # Stop the camera if it's running
        if hasattr(cam, 'stop'):
            cam.stop()
            print("Picamera2 stopped")
        
        # Close the camera to fully release hardware resources
        if hasattr(cam, 'close'):
            cam.close()
            print("Picamera2 closed and resources released")
            
    except Exception as e:
        print(f"Cleanup error: {e}")
    
    # Clear the global camera instance
    if _global_camera_instance is cam:
        _global_camera_instance = None
        
    # Additional cleanup: try to ensure camera is fully released
    try:
        import gc
        gc.collect()  # Force garbage collection to help release resources
        time.sleep(0.1)  # Give hardware time to fully reset
    except Exception:
        pass


def cleanup_all_cameras():
    """
    Cleanup all camera instances. Call this at program exit.
    """
    global _global_camera_instance
    if _global_camera_instance is not None:
        cleanup_camera(_global_camera_instance)
        _global_camera_instance = None


# Register cleanup function to run at program exit
atexit.register(cleanup_all_cameras)


def print_pose_debug(pose):
    """
    Print debug information about detected pose.
    
    Args:
        pose: PoseOut object or None
    """
    if pose is None:
        print("No marker pose detected")
        return
    
    elev = getattr(pose, "z_m", None)
    x = getattr(pose, "x_m", None)
    y = getattr(pose, "y_m", None)
    yaw = getattr(pose, "yaw_deg", None)
    print(f"Pose detected: elevation_m={elev}, x_m={x}, y_m={y}, yaw_deg={yaw}")

def capture_and_detect(
    cam, 
    cameraMatrix=np.array([
        [1180.0, 0.0, 540.0],
        [0.0, 1180.0, 540.0],
        [0.0, 0.0, 1.0]
    ]),
    distCoefs = np.zeros((5, 1), dtype=np.float32),
    R_body_cam = np.array([
        [0.0,  -1.0,  0.0], 
        [1.0,  0.0,  0.0],   
        [0.0,  0.0,  1.0]    
    ]),
    dict_name=MARKER_DICTIONARY,
    marker_id=MARKER_ID,
    marker_size_m=MARKER_SIZE_M,
    min_marker_perim_px=MIN_MARKER_PERIM_PX,
    ensure_positive_z=True
):
    """
    Capture a frame and run marker detection.
    
    Args:
        cam: Picamera2 object or None
        cameraMatrix: Camera intrinsic matrix
        distCoefs: Distortion coefficients
        dict_name: ArUco dictionary name
        marker_id: ID of marker to detect
        marker_size_m: Physical size of marker in meters
        min_marker_perim_px: Minimum marker perimeter in pixels
        ensure_positive_z: If True, ensure marker is in front of camera
    Returns:
        pose: PoseOut object or None
    """
    frame = capture_frame(cam)
    if frame is None:
        return None
    
    pose = detect_single_marker_pose(
        frame, cameraMatrix, distCoefs,
        R_body_cam=R_body_cam,
        dict_name=dict_name,
        marker_id=marker_id,
        marker_size_m=marker_size_m,
        min_marker_perim_px=min_marker_perim_px,
        ensure_positive_z=ensure_positive_z
    )
    
    return pose


def capture_and_display_frame(cam, pose=None, window_name="Camera Debug Preview"):
    """
    Capture a frame from the camera and display it with optional pose overlay.
    
    Args:
        cam: Picamera2 object
        pose: PoseOut object or None (if provided, will overlay pose info on frame)
        window_name: Name of the display window
    
    Returns:
        frame: The captured BGR frame, or None if capture failed
    """
    # Capture frame
    frame = capture_frame(cam)
    if frame is None:
        return None
    
    # Draw marker detection overlay if pose is provided
    if pose is not None:
        # Draw marker info on frame
        cv2.putText(frame, f"Marker ID: 2 DETECTED", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"x: {pose.x_m:.3f}m  y: {pose.y_m:.3f}m", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, f"z: {pose.z_m:.3f}m  yaw: {pose.yaw_deg:.1f}deg", (10, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    else:
        cv2.putText(frame, "No Marker Detected", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    # Resize frame for display (400x400 px preview)
    display_frame = cv2.resize(frame, (400, 400))
    
    # Display the frame
    cv2.imshow(window_name, display_frame)
    
    return frame


# Main script
if __name__ == "__main__":
    # Example loop
    # Initialize camera
    cam = setup_camera()

    try:
        while True:
            # Detect marker (get pose)
            pose = capture_and_detect(cam)
            
            # Print debug information
            print_pose_debug(pose)
            
            # Capture and display frame with pose overlay
            frame = capture_and_display_frame(cam, pose)
            if frame is None:
                continue
            
            # Exit on 'q' key press
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("\nExiting preview (q pressed)")
                break

            # Small delay to avoid maxing CPU
            time.sleep(0.01)
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        # Cleanup
        cv2.destroyAllWindows()
        cleanup_all_cameras()  # Use the enhanced cleanup function