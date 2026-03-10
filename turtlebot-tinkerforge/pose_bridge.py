import rclpy
from pose_provider import PoseProviderTF
from threading import Thread

class PoseBridge:
    """Runs the PoseProviderTF node in the background for external use."""

    def __init__(self):
        rclpy.init()
        self.node = PoseProviderTF()
        self.thread = Thread(target=self._spin, daemon=True)
        self.thread.start()

    def _spin(self):
        """Run rclpy.spin() in a background thread."""
        try:
            rclpy.spin(self.node)
        except KeyboardInterrupt:
            pass
        finally:
            rclpy.shutdown()

    def get_pose(self):
        """Return the latest PoseStamped (or None if not yet available)."""
        return self.node.get_current_pose()