# imports
from EDD_Library import (
        EDD_ConnectTELEM,
        EDD_Arm,
        EDD_Takeoff,
        EDD_GoTo,
        EDD_Land,
        EDD_Deliver,
        override_triggered,
        reset_override,
    )
import time
from typing import List, Tuple

# ===== Settings =====
CRUISE_ALT_M = 10          # meters AGL
DWELL_SEC    = 10          # seconds for EDD_Deliver at non-HOME nodes
# HOME: (42.032586, -93.703556)
ALL_WAYPOINTS: List[Tuple[float, float]] = [
    (42.032345, -93.703433),       # WP1
    (42.032712, -93.703271)         # WP2
]
# =====================

def main():
    vehicle = None
    try: 
        # STEP 1 — Connect to vehicle (telemetry / MAVProxy) 
        vehicle = EDD_ConnectTELEM()
        
        # STEP 2 — Obtain the current (starting) position from the FCU
        t0 = time.time()
        while True:
            loc = vehicle.location.global_frame  # absolute lat/lon (AMSL alt not used)
            if loc and (loc.lat is not None) and (loc.lon is not None):
                start_lat, start_lon = float(loc.lat), float(loc.lon)
                break
            if time.time() - t0 > 5:
                raise RuntimeError("Current location not available; ensure GPS/EKF is ready.")
            time.sleep(0.5)
        print(f"Start position: ({start_lat:.6f}, {start_lon:.6f})")

        # STEP 3 — Build the flight plan
        flight_plan: List[Tuple[float, float]] = ALL_WAYPOINTS + [(start_lat, start_lon)]

        # STEP 4 — Execute each leg:
        reset_override()
        # Arm → Takeoff → GoTo → Land → (Deliver if not home)
        for idx, (tlat, tlon) in enumerate(flight_plan, start=1):
            at_home = (idx == len(flight_plan))
            print(f"--- Leg {idx}: to ({tlat:.6f}, {tlon:.6f}) ---")

            EDD_Arm(vehicle)                          # Arm
            EDD_Takeoff(vehicle, CRUISE_ALT_M)        # Takeoff to cruise alt
            EDD_GoTo(vehicle, tlat, tlon)             # Fly to node (stays at cruise alt)
            EDD_Land(vehicle)                         # Land + disarm 

            if not at_home:
                EDD_Deliver(vehicle, DWELL_SEC)

        # STEP 5 — Mission complete. Close the link.
        if not override_triggered():
            print("Mission complete at start location.")
        else:
            print("Mission aborted due to manual mode change.")
    finally:
        try:
            if vehicle is not None:
                vehicle.close()
                print("Vehicle link closed.")
        except Exception:
            print("Warning: failed to close vehicle link cleanly.")


if __name__ == "__main__":
    main()
