from pymavlink import mavutil
import dronekit
import time
import math

from camera_landing_utils import capture_and_detect, cleanup_camera, cleanup_all_cameras, print_pose_debug, setup_camera


# Connect to local SITL on localhost and return a Vehicle.
def EDD_ConnectSITL() -> dronekit.Vehicle:
    vehicle = dronekit.connect('udp:127.0.0.1:14551', wait_ready=False)
    print("Connected to vehicle (SITL).")
    return vehicle


# Connect to MAVProxy/telemetry on localhost and return a Vehicle.
def EDD_ConnectTELEM() -> dronekit.Vehicle:
    vehicle = dronekit.connect('udp:127.0.0.1:14551', wait_ready=False)
    print("Connected to vehicle (TELEM).")
    return vehicle


# Connect to Raspberry Pi serial port and return a Vehicle.
def EDD_ConnectRPi() -> dronekit.Vehicle:
    vehicle = dronekit.connect('/dev/serial0', baud=57600, wait_ready=False)
    print("Connected to vehicle (RPi).")
    return vehicle


# === Manual Override flag ===
MANUAL_OVERRIDE = False

def trigger_override() -> None:
    global MANUAL_OVERRIDE
    MANUAL_OVERRIDE = True

def reset_override() -> None:
    global MANUAL_OVERRIDE
    MANUAL_OVERRIDE = False

def override_triggered() -> bool:
    return MANUAL_OVERRIDE


# Verify GUIDED mode and arm the motors
def EDD_Arm(vehicle: dronekit.Vehicle) -> None:
    if override_triggered(): return

    # Wait until GUIDED mode is active
    while True:
        if vehicle.mode.name == "GUIDED":
            print("GUIDED mode detected.")
            break
        print(f"Waiting for GUIDED mode... (Current: {vehicle.mode.name})")
        time.sleep(1)

    # Attempt to arm
    print("Arming motors... (make sure throttle stick is at lowest/neutral position)")
    while not vehicle.armed:
        vehicle.armed = True
        time.sleep(1)
    print("Vehicle is armed.")


# Stand in function for Energy Delivery
def EDD_Deliver(vehicle: dronekit.Vehicle, delivery_time: int) -> None:
    if override_triggered(): return
    
    # Energy delivery can only occur if disarmed and in GUIDED mode
    if vehicle.mode.name == "GUIDED" and not vehicle.armed:  
        # Simulate delivery dwell
        print(f"Delivering energy for {delivery_time} seconds...")
        for i in range(delivery_time):
            print(f" {i+1}/{delivery_time}")
            time.sleep(1)
        print(f"Energy delivery complete after {delivery_time} seconds.")


# Take off from the ground to target_alt (in meters).
# Aborts if mode leaves GUIDED.
def EDD_Takeoff(vehicle: dronekit.Vehicle, target_alt: float) -> None:
    if override_triggered(): return
    
    # Command takeoff 
    print(f"Ascending to {target_alt:.1f} meter(s)...")
    vehicle.simple_takeoff(target_alt)

    # Monitor ascent
    while True:
        # Monitor for Manual Override
        if vehicle.mode.name != "GUIDED":
            trigger_override()
            print(f"Mode changed to {vehicle.mode.name}, aborting ascent.")
            return
        # Monitor altitude until target_alt reached
        alt = vehicle.location.global_relative_frame.alt
        if alt == None: continue
        print(f" Altitude: {alt:.2f} m")
        if abs(alt - target_alt) <= 0.1:
            print("Target altitude reached.")
            time.sleep(1)
            break
        time.sleep(1)

# Command an in-air ascent to a target altitude (in meters).
# Aborts if mode leaves GUIDED.
def EDD_Ascend(vehicle: dronekit.Vehicle, target_alt: float) -> None:
    if override_triggered(): return
        
    # Command ascent 
    print(f"Ascending to {target_alt:.1f} meter(s)...")
    curr = vehicle.location.global_relative_frame
    vehicle.simple_goto(dronekit.LocationGlobalRelative(curr.lat, curr.lon, target_alt))

    # Monitor ascent
    while True:
        # Monitor for Manual Override
        if vehicle.mode.name != "GUIDED":
            trigger_override()
            print(f"Mode changed to {vehicle.mode.name}, aborting ascent.")
            return
        # Monitor altitude until target_alt reached
        alt = vehicle.location.global_relative_frame.alt
        print(f" Altitude: {alt:.2f} m")
        if abs(alt - target_alt) <= 0.1:
            print("Target altitude reached.")
            time.sleep(1)
            break
        time.sleep(1)


