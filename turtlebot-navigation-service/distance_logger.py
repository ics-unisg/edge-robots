#!/usr/bin/env python3
# Note: battery updates only every 2 minutes

import json
import math
import os
import time
import roslibpy
from datetime import datetime


class RosbridgeDistanceBatteryLogger:
    def __init__(self, robot_ip, log_file='distance_traveled.json'):
        self.client = roslibpy.Ros(host=robot_ip, port=9090)
        self.log_file = log_file

        # Tracking state
        self.prev_x = None
        self.prev_y = None
        self.total_distance = 0.0
        self.latest_battery = None
        self.last_log_time = 0

        # Connect
        print(f"[INFO] Connecting to Rosbridge at ws://{robot_ip}:9090 ...")
        self.client.run()
        print("[INFO] Connected to Rosbridge!")

        # Subscribers
        print("[INFO] Subscribing to /odom and /battery_state ...")
        self.odom_sub = roslibpy.Topic(
            self.client, '/odom', 'nav_msgs/Odometry'
        )
        self.odom_sub.subscribe(self.odom_callback)

        self.battery_sub = roslibpy.Topic(
            self.client, '/battery_state', 'sensor_msgs/BatteryState'
        )
        self.battery_sub.subscribe(self.battery_callback)

        print(f"[INFO] Logging output file: {self.log_file}\n")

    def battery_callback(self, msg):
        self.latest_battery = msg

    def odom_callback(self, msg):
        x = msg['pose']['pose']['position']['x']
        y = msg['pose']['pose']['position']['y']

        # First message → just store initial position
        if self.prev_x is None:
            self.prev_x = x
            self.prev_y = y
            print("[INFO] First odometry message received.")
            return

        dx = x - self.prev_x
        dy = y - self.prev_y
        increment = math.sqrt(dx * dx + dy * dy)

        if increment > 1e-4:
            self.total_distance += increment
            self.append_to_json()

        self.prev_x = x
        self.prev_y = y

    def append_to_json(self):
        timestamp = datetime.now().isoformat()

        # Battery percentage handling
        if self.latest_battery:
            battery_pct = float(self.latest_battery.get("percentage", 0.0)) * 100.0
        else:
            battery_pct = None

        print("Latest battery: " + str(battery_pct)) # Logging on console to know when robot might shut down

        entry = {
            "timestamp": timestamp,
            "total_distance_m": round(self.total_distance, 6),
            "battery": {
                "percentage": float(self.latest_battery.get('percentage', 0.0)) if self.latest_battery else None,
                "voltage": float(self.latest_battery.get('voltage', 0.0)) if self.latest_battery else None,
                "current": float(self.latest_battery.get('current', 0.0)) if self.latest_battery else None,
                "charge": float(self.latest_battery.get('charge', 0.0)) if self.latest_battery else None,
                "capacity": float(self.latest_battery.get('capacity', 0.0)) if self.latest_battery else None,
                "design_capacity": float(self.latest_battery.get('design_capacity', 0.0)) if self.latest_battery else None,
                "present": bool(self.latest_battery.get('present', True)) if self.latest_battery else None,
            }
        }

        # Load existing JSON
        data = []
        if os.path.exists(self.log_file):
            try:
                with open(self.log_file, 'r') as f:
                    data = json.load(f)
            except Exception:
                print("[WARN] Existing log file invalid, creating new file.")
                data = []

        # Append entry
        data.append(entry)

        # Save file
        try:
            with open(self.log_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"[ERROR] Failed to write log file: {e}")
            return

    def spin(self):
        print("[INFO] Logger running. Press CTRL+C to stop.\n")
        try:
            while self.client.is_connected:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n[INFO] Ctrl+C received.")
        finally:
            self.shutdown()

    def shutdown(self):
        print("[INFO] Shutting down subscriber and WebSocket ...")
        self.odom_sub.unsubscribe()
        self.battery_sub.unsubscribe()
        self.client.terminate()
        print("[INFO] Logger stopped cleanly.")


if __name__ == '__main__':
    robot_ip = "192.168.0.51" # Adjust this IP
    logger = RosbridgeDistanceBatteryLogger(robot_ip)
    logger.spin()
