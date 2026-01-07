# Project Title

This is the software repository for the sddec25-18 UAV Energy Delivery Capstone Project.

## Table of Contents
- [Project Structure](#project-structure)
- [Webapp Setup](#webapp-setup)
- [Drone Setup](#drone-setup)
- [Flying](#flying)
- [Dronekit Setup](#dronekit-setup)


## Project Structure

This project contains the code for the webapp and the code running on the Raspberry Pi on the drone. The `/dk` folder contains the drone automation scripts, and `/webapp` contains the code for the webapp.

## Webapp Setup

The webapp frontend and backend are built with React and use a MySQL server. The webapp and the drone connect to this MySQL server to communicate.

1. Clone this repository to the device that will run the server and webapp

2. Install React and Node.js on your device.

3. Install MySQL Server and MySQL Workbench on the same device.

4. Set up your server and user permissions.
You need to create a user for the drone to access. This is what it should look like:
![alt text](image.png)
![alt text](image-1.png)
Make sure you give it read and write permissions. The password is just "password." The corresponding login request is in `/dk/mysql_database.py` and `/webapp/server/server.js` if you want to change it.

5. Use the `Dump.sql` file in `/webapp` to populate the server. There should be four tables.

6. Allow remote connections to the MySQL server.
Go into Windows Firewall and add an inbound rule. It should look like this:
![alt text](image-2.png)
![alt text](image-3.png)

7. Start the MySQL server

8. Run `/webapp/startup.ps1`.
This should install the dependencies automatically and start the webapp frontend and backend. The webapp should appear in a browser tab.

9. Log in and check that you are able to add and remove nodes to verify that everything is working. The existing logins are in the `users` table in the MySQL database.

## Drone Setup

1. Set up the Raspberry Pi OS.
If not already done, flash the latest Raspbian OS onto the micro SD card from your computer, slot it into the Raspberry Pi, and allow it to install.

2. Clone the repository to the Pi 

3. Configure the startup script `/dk/startup` to start when the Pi boots up.
This script pulls from git, then starts the autonomous script. If you need to make a change to the code while out flying, just push an update to GitLab, then restart the drone. It will pull the changes and start again.

4. Configure the Pi to automatically connect to a mobile hotspot

5. Connect the Pi and flight controller together.
The Pi mimics radio telematics commands through a UART connection. There is a black ground wire and green and purple UART wires coming out of the flight controller on the top of the drone. Connect these to the Pi in the corresponding GPIO pins.
![alt text](image-4.png)

6. Print out arUco markers for precision landing.
We used 100mm 5x5 #2 markers, but this can be modified in `/dk/camera_landing_utils.py`. Tape them to a board as your landing targets.
This is the exact PDF we printed out:
[text](../../../Downloads/5x5_1000-2.pdf)

## Flying

Refer to this Google Doc for specifics on configuring and controlling the drone: [Drone User Manual](https://docs.google.com/document/d/1sQZzSkzjOkHERrZgY0ToHbMoOF7Gphvk1U3GiSRruvY/edit?tab=t.0)

1. Connect the laptop.
Connect the laptop to a mobile hotspot that the Raspberry Pi is configured to automatically connect to.

2. Start the webapp

3. Turn on the drone.
It should connect to the hotspot. After a minute, there should be a popup on the webapp saying that the drone is connected.
This can take a bit because the Pi has to boot from scratch, pull from git, and find the server IP address.

4. Configure your landing nodes.
Place your targets on the ground, record their latitude/longitude points, and enter them as nodes in the webapp. Enter the latitude/longitude points, choose a name and color, and click "Add Node at Coordinates."
You do not need to add a node for the spot where the drone starts from; it will always return to where it started after visiting each node. There is no path optimization, so the drone will visit the nodes in the order they were entered into the webapp.

5. Arm the drone and put it into GUIDED mode.

6. Press "Start Mission" on the webapp.
The drone should visit each node and attempt to land on the arUco marker with camera feedback. If no target is seen, the drone will just land without trying to adjust.

# Notes

The drone scripts must run in a virtual environment from the root of the project repository. This should all transfer when you clone the repository. You can start the venv manually with the command `source .venv/bin/activate`. There are some other venvs inside folders in this project. Those should be cleaned up and avoided if you can.

You might have to adjust git authentication. Mobile hotspots do not allow the default SSH connections, so it has to be configured to use HTTP. Make sure you test this with a mobile hotspot Wi-Fi connection, since that is what you will probably use when outside. Try to pull manually at first; it will prompt you to log in to GitLab through the command line. If everything is set up correctly, you will log in once, then future pulls will not prompt a login, allowing the startup script to pull.

If you need to debug while out flying, you can use Raspberry Pi Connect, a webapp to remote into the Pi either through SSH or remote desktop.

The startup script is not on the Gitlab. It is stored locally on the Pi. Make sure you back it up if you wipe the Pi

## Dronekit Setup

This section is optional for flying the drone, but useful for development and debugging. Mission Planner can monitor battery and location. Scripts can be run in simulation before testing on the real drone.

For a detailed guide on setting up the simulation environment, refer to this Google Doc: [Simulation Environment Setup](https://docs.google.com/document/d/1V0KT3HqaHsrHxMSEfCp6O1OZL6pt0mMD75IEe_vDj9s/edit?usp=sharing)