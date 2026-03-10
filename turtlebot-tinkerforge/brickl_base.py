import time
import math
import uuid
from datetime import datetime

AREAS = {
    "IoT-Lab-2": {"xmin": -7.2, "xmax": -1.75, "ymin": 2.80, "ymax": 5.24},
    "IoT-Lab-1": {"xmin": -7.2, "xmax": -1.75, "ymin": 5.3, "ymax": 18.0},
    "Lecture room": {"xmin": -13.8, "xmax": -7.5, "ymin": 0.6, "ymax": 8.0},
    "Hallway": {"xmin": -11.3, "xmax": -9.1, "ymin": 13.9, "ymax": 18.4},
    "Work area": {"xmin": 0.0, "xmax": -9.1, "ymin": 9.1, "ymax": 12.5}
}


def get_area_from_coordinates(x, y):
    for area_name, bounds in AREAS.items():
        if (bounds["xmin"] <= x <= bounds["xmax"] and
                bounds["ymin"] <= y <= bounds["ymax"]):
            return area_name
    return "Unknown"

class brickl_base:
    """
    This class represents the base bricklet each specific bricklet shares. It
    stores all attributes and exposes them via a method.

    Args:
    brickl_name (str): Bricklet type
    brickl_UID (str): Unique identifier for the bricklet
    brickl_loc (str): Station where the bricklet is used [left, right, hygiene]
    brickl_mqtt (custom): Custom MQTT connection object
    """

    def __init__(self, brickl_name, brickl_UID, brickl_loc, brickl_mqtt, pose_bridge):
        self.brickl_name = brickl_name
        self.brickl_UID = brickl_UID
        self.brickl_loc = brickl_loc
        self.brickl_mqtt = brickl_mqtt
        # Defines the MQTT topic to send data to
        self.mqtt_topic = f"{brickl_loc}/{brickl_name}_{brickl_UID}"
        # Defines a message counter to identify each message
        self.pose_bridge = pose_bridge
        self.area = "Unkown"

        print("Waiting for first pose...")
        while self.pose_bridge.get_pose() is None:
            time.sleep(0.2)
        print("Pose ready.\n")

    def get_all_attributes(self):
        """
        Exposes all attributes in a dictionary that can be used to construct
        the MQTT and InfluxDB payload. Also handles the message counting.
        """
        message_counter = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        pose_msg = self.pose_bridge.get_pose()
        if pose_msg is None:
            print("Pose not yet available.")
            return

        q = pose_msg.pose.orientation
        x = float(pose_msg.pose.position.x)
        y = float(pose_msg.pose.position.y)

        self.area = get_area_from_coordinates(x, y)

        position = {
            "x" : x,
            "y" : y,
            "yaw" : math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        }

        all_attributes = {"type": self.brickl_name, "UID": self.brickl_UID,
                          "location": self.brickl_loc,
                          "messageID": message_counter,
                          "position": position,
                          "area": self.area,
                          "ts": timestamp}
        return all_attributes

    def get_values(self) -> dict:
        pass

