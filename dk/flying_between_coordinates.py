

def fly_between_coords(coords: "list[tuple[float, float]]") -> None:

    # ===== Settings =====
    CRUISE_ALT_M = 10          # meters AGL
    DWELL_SEC    = 10          # seconds for EDD_Deliver at non-HOME nodes
    # =====================

    # Compatibility fix for Python 3.10+
    import collections
    import collections.abc
    if not hasattr(collections, "MutableMapping"):
        collections.MutableMapping = collections.abc.MutableMapping
    if not hasattr(collections, "MutableSequence"):
        collections.MutableSequence = collections.abc.MutableSequence
    if not hasattr(collections, "Mapping"):
        collections.Mapping = collections.abc.Mapping

    # imports
    from typing import List, Tuple
    from EDD_Library import (
        EDD_ConnectRPi,
        EDD_Arm,
        EDD_Takeoff,
        EDD_GoTo,
        EDD_Land,
        EDD_PrecisionLand,
        EDD_Deliver,
        override_triggered,
        reset_override,
    )
    import time

    # STEP 0 - Set nodes. Bail early on empty list.
    ALL_WAYPOINTS: List[Tuple[float, float]] = coords
    if not ALL_WAYPOINTS:
        print("No waypoints configured.")
        return

    vehicle = None
    try: 
        # STEP 1 — Connect to vehicle (telemetry / MAVProxy) 
        vehicle = EDD_ConnectRPi()
        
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

        # optimized_flight_plan = optimize_route(flight_plan)

        # STEP 4 — Execute each leg:
        reset_override()
        # Arm → Takeoff → GoTo → Land → (Deliver if not home)
        for idx, (tlat, tlon) in enumerate(flight_plan, start=1):
            at_home = (idx == len(flight_plan))
            print(f"--- Leg {idx}: to ({tlat:.6f}, {tlon:.6f}) ---")

            EDD_Arm(vehicle)                          # Arm
            EDD_Takeoff(vehicle, CRUISE_ALT_M)        # Takeoff to cruise alt
            EDD_GoTo(vehicle, tlat, tlon)             # Fly to node (stays at cruise alt)
            EDD_PrecisionLand(vehicle)                # Land + disarm 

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


