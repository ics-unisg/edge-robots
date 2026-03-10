#!/usr/bin/env python3
"""
TF2 Pose Provider + Bridge Example
----------------------------------
This script shows how to access the robot's current pose (map → base_link)
from any external Python code that is *not* a ROS 2 node.

Architecture:
 - PoseProviderTF: a ROS 2 node that periodically queries TF2 for map→base_link
 - PoseBridge: runs PoseProviderTF in a background thread and provides
   a simple .get_pose() API for external (non-ROS) Python code.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from tf2_ros import Buffer, TransformListener
from threading import Thread, Lock
import rclpy.time
import math
import time

# --------------------------------------------------------------
# ROS 2 Pose Provider Node
# --------------------------------------------------------------


class PoseProviderTF(Node):
    """ROS 2 node that keeps the latest map→base_link transform as a PoseStamped."""

    def __init__(self):
        super().__init__('pose_provider_tf')
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self._lock = Lock()
        self._latest_pose = None

        # Run the lookup every 0.5s (2 Hz)
        self.timer = self.create_timer(0.5, self.lookup_pose)

    def lookup_pose(self):
        try:
            trans = self.tf_buffer.lookup_transform(
                'map', 'base_link', rclpy.time.Time()
            )

            pose = PoseStamped()
            pose.header = trans.header
            pose.pose.position.x = trans.transform.translation.x
            pose.pose.position.y = trans.transform.translation.y
            pose.pose.position.z = trans.transform.translation.z
            pose.pose.orientation = trans.transform.rotation

            with self._lock:
                self._latest_pose = pose

        except Exception as e:
            pass

    def get_current_pose(self):
        """Thread-safe access to the most recent PoseStamped (or None)."""
        with self._lock:
            return self._latest_pose