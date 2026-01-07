from flying_between_coordinates import fly_between_coords
from guided_hover import guided_hover
from range_test import range_test

from mysql_database import wait_for_start

# This skips searching for the server and uses localhost instead, 
# Can also just call get_dummy_data() instead of wait_for_start() to get some dummy data to test with
# mysql_database.server_ip = "127.0.0.1"

while True:
    # Finds the server ip, waits for a start signal and returns the nodes.
    # This should be in a loop so that the drone can run multiple missions without restarting the program
    # Pass in debug_mode=True to use dummy data if no server is found or just call get_dummy_data() to skip searching for the server
    nodes = wait_for_start()
    if(nodes is not None):
        # Drone code here
        print(f"Nodes: {nodes}")
        #guided_hover()
        #range_test()
        fly_between_coords(nodes)

    else:
        # Something went wrong so do nothing and try again
        print("No nodes returned")