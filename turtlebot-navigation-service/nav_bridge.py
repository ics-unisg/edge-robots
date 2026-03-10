#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from std_msgs.msg import String
from geometry_msgs.msg import PoseWithCovarianceStamped
import json
import math

class NavBridge(Node):

    def __init__(self):
        super().__init__('nav_bridge')

        # Subscribe to JSON navigation goals from FastAPI
        self._goal_sub = self.create_subscription(
            String,
            '/nav_bridge/goal',
            self._on_goal_msg,
            10
        )

        # Publish JSON results back to FastAPI
        self._result_pub = self.create_publisher(
            String,
            '/nav_bridge/result',
            10
        )

        # Subscribe to AMCL pose for early success detection
        self.create_subscription(
            PoseWithCovarianceStamped,
            '/amcl_pose',
            self._amcl_cb,
            10
        )

        # ROS2 Nav2 NavigateToPose action
        self._action_client = ActionClient(self, NavigateToPose, '/navigate_to_pose')

        self.latest_pose = None

        self.goal_active = False
        self.sent_result = False
        self.target_x = None
        self.target_y = None
        self.target_yaw = None

        self.get_logger().info("nav_bridge is running and waiting for goals...")


    # ---------------------------
    # AMCL pose callback
    # ---------------------------
    def _amcl_cb(self, msg):
        self.latest_pose = msg.pose.pose


    # ---------------------------
    # Handle incoming goal
    # ---------------------------
    def _on_goal_msg(self, msg: String):
        self.get_logger().info(f"Received goal: {msg.data}")

        try:
            payload = json.loads(msg.data)
            x = float(payload["x"])
            y = float(payload["y"])
            yaw = float(payload.get("yaw", 0.0))
        except Exception as e:
            self.get_logger().error(f"Invalid JSON goal: {e}")
            return

        # Save goal
        self.target_x = x
        self.target_y = y
        self.target_yaw = yaw
        self.goal_active = True
        self.sent_result = False

        # Send goal to Nav2
        goal_msg = self._make_goal_msg(x, y, yaw)
        send_future = self._action_client.send_goal_async(goal_msg)
        send_future.add_done_callback(self._on_goal_response)

        # Start periodic arrival checker
        self._start_arrival_checker()


    # ---------------------------
    # Create NavigateToPose goal
    # ---------------------------
    def _make_goal_msg(self, x, y, yaw):
        from tf_transformations import quaternion_from_euler

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y
        goal.pose.pose.position.z = 0.0

        q = quaternion_from_euler(0, 0, yaw)
        goal.pose.pose.orientation.x = q[0]
        goal.pose.pose.orientation.y = q[1]
        goal.pose.pose.orientation.z = q[2]
        goal.pose.pose.orientation.w = q[3]

        return goal


    # ---------------------------
    # Nav2 goal accepted
    # ---------------------------
    def _on_goal_response(self, future):
        try:
            goal_handle = future.result()
        except Exception as e:
            self._publish_result({"status": "error", "error": str(e)})
            self.goal_active = False
            return

        if not goal_handle.accepted:
            self._publish_result({"status": "rejected"})
            self.goal_active = False
            return

        self.get_logger().info("Goal accepted by Nav2")

        # Wait for Nav2's final result but do NOT block the client
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._on_nav2_final_result)


    # ---------------------------
    # Nav2 final result (fallback)
    # ---------------------------
    def _on_nav2_final_result(self, future):
        if self.sent_result:
            return  # Early result already published

        try:
            _ = future.result()
            out = {"status": "succeeded"}
        except Exception as e:
            out = {"status": "error", "error": str(e)}

        self._publish_result(out)
        self.sent_result = True
        self.goal_active = False


    # ---------------------------
    # Periodic arrival checker
    # ---------------------------
    def _start_arrival_checker(self):
        if hasattr(self, "_arrival_timer"):
            self._arrival_timer.cancel()

        self._arrival_timer = self.create_timer(0.25, self._check_arrival)


    def _check_arrival(self):
        if not self.goal_active:
            return
        if self.sent_result:
            return
        if self.latest_pose is None:
            return

        px = self.latest_pose.position.x
        py = self.latest_pose.position.y

        dx = px - self.target_x
        dy = py - self.target_y
        dist = math.sqrt(dx*dx + dy*dy)

        # ✔ Detect arrival early
        if dist < 0.25:
            self.get_logger().info("Robot reached target — publishing early success.")
            self._publish_result({"status": "arrived", "distance": dist})
            self.sent_result = True
            self.goal_active = False


    # ---------------------------
    # JSON publish helper
    # ---------------------------
    def _publish_result(self, result_dict):
        msg = String()
        msg.data = json.dumps(result_dict)
        self._result_pub.publish(msg)


# ---------------------------
# Main
# ---------------------------
def main():
    rclpy.init()
    node = NavBridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
