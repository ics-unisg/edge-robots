#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from action_msgs.msg import GoalStatusArray
import json
from datetime import datetime


class NavGoalStatusLogger(Node):
    def __init__(self):
        super().__init__('nav_goal_status_logger')

        self.subscription = self.create_subscription(
            GoalStatusArray,
            '/navigate_to_pose/_action/status',
            self.callback,
            10
        )

        self.log_file = "nav_goal_status_log.jsonl"
        self.logged_goal_ids = set()

        self.get_logger().info(f"Logging accepted navigation goals to {self.log_file}")

    def callback(self, msg):
        # msg.status_list is a list of GoalStatus
        for status in msg.status_list:
            uuid_bytes = bytes(status.goal_info.goal_id.uuid)
            uuid_hex = uuid_bytes.hex()

            # Only log when a NEW goal is first detected
            if uuid_hex not in self.logged_goal_ids:
                self.logged_goal_ids.add(uuid_hex)

                timestamp = datetime.now().isoformat()
                log_entry = {
                    "timestamp": timestamp,
                    "goal_uuid": uuid_hex,
                    "status": status.status  # status value from action_msgs/GoalStatus
                }

                with open(self.log_file, "a") as f:
                    f.write(json.dumps(log_entry) + "\n")

                self.get_logger().info(f"Logged accepted goal UUID: {uuid_hex}")


def main(args=None):
    rclpy.init(args=args)
    node = NavGoalStatusLogger()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