# Command a descent to a target altitude (in meters).
# Aborts if mode leaves GUIDED.
def EDD_Descend(vehicle: dronekit.Vehicle, target_alt: float) -> None:
    if override_triggered(): return
        
    # Command descent
    print(f"Descending to {target_alt:.1f} meter(s)...")
    curr = vehicle.location.global_relative_frame
    vehicle.simple_goto(dronekit.LocationGlobalRelative(curr.lat, curr.lon, target_alt))

    # Monitor descent
    while True:
        # Monitor for Manual Override
        if vehicle.mode.name != "GUIDED":
            trigger_override()
            print(f"Mode changed to {vehicle.mode.name}, aborting descent.")
            return
        # Monitor altitude until target_alt reached
        alt = vehicle.location.global_relative_frame.alt
        print(f" Altitude: {alt:.2f} m")
        if abs(alt - target_alt) <= 0.1:
            print("Target altitude reached.")
            time.sleep(1)
            break
        time.sleep(1)


# Land the vehicle all the way to the ground and disarm motors.
# Aborts if mode leaves LAND
def EDD_Land(vehicle: dronekit.Vehicle) -> None:
    if override_triggered(): return
       
    # Command LAND
    print("Landing...")
    vehicle.mode = dronekit.VehicleMode("LAND")
    # Wait until LAND mode is commanded
    while vehicle.mode.name == "GUIDED":
        time.sleep(0.1)

    # Monitor LAND
    stationary_time = 0
    while True:
        # Monitor for Manual Override
        if vehicle.mode.name != "LAND":
            print(f"Mode changed to {vehicle.mode.name}, aborting LAND.")
            trigger_override()
            return
        # Check if nearly stationary (below ~0.1 m/s for 5 consecutive seconds)
        vel = vehicle.velocity
        if vel is not None:
            vx, vy, vz = vel
            speed = (vx**2 + vy**2 + vz**2) ** 0.5
        else:
            speed = float("inf")    # treat as moving until valid
        if speed < 0.1:
            stationary_time += 1
        else:
            stationary_time = 0
        if stationary_time >= 5:
            print("Touchdown detected (stationary for 5 seconds).")
            break
        # Monitor altitude until target has landed
        alt = vehicle.location.global_relative_frame.alt
        print(f" Altitude: {alt:.2f} m | Speed: {speed if speed!=float('inf') else float('nan'):.2f} m/s")
        time.sleep(1)


    # Attempt to disarm motors
    print("Disarming motors...")
    if vehicle.armed:
        vehicle.armed = False
        time.sleep(1)
    print("Motors disarmed.")
    # Return to GUIDED mode
    if vehicle.mode.name == "LAND":
        vehicle.mode = dronekit.VehicleMode("GUIDED")
    # Wait until GUIDED mode is commanded
    while vehicle.mode.name == "LAND":
        time.sleep(0.1)


# Fly to a latitude/longitude
# Aborts if mode leaves GUIDED
def EDD_GoTo(vehicle: dronekit.Vehicle, lat: float, lon: float) -> None:
    if override_triggered(): return
        
    # Set target coordinate
    print(f"Navigating to lat={lat:.7f}, lon={lon:.7f}")
    alt = vehicle.location.global_relative_frame.alt
    target = dronekit.LocationGlobalRelative(lat, lon, alt)
    vehicle.simple_goto(target)

    # Monitor progress
    while True:
        # Monitor for Manual Override
        if vehicle.mode.name != "GUIDED":
            trigger_override()
            print(f"Mode changed to {vehicle.mode.name}, aborting GoTo.")
            return
        
        # --- Distance calculation (Equirectangular approximation) ---
        current = vehicle.location.global_relative_frame
        lat1 = math.radians(current.lat)
        lon1 = math.radians(current.lon)
        lat2 = math.radians(lat)
        lon2 = math.radians(lon)
        x = (lon2 - lon1) * math.cos(0.5 * (lat1 + lat2))
        y = (lat2 - lat1)
        remaining_xy = 6371000.0 * math.hypot(x, y)  # meters
        # ---------------------------------------------------------------

        # Stop when within 1.5 m horizontally of target
        print(f" Distance to target: {remaining_xy:.1f} m")
        if remaining_xy <= 1.5:
            print("Reached target location.")
            time.sleep(1.0)
            break
        time.sleep(1.0)


# Hover for the specified number of seconds.
# Aborts if mode leaves GUIDED.
def EDD_Hover(vehicle: dronekit.Vehicle, hover_time: int) -> None:
    if override_triggered(): return
    
    print(f"Hovering for {hover_time} seconds...")
    for i in range(hover_time):
        if vehicle.mode.name != "GUIDED":
            trigger_override()
            print(f"Mode changed to {vehicle.mode.name}, aborting hover.")
            return
        print(f" {i + 1}/{hover_time}")
        time.sleep(1)


