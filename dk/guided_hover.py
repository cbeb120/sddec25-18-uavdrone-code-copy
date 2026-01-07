def guided_hover():
    
    # ===== Settings ====================
    target_alt = 61    # meters AGL
    hover_time = 0     # seconds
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
    from EDD_Library import (
        EDD_ConnectRPi,
        EDD_Arm,
        EDD_Takeoff,
        EDD_Hover,
        EDD_Land,
        EDD_PrecisionLand
    )

    # Connect (prints inside the helper)
    vehicle = EDD_ConnectRPi()

    # Ensure GUIDED and arm
    EDD_Arm(vehicle)

    # Ascend to target altitude with feedback
    EDD_Takeoff(vehicle, target_alt)

    # Hover for the specified time with feedback
    EDD_Hover(vehicle, hover_time)

    # Land and disarm
    # EDD_Land(vehicle)
    EDD_PrecisionLand(vehicle)

    print("Script complete. Closing vehicle connection.")
    vehicle.close()
