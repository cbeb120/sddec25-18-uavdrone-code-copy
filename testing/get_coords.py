from dronekit import Vehicle
from EDD_Library import EDD_ConnectTELEM
import time, math

PRINT_HZ = 1.0        # prints per second
GPS_MIN_FIX = 2       # 2D fix or better
TWO_MIN_SEC = 120

def fmt_elapsed(s: float) -> str:
    m = int(s // 60)
    s = int(s % 60)
    return f"{m:02d}:{s:02d}"

def main() -> None:
    vehicle: Vehicle = EDD_ConnectTELEM()
    # Wait for gps/location to populate (best-effort)
    #vehicle.wait_ready(['gps_0', 'location'], timeout=60)

    # Wait for a usable GPS fix
    print("Waiting for valid GPS fix (>= 2D)...")
    t_wait = time.time()
    while True:
        fix = getattr(vehicle.gps_0, "fix_type", 0) or 0
        if fix >= GPS_MIN_FIX:
            break
        if time.time() - t_wait > 60:
            print("Warning: No valid GPS fix after 60s; continuing anyway.")
            break
        time.sleep(0.5)

    print("Printing elapsed time and GPS. Press Ctrl+C to stop.")
    t0 = time.time()
    period = 1.0 / max(PRINT_HZ, 0.1)
    two_min_announced = False

    try:
        while True:
            elapsed = time.time() - t0
            loc = vehicle.location.global_frame  # lat/lon AMSL
            lat, lon = loc.lat, loc.lon

            if lat is None or lon is None or (isinstance(lat, float) and (math.isnan(lat) or math.isnan(lon))):
                ll = "(no-fix)"
            else:
                ll = f"{lat:.6f}, {lon:.6f}"

            flag = ""
            if elapsed >= TWO_MIN_SEC and not two_min_announced:
                flag = "  <-- 2 min mark"
                two_min_announced = True

            print(f"[{fmt_elapsed(elapsed)}] GPS: {ll}{flag}")
            time.sleep(period)
    except KeyboardInterrupt:
        pass
    finally:
        vehicle.close()
        print("Disconnected.")

if __name__ == "__main__":
    main()
