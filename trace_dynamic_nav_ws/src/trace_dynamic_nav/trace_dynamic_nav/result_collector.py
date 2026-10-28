import csv
import json
import math
import os
import time

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped, TwistStamped
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from ros_gz_interfaces.msg import Contacts
from sensor_msgs.msg import LaserScan


def yaw_to_quaternion(yaw):
    return math.sin(yaw / 2.0), math.cos(yaw / 2.0)


class ResultCollector(Node):
    def __init__(self):
        super().__init__('trace_result_collector')
        self.declare_parameter('case_id', '01_nominal_crossing')
        self.declare_parameter('result_dir', '/tmp/trace_dynamic_nav')
        self.declare_parameter('start_x', -4.0)
        self.declare_parameter('start_y', 0.0)
        self.declare_parameter('start_yaw', 0.0)
        self.declare_parameter('goal_x', 4.0)
        self.declare_parameter('goal_y', 0.0)
        self.declare_parameter('goal_yaw', 0.0)
        self.declare_parameter('timeout_sec', 120.0)

        self.case_id = str(self.get_parameter('case_id').value)
        self.result_dir = str(self.get_parameter('result_dir').value)
        self.start = [float(self.get_parameter(name).value) for name in ('start_x', 'start_y', 'start_yaw')]
        self.goal = [float(self.get_parameter(name).value) for name in ('goal_x', 'goal_y', 'goal_yaw')]
        self.timeout_sec = float(self.get_parameter('timeout_sec').value)
        os.makedirs(self.result_dir, exist_ok=True)

        self.initial_pose_pub = self.create_publisher(PoseWithCovarianceStamped, '/initialpose', 10)
        self.action_client = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.create_subscription(Odometry, '/odom', self.on_odom, 20)
        self.create_subscription(LaserScan, '/scan', self.on_scan, 20)
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.on_amcl, 20)
        self.create_subscription(PoseStamped, '/moving_obstacle/pose', self.on_obstacle, 20)
        self.create_subscription(Contacts, '/moving_obstacle/contacts', self.on_contacts, 50)
        self.create_subscription(TwistStamped, '/cmd_vel', self.on_cmd, 20)

        self.wall_start = time.monotonic()
        self.navigation_start = None
        self.finished = False
        self.goal_sent = False
        self.amcl_ready = False
        self.last_odom = None
        self.odom_world_xy = None
        self.path_length = 0.0
        self.min_scan = float('inf')
        self.latest_scan = None
        self.min_obstacle_distance = float('inf')
        self.amcl_xy = None
        self.obstacle_xy = None
        self.odom_samples = 0
        self.amcl_samples = 0
        self.scan_samples = 0
        self.stop_samples = 0
        self.robot_contact_samples = 0
        self.max_contact_depth = 0.0
        self.first_contact_wall_time = None
        self.contact_pairs = set()
        self.samples = []
        self.goal_handle = None
        self.last_server_wait_log = -1
        self.goal_rejections = 0
        self.retry_after = 0.0
        self.last_feedback_log = 0.0
        self.timer = self.create_timer(0.5, self.tick)
        self.get_logger().info(
            f'case={self.case_id} start={self.start} goal={self.goal} timeout={self.timeout_sec}s')

    def on_odom(self, msg):
        xy = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        if self.last_odom is not None:
            self.path_length += math.dist(xy, self.last_odom)
        self.last_odom = xy
        cos_yaw = math.cos(self.start[2])
        sin_yaw = math.sin(self.start[2])
        self.odom_world_xy = (
            self.start[0] + cos_yaw * xy[0] - sin_yaw * xy[1],
            self.start[1] + sin_yaw * xy[0] + cos_yaw * xy[1],
        )
        self.odom_samples += 1
        self.update_obstacle_distance()

    def on_scan(self, msg):
        finite = [value for value in msg.ranges if math.isfinite(value)]
        if finite:
            self.latest_scan = min(finite)
            self.min_scan = min(self.min_scan, self.latest_scan)
        self.scan_samples += 1

    def on_amcl(self, msg):
        self.amcl_xy = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        self.amcl_ready = True
        self.amcl_samples += 1
        self.update_obstacle_distance()

    def on_obstacle(self, msg):
        self.obstacle_xy = (msg.pose.position.x, msg.pose.position.y)
        self.update_obstacle_distance()

    def on_cmd(self, msg):
        if abs(msg.twist.linear.x) < 0.01 and abs(msg.twist.angular.z) < 0.03:
            self.stop_samples += 1

    def on_contacts(self, msg):
        robot_contact = False
        for contact in msg.contacts:
            name_1 = contact.collision1.name
            name_2 = contact.collision2.name
            names = (name_1.lower(), name_2.lower())
            moving_index = next(
                (index for index, name in enumerate(names) if 'moving_obstacle' in name), None)
            if moving_index is None:
                continue
            other_name = names[1 - moving_index]
            if 'burger' not in other_name and 'turtlebot3' not in other_name:
                continue
            robot_contact = True
            self.contact_pairs.add(' <-> '.join(sorted((name_1, name_2))))
            if contact.depths:
                self.max_contact_depth = max(self.max_contact_depth, max(contact.depths))
        if robot_contact:
            self.robot_contact_samples += 1
            if self.first_contact_wall_time is None:
                self.first_contact_wall_time = time.monotonic() - self.wall_start
                self.get_logger().error('Gazebo contact sensor detected robot / moving-obstacle contact')

    def update_obstacle_distance(self):
        if self.odom_world_xy is not None and self.obstacle_xy is not None:
            self.min_obstacle_distance = min(
                self.min_obstacle_distance, math.dist(self.odom_world_xy, self.obstacle_xy))

    def publish_initial_pose(self):
        message = PoseWithCovarianceStamped()
        # Stay behind the newest odom transform during Gazebo startup.
        message.header.stamp = (self.get_clock().now() - Duration(seconds=0.2)).to_msg()
        message.header.frame_id = 'map'
        message.pose.pose.position.x = self.start[0]
        message.pose.pose.position.y = self.start[1]
        z_value, w_value = yaw_to_quaternion(self.start[2])
        message.pose.pose.orientation.z = z_value
        message.pose.pose.orientation.w = w_value
        message.pose.covariance[0] = 0.01
        message.pose.covariance[7] = 0.01
        message.pose.covariance[35] = 0.005
        self.initial_pose_pub.publish(message)

    def tick(self):
        if self.finished:
            return
        elapsed = time.monotonic() - self.wall_start
        current_obstacle_distance = None
        if self.odom_world_xy is not None and self.obstacle_xy is not None:
            current_obstacle_distance = math.dist(self.odom_world_xy, self.obstacle_xy)
        self.samples.append({
            'wall_time_sec': round(elapsed, 3),
            'path_length_m': round(self.path_length, 4),
            'min_scan_m': None if math.isinf(self.min_scan) else round(self.min_scan, 4),
            'latest_scan_m': None if self.latest_scan is None else round(self.latest_scan, 4),
            'min_obstacle_distance_m': None if math.isinf(self.min_obstacle_distance) else round(self.min_obstacle_distance, 4),
            'robot_world_x': None if self.odom_world_xy is None else round(self.odom_world_xy[0], 4),
            'robot_world_y': None if self.odom_world_xy is None else round(self.odom_world_xy[1], 4),
            'obstacle_x': None if self.obstacle_xy is None else round(self.obstacle_xy[0], 4),
            'obstacle_y': None if self.obstacle_xy is None else round(self.obstacle_xy[1], 4),
            'robot_obstacle_distance_m': (
                None if current_obstacle_distance is None else round(current_obstacle_distance, 4)),
            'robot_contact_samples': self.robot_contact_samples,
        })
        if elapsed < 8.0 or not self.amcl_ready:
            self.publish_initial_pose()
        if (not self.goal_sent and elapsed >= 5.0
                and time.monotonic() >= self.retry_after):
            if self.action_client.wait_for_server(timeout_sec=0.0):
                self.send_goal()
            elif int(elapsed) // 10 > self.last_server_wait_log:
                self.last_server_wait_log = int(elapsed) // 10
                self.get_logger().warning('Waiting for /navigate_to_pose action server')
        if elapsed > self.timeout_sec:
            if self.goal_handle is not None:
                self.goal_handle.cancel_goal_async()
            self.finish('TIMEOUT', False, None, 'navigation timeout')

    def send_goal(self):
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.pose.position.x = self.goal[0]
        goal.pose.pose.position.y = self.goal[1]
        z_value, w_value = yaw_to_quaternion(self.goal[2])
        goal.pose.pose.orientation.z = z_value
        goal.pose.pose.orientation.w = w_value
        self.goal_sent = True
        self.navigation_start = time.monotonic()
        self.get_logger().info('Sending NavigateToPose goal')
        future = self.action_client.send_goal_async(goal, feedback_callback=self.on_feedback)
        future.add_done_callback(self.on_goal_response)

    def on_feedback(self, feedback_message):
        feedback = feedback_message.feedback
        now = time.monotonic()
        if now - self.last_feedback_log >= 2.0:
            self.last_feedback_log = now
            self.get_logger().info(
                f'distance_remaining={feedback.distance_remaining:.3f} '
                f'recoveries={feedback.number_of_recoveries}')

    def on_goal_response(self, future):
        self.goal_handle = future.result()
        if not self.goal_handle.accepted:
            self.goal_rejections += 1
            if self.goal_rejections <= 5:
                self.get_logger().warning(
                    'NavigateToPose goal rejected while Nav2 is activating; retrying in 2 seconds')
                self.goal_sent = False
                self.goal_handle = None
                self.navigation_start = None
                self.retry_after = time.monotonic() + 2.0
                return
            self.finish('REJECTED', False, None, 'goal rejected after 5 activation retries')
            return
        self.get_logger().info(f'Goal accepted: {self.goal_handle.goal_id.uuid}')
        result_future = self.goal_handle.get_result_async()
        result_future.add_done_callback(self.on_result)

    def on_result(self, future):
        wrapped = future.result()
        success = wrapped.status == GoalStatus.STATUS_SUCCEEDED and wrapped.result.error_code == 0
        status_name = {
            GoalStatus.STATUS_SUCCEEDED: 'SUCCEEDED',
            GoalStatus.STATUS_ABORTED: 'ABORTED',
            GoalStatus.STATUS_CANCELED: 'CANCELED',
        }.get(wrapped.status, f'STATUS_{wrapped.status}')
        self.finish(status_name, success, int(wrapped.result.error_code), wrapped.result.error_msg)

    def finish(self, status, success, error_code, error_message):
        if self.finished:
            return
        self.finished = True
        duration = None if self.navigation_start is None else time.monotonic() - self.navigation_start
        collision_free = self.robot_contact_samples == 0
        navigation_success = success
        overall_success = navigation_success and collision_free
        if navigation_success and not collision_free:
            error_message = (
                f'Gazebo contact sensor detected {self.robot_contact_samples} robot contact samples')
        result = {
            'case_id': self.case_id,
            'success': overall_success,
            'navigation_success': navigation_success,
            'collision_free': collision_free,
            'status': status,
            'error_code': error_code,
            'error_message': error_message,
            'start': self.start,
            'goal': self.goal,
            'navigation_duration_sec': None if duration is None else round(duration, 3),
            'wall_duration_sec': round(time.monotonic() - self.wall_start, 3),
            'path_length_m': round(self.path_length, 4),
            'min_scan_m': None if math.isinf(self.min_scan) else round(self.min_scan, 4),
            'min_robot_obstacle_distance_m': (
                None if math.isinf(self.min_obstacle_distance) else round(self.min_obstacle_distance, 4)),
            'odom_samples': self.odom_samples,
            'amcl_samples': self.amcl_samples,
            'scan_samples': self.scan_samples,
            'stop_samples': self.stop_samples,
            'robot_contact_samples': self.robot_contact_samples,
            'first_contact_wall_time_sec': (
                None if self.first_contact_wall_time is None else round(self.first_contact_wall_time, 3)),
            'max_contact_depth_m': round(self.max_contact_depth, 6),
            'contact_pairs': sorted(self.contact_pairs),
            'goal_rejections_before_acceptance': self.goal_rejections,
            'localization_mode': 'known_start_plus_gazebo_odom',
            'final_odom_relative_xy': None if self.last_odom is None else [
                round(self.last_odom[0], 4), round(self.last_odom[1], 4)],
            'final_localized_xy': None if self.odom_world_xy is None else [
                round(self.odom_world_xy[0], 4), round(self.odom_world_xy[1], 4)],
            'final_goal_distance_m': None if self.odom_world_xy is None else round(
                math.dist(self.odom_world_xy, self.goal[:2]), 4),
        }
        json_path = os.path.join(self.result_dir, 'result.json')
        with open(json_path, 'w', encoding='utf-8') as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
        csv_path = os.path.join(self.result_dir, 'samples.csv')
        with open(csv_path, 'w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=self.samples[0].keys())
            writer.writeheader()
            writer.writerows(self.samples)
        self.get_logger().info('TRACE_RESULT ' + json.dumps(result, ensure_ascii=False))
        self.create_timer(1.0, self.shutdown_once)

    def shutdown_once(self):
        if rclpy.ok():
            rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = ResultCollector()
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