# Land the vehicle all the way to the ground and disarm motors.
# Utilizes machine vision to land precisely
# Aborts if mode leaves LAND.
def EDD_PrecisionLand(vehicle: dronekit.Vehicle) -> None:
    if override_triggered(): return

    # === Tunables ===
    STATIONARY_SPEED_THR = 0.10   # m/s
    STATIONARY_HOLD_S    = 5.0    # seconds under threshold to call touchdown
    stream_hz = 10
    period = 1.0 / max(1, stream_hz) 
    # =================

    # Start Camera
    cam = setup_camera()

    # Command LAND
    print("Landing... (w/Precision)")
    vehicle.mode = dronekit.VehicleMode("LAND")
    # Wait until LAND mode is commanded
    while vehicle.mode.name == "GUIDED":
        time.sleep(0.1)

    # Monitor LAND
    last_alt_print = time.monotonic()
    last_yaw_cmd = time.monotonic()
    overrun_notice_t = time.monotonic()
    stationary_time = 0.0
    while True:
        loop_start = time.monotonic()
        
        # Monitor for Manual Override
        if vehicle.mode.name != "LAND":
            trigger_override()
            print(f"Mode changed to {vehicle.mode.name}, aborting LAND.")
            # Disable Camera
            cleanup_camera(cam)
            return
        
        # Check if nearly stationary (below ~0.1 m/s for 5 consecutive seconds)
        vel = vehicle.velocity
        if vel is not None:
            vx, vy, vz = vel
            speed = (vx**2 + vy**2 + vz**2) ** 0.5
        else:
            speed = float("inf")    # treat as moving until valid
        if speed < STATIONARY_SPEED_THR:
            stationary_time += period
        else:
            stationary_time = 0.0
        if stationary_time >= STATIONARY_HOLD_S:
            print(f"Touchdown detected (stationary for {STATIONARY_HOLD_S:.1f} s).")
            break
        
        # Monitor altitude until target has landed
        if time.monotonic() - last_alt_print >= 1.0:
            alt = vehicle.location.global_relative_frame.alt
            print(f" Altitude: {alt:.2f} m | Speed: {speed if speed!=float('inf') else float('nan'):.2f} m/s")
            last_alt_print = time.monotonic()
        
        # Vision Streaming
        try:
            sample = capture_and_detect(cam)
            print_pose_debug(sample)
        except Exception:
            sample = None
            
        if sample is not None: 
            x = sample.x_m
            y = sample.y_m
            z = sample.z_m
            yaw_deg = sample.yaw_deg
            # x, y adjustment
            dist = math.sqrt(x**2 + y**2 + z**2)
            try:
                msg = vehicle.message_factory.landing_target_encode(
                    int(time.time() * 1e6),              # time_usec
                    0,                                   # target_num
                    mavutil.mavlink.MAV_FRAME_BODY_FRD,  # frame (+X fwd, +Y right, +Z down)
                    0.0, 0.0,                            # angle_x, angle_y (ignored)
                    float(dist),                         # distance (m)
                    0.0, 0.0,                            # size_x, size_y (unused)
                    float(x), float(y), float(z),        # position (m) BODY_FRD
                    [1.0, 0.0, 0.0, 0.0],                
                    mavutil.mavlink.LANDING_TARGET_TYPE_VISION_FIDUCIAL,
                    1                                    # position_valid = True
                )
                vehicle.send_mavlink(msg)
            except Exception as e:
                print(f"[WARN] MAVLink send failed: {e}")
            # CW, CCW adjustment
            if time.monotonic() - last_yaw_cmd >= 1.0:
                mag = abs(float(yaw_deg))
                direction = 1.0 if yaw_deg >= 0.0 else -1.0  # 1=CW, -1=CCW
                try:
                    msg_yaw = vehicle.message_factory.command_long_encode(
                        0, 0,
                        mavutil.mavlink.MAV_CMD_CONDITION_YAW,
                        0,                   # confirmation
                        mag,                 # param1: angle delta (deg)
                        25.0,                # param2: yaw speed (deg/s)
                        direction,           # param3: direction (1=CW, -1=CCW)
                        1.0,                 # param4: relative (1=rotate, 0=absolute)
                        0, 0, 0              # unused
                    )
                    vehicle.send_mavlink(msg_yaw)
                except Exception as e:
                    print(f"[WARN] Yaw command failed: {e}")
                last_yaw_cmd = time.monotonic()
            
        # --- Maintain loop rate / warn on overrun ---
        elapsed = time.monotonic() - loop_start
        if elapsed < period:
            time.sleep(period - elapsed)
        else:
            if time.monotonic() - overrun_notice_t >= 1.0:  # warn at most once per second
                print("Loop overrun; consider lowering stream_hz or work per cycle.")
                print(f"Elapsed time: {elapsed:.2f} s")
                overrun_notice_t = time.monotonic()
    
    # Disable Camera
    cleanup_camera(cam)

    # Attempt to disarm motors
    print("Disarming motors...")
    if vehicle.armed:
        vehicle.armed = False
        time.sleep(1)
    print("Motors disarmed.")
    
    # Return to GUIDED mode
    if vehicle.mode.name == "LAND":
        vehicle.mode = dronekit.VehicleMode("GUIDED")
    # Wait until GUIDED mode is commanded
    while vehicle.mode.name == "LAND":
        time.sleep(0.1)
        