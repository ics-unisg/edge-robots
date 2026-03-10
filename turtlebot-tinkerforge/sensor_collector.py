
from connector_mqtt import brickl_mqtt
from pose_bridge import PoseBridge

from tinkerforge.ip_connection import IPConnection

from brickl_co2 import brickl_co2
from brickl_air_quality import brickl_air_quality
from brickl_ambient_light import brickl_ambient_light
from brickl_oled import brickl_oled
import sys

all_sensors = []

def main():

    deployment = sys.argv[1] # specifying where the application runs (l = local, r = remote)

    """
    This function initializes the connection to the bricklets and to MQTT. It
    then initializes all bricklets and listens to all callbacks until the
    program is interrupted and closes the bricklet and MQTT connection.
    """
    # Sets up the MQTT connection.
    brickl_mqtt_local = brickl_mqtt("sensors")
    pose_bridge = PoseBridge()

    # TF_HumanWS
    ipcon_robot = IPConnection()
    if deployment == 'r':
        ipcon_robot.connect("192.168.0.87", 4223) #Running on external laptop (adjust IP address)
    elif deployment == 'l':
        ipcon_robot.connect("localhost", 4223) #Running on robot

    oled = brickl_oled("2efB", "turtlebot0", brickl_mqtt_local, ipcon_robot, pose_bridge)
    all_sensors.append(oled)

    air = brickl_air_quality("2eah", "turtlebot0", brickl_mqtt_local, ipcon_robot, pose_bridge)
    all_sensors.append(air)

    light = brickl_ambient_light("25YL", "turtlebot0", brickl_mqtt_local, ipcon_robot, pose_bridge)
    all_sensors.append(light)

    co2 = brickl_co2("2fmR", "turtlebot0", brickl_mqtt_local, ipcon_robot, pose_bridge)
    all_sensors.append(co2)

    oled.clear()
    oled.write_text(0,0, "Environment Sensors")

    while True:
        if input('Any Key+ENTER to quit'):
            brickl_mqtt_local.mqtt_exit()
            ipcon_robot.disconnect()
            break

if __name__ == "__main__":
    main()
