from EDD_Library import (
    EDD_ConnectTELEM,
    EDD_Arm,
    EDD_Takeoff,
    EDD_Hover,
    EDD_Land,
    EDD_PrecisionLand
)

# ===== Parameters ==================
target_alt = 15    # meters
hover_time = 0     # seconds
# ===================================

def main():
    # Connect (prints inside the helper)
    vehicle = EDD_ConnectTELEM()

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


if __name__ == "__main__":
    main()
