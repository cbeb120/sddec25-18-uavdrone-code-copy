def range_test():
    
    # ===== Settings ====================
    target_alt = 61    # meters AGL
    target_lat = 42.03340
    target_lon = -93.70694
    # ===================================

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
    import time
    from EDD_Library import (
        EDD_ConnectRPi,
        EDD_Arm,
        EDD_Takeoff,
        EDD_GoTo,
        EDD_Hover,
        reset_override,
        override_triggered
    )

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

    # STEP 3 - Arm
    reset_override()
    EDD_Arm(vehicle)

    # STEP 4 - Ascend to target altitude with feedback
    EDD_Takeoff(vehicle, target_alt)

    # STEP 5 - Fly between points infinitely or until override occurs
    leg = 0
    while not override_triggered():
        # --- Leg 1: start → target ---
        leg += 1
        v = vehicle.battery.voltage
        print(f"Leg {leg}: {v:.2f} V")
        EDD_GoTo(vehicle, target_lat, target_lon)
        EDD_Hover(vehicle, 2)

        # --- Leg 2: target → start ---
        leg += 1
        v = vehicle.battery.voltage
        print(f"Leg {leg}: {v:.2f} V")
        EDD_GoTo(vehicle, start_lat, start_lon)
        EDD_Hover(vehicle, 2)


    print("Script complete. Closing vehicle connection.")
    vehicle.close()
