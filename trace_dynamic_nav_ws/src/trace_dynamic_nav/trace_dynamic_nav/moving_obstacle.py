import math

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from ros_gz_interfaces.msg import Entity
from ros_gz_interfaces.srv import SetEntityPose


class MovingObstacle(Node):
    def __init__(self):
        super().__init__('moving_obstacle')
        self.declare_parameter('service_name', '/world/trace_indoor/set_pose')
        self.declare_parameter('entity_name', 'moving_obstacle')
        self.declare_parameter('enabled', True)
        self.declare_parameter('center_x', 0.0)
        self.declare_parameter('center_y', 0.0)
        self.declare_parameter('amplitude_x', 0.0)
        self.declare_parameter('amplitude_y', 0.55)
        self.declare_parameter('period', 6.0)
        self.declare_parameter('delay', 4.0)
        self.declare_parameter('phase', 0.0)
        self.declare_parameter('height', 0.30)
        self.declare_parameter('park_x', 5.0)
        self.declare_parameter('park_y', 3.3)

        self.enabled = bool(self.get_parameter('enabled').value)
        self.center_x = float(self.get_parameter('center_x').value)
        self.center_y = float(self.get_parameter('center_y').value)
        self.amplitude_x = float(self.get_parameter('amplitude_x').value)
        self.amplitude_y = float(self.get_parameter('amplitude_y').value)
        self.period = max(float(self.get_parameter('period').value), 0.1)
        self.delay = max(float(self.get_parameter('delay').value), 0.0)
        self.phase = float(self.get_parameter('phase').value)
        self.height = float(self.get_parameter('height').value)
        self.park_x = float(self.get_parameter('park_x').value)
        self.park_y = float(self.get_parameter('park_y').value)
        self.entity_name = str(self.get_parameter('entity_name').value)

        service_name = str(self.get_parameter('service_name').value)
        self.client = self.create_client(SetEntityPose, service_name)
        self.pose_pub = self.create_publisher(PoseStamped, '/moving_obstacle/pose', 10)
        self.sim_start = None
        self.pending = None
        self.service_announced = False
        self.timer = self.create_timer(0.10, self.update_pose)
        self.get_logger().info(
            f'Configured entity={self.entity_name} enabled={self.enabled} '
            f'period={self.period:.3f}s delay={self.delay:.3f}s')

    def update_pose(self):
        if not self.client.service_is_ready():
            if not self.service_announced:
                self.get_logger().info('Waiting for Gazebo set_pose service')
                self.service_announced = True
            return
        if self.pending is not None and not self.pending.done():
            return

        now = self.get_clock().now()
        if now.nanoseconds == 0:
            return
        if self.sim_start is None:
            self.sim_start = now
        elapsed = (now - self.sim_start).nanoseconds / 1e9
        if not self.enabled:
            x, y = self.park_x, self.park_y
        elif elapsed < self.delay:
            x = self.center_x + self.amplitude_x * math.sin(self.phase)
            y = self.center_y + self.amplitude_y * math.sin(self.phase)
        else:
            angle = (2.0 * math.pi * (elapsed - self.delay) / self.period) + self.phase
            x = self.center_x + self.amplitude_x * math.sin(angle)
            y = self.center_y + self.amplitude_y * math.sin(angle)

        request = SetEntityPose.Request()
        request.entity = Entity(name=self.entity_name, type=Entity.MODEL)
        request.pose.position.x = x
        request.pose.position.y = y
        request.pose.position.z = self.height
        request.pose.orientation.w = 1.0
        self.pending = self.client.call_async(request)
        self.pending.add_done_callback(lambda future: self.handle_response(future, x, y))

    def handle_response(self, future, x, y):
        try:
            response = future.result()
        except Exception as exc:  # noqa: BLE001
            self.get_logger().error(f'set_pose call failed: {exc}')
            return
        if not response.success:
            self.get_logger().error('Gazebo rejected moving obstacle pose')
            return
        message = PoseStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = 'map'
        message.pose.position.x = x
        message.pose.position.y = y
        message.pose.position.z = self.height
        message.pose.orientation.w = 1.0
        self.pose_pub.publish(message)


def main(args=None):
    rclpy.init(args=args)
    node = MovingObstacle()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

