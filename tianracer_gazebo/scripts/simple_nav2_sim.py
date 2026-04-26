#!/usr/bin/env python3

import math
import os
import time
from typing import List, Tuple

import numpy as np
import rclpy
import yaml
from gazebo_msgs.msg import EntityState
from gazebo_msgs.srv import SetEntityState
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from tf2_ros import TransformBroadcaster


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def quaternion_from_yaw(yaw: float) -> Tuple[float, float, float, float]:
    half = yaw * 0.5
    return (0.0, 0.0, math.sin(half), math.cos(half))


def next_token(stream) -> bytes:
    token = bytearray()
    while True:
        ch = stream.read(1)
        if not ch:
            break
        if ch == b'#':
            stream.readline()
            continue
        if ch.isspace():
            if token:
                break
            continue
        token.extend(ch)
    if not token:
        raise EOFError('Unexpected end of file while parsing PGM header')
    return bytes(token)


def load_pgm(path: str) -> np.ndarray:
    with open(path, 'rb') as stream:
        magic = next_token(stream)
        if magic not in (b'P5', b'P2'):
            raise ValueError(f'Unsupported PGM format {magic!r} in {path}')
        width = int(next_token(stream))
        height = int(next_token(stream))
        max_value = int(next_token(stream))
        if max_value > 255:
            raise ValueError(f'Only 8-bit PGM files are supported: {path}')
        if magic == b'P5':
            data = np.frombuffer(stream.read(width * height), dtype=np.uint8)
        else:
            data = np.array(
                [int(next_token(stream)) for _ in range(width * height)],
                dtype=np.uint8,
            )
    return data.reshape((height, width))


class SimpleNav2Sim(Node):
    def __init__(self) -> None:
        super().__init__('simple_nav2_sim')

        self.declare_parameter('model_name', 'tianracer')
        self.declare_parameter('map_yaml', '')
        self.declare_parameter('odom_frame', 'odom')
        self.declare_parameter('base_frame', 'base_footprint')
        self.declare_parameter('scan_frame', 'base_link')
        self.declare_parameter('initial_x', -0.0625)
        self.declare_parameter('initial_y', -0.44833553840890483)
        self.declare_parameter('initial_yaw', 1.5707963267948966)
        self.declare_parameter('model_z', 0.08)
        self.declare_parameter('display_map_in_gazebo', True)
        self.declare_parameter('gazebo_x_from_map_x', 0.0)
        self.declare_parameter('gazebo_x_from_map_y', 0.989141848375)
        self.declare_parameter('gazebo_x_offset', 1.900135789360)
        self.declare_parameter('gazebo_y_from_map_x', -0.986581442836)
        self.declare_parameter('gazebo_y_from_map_y', 0.0)
        self.declare_parameter('gazebo_y_offset', -1.522402730613)
        self.declare_parameter('update_rate', 30.0)
        self.declare_parameter('scan_rate', 8.0)
        self.declare_parameter('robot_radius', 0.22)
        self.declare_parameter('enforce_map_collision', False)
        self.declare_parameter('max_linear_speed', 1.0)
        self.declare_parameter('max_angular_speed', 1.4)
        self.declare_parameter('scan_samples', 361)
        self.declare_parameter('scan_angle_min', -2.35619449)
        self.declare_parameter('scan_angle_max', 2.35619449)
        self.declare_parameter('scan_range_min', 0.05)
        self.declare_parameter('scan_range_max', 8.0)

        self.model_name = self.get_parameter('model_name').value
        self.odom_frame = self.get_parameter('odom_frame').value
        self.base_frame = self.get_parameter('base_frame').value
        self.scan_frame = self.get_parameter('scan_frame').value
        self.x = float(self.get_parameter('initial_x').value)
        self.y = float(self.get_parameter('initial_y').value)
        self.yaw = float(self.get_parameter('initial_yaw').value)
        self.model_z = float(self.get_parameter('model_z').value)
        self.display_map_in_gazebo = bool(self.get_parameter('display_map_in_gazebo').value)
        self.gazebo_x_from_map_x = float(self.get_parameter('gazebo_x_from_map_x').value)
        self.gazebo_x_from_map_y = float(self.get_parameter('gazebo_x_from_map_y').value)
        self.gazebo_x_offset = float(self.get_parameter('gazebo_x_offset').value)
        self.gazebo_y_from_map_x = float(self.get_parameter('gazebo_y_from_map_x').value)
        self.gazebo_y_from_map_y = float(self.get_parameter('gazebo_y_from_map_y').value)
        self.gazebo_y_offset = float(self.get_parameter('gazebo_y_offset').value)
        self.robot_radius = float(self.get_parameter('robot_radius').value)
        self.enforce_map_collision = bool(self.get_parameter('enforce_map_collision').value)
        self.max_linear_speed = float(self.get_parameter('max_linear_speed').value)
        self.max_angular_speed = float(self.get_parameter('max_angular_speed').value)
        self.scan_samples = int(self.get_parameter('scan_samples').value)
        self.scan_angle_min = float(self.get_parameter('scan_angle_min').value)
        self.scan_angle_max = float(self.get_parameter('scan_angle_max').value)
        self.scan_range_min = float(self.get_parameter('scan_range_min').value)
        self.scan_range_max = float(self.get_parameter('scan_range_max').value)
        self.scan_step = max(0.02, 0.5 * 0.025)

        map_yaml_path = self.get_parameter('map_yaml').value
        if not map_yaml_path:
            raise ValueError('Parameter map_yaml must be provided')
        self._load_map(map_yaml_path)

        self.command_linear = 0.0
        self.command_angular = 0.0
        self.actual_linear = 0.0
        self.actual_angular = 0.0
        self.last_update_time = self.get_clock().now()
        self.service_ready_logged = False
        self.last_service_wait_log = 0.0
        self.pending_state_future = None

        self.cmd_sub = self.create_subscription(Twist, 'cmd_vel', self.cmd_callback, 10)
        self.odom_pub = self.create_publisher(Odometry, 'odom', 20)
        self.scan_pub = self.create_publisher(LaserScan, 'scan', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        self.set_state_client = self.create_client(SetEntityState, '/gazebo/set_entity_state')

        update_rate = float(self.get_parameter('update_rate').value)
        scan_rate = float(self.get_parameter('scan_rate').value)
        self.motion_timer = self.create_timer(1.0 / update_rate, self.motion_timer_callback)
        self.scan_timer = self.create_timer(1.0 / scan_rate, self.scan_timer_callback)

        self.get_logger().info(
            f'Loaded map {os.path.basename(map_yaml_path)} with size '
            f'{self.map_width}x{self.map_height} and resolution {self.resolution:.3f}m'
        )
        if self.display_map_in_gazebo:
            self.get_logger().info(
                'Displaying map-frame poses in Gazebo with affine transform: '
                'gazebo_x = '
                f'{self.gazebo_x_from_map_x:.6f} * map_x + '
                f'{self.gazebo_x_from_map_y:.6f} * map_y + '
                f'{self.gazebo_x_offset:.6f}, gazebo_y = '
                f'{self.gazebo_y_from_map_x:.6f} * map_x + '
                f'{self.gazebo_y_from_map_y:.6f} * map_y + '
                f'{self.gazebo_y_offset:.6f}'
            )

    def _load_map(self, map_yaml_path: str) -> None:
        with open(map_yaml_path, 'r', encoding='utf-8') as stream:
            map_info = yaml.safe_load(stream)

        image_path = map_info['image']
        if not os.path.isabs(image_path):
            image_path = os.path.join(os.path.dirname(map_yaml_path), image_path)

        image = load_pgm(image_path)
        if int(map_info.get('negate', 0)) == 1:
            image = 255 - image

        self.resolution = float(map_info['resolution'])
        self.origin_x = float(map_info['origin'][0])
        self.origin_y = float(map_info['origin'][1])
        self.origin_yaw = float(map_info['origin'][2])
        self.origin_cos = math.cos(-self.origin_yaw)
        self.origin_sin = math.sin(-self.origin_yaw)
        self.map_image = image
        self.map_height, self.map_width = image.shape
        occupied_threshold = int(255.0 * (1.0 - float(map_info['occupied_thresh'])))
        self.occupied_mask = image <= occupied_threshold
        self.beam_angles = np.linspace(
            self.scan_angle_min,
            self.scan_angle_max,
            self.scan_samples,
            dtype=np.float64,
        )

    def cmd_callback(self, msg: Twist) -> None:
        self.command_linear = clamp(msg.linear.x, -self.max_linear_speed, self.max_linear_speed)
        self.command_angular = clamp(msg.angular.z, -self.max_angular_speed, self.max_angular_speed)

    def motion_timer_callback(self) -> None:
        now = self.get_clock().now()
        dt = (now - self.last_update_time).nanoseconds / 1e9
        self.last_update_time = now
        if dt <= 0.0:
            return

        self.actual_linear = self.command_linear
        self.actual_angular = self.command_angular

        new_yaw = normalize_angle(self.yaw + self.actual_angular * dt)
        mid_yaw = normalize_angle(self.yaw + 0.5 * self.actual_angular * dt)
        new_x = self.x + self.actual_linear * math.cos(mid_yaw) * dt
        new_y = self.y + self.actual_linear * math.sin(mid_yaw) * dt

        if (not self.enforce_map_collision) or self.is_pose_free(new_x, new_y):
            self.x = new_x
            self.y = new_y
        else:
            self.actual_linear = 0.0

        self.yaw = new_yaw
        self.publish_odometry(now)
        self.publish_tf(now)
        self.push_pose_to_gazebo()

    def scan_timer_callback(self) -> None:
        msg = LaserScan()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.scan_frame
        msg.angle_min = float(self.scan_angle_min)
        msg.angle_max = float(self.scan_angle_max)
        msg.angle_increment = float(
            (self.scan_angle_max - self.scan_angle_min) / (self.scan_samples - 1)
        )
        msg.time_increment = 0.0
        msg.scan_time = 0.0
        msg.range_min = float(self.scan_range_min)
        msg.range_max = float(self.scan_range_max)
        msg.ranges = [self.cast_single_ray(angle) for angle in self.beam_angles]
        self.scan_pub.publish(msg)

    def publish_odometry(self, now) -> None:
        msg = Odometry()
        msg.header.stamp = now.to_msg()
        msg.header.frame_id = self.odom_frame
        msg.child_frame_id = self.base_frame
        msg.pose.pose.position.x = self.x
        msg.pose.pose.position.y = self.y
        msg.pose.pose.position.z = 0.0
        qx, qy, qz, qw = quaternion_from_yaw(self.yaw)
        msg.pose.pose.orientation.x = qx
        msg.pose.pose.orientation.y = qy
        msg.pose.pose.orientation.z = qz
        msg.pose.pose.orientation.w = qw
        msg.pose.covariance = [
            1e-3, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 1e-3, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 1e6, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 1e6, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 1e6, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 1e-2,
        ]
        msg.twist.twist.linear.x = self.actual_linear
        msg.twist.twist.angular.z = self.actual_angular
        msg.twist.covariance = [
            1e-3, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 1e-3, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 1e6, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 1e6, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 1e6, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 1e-2,
        ]
        self.odom_pub.publish(msg)

    def publish_tf(self, now) -> None:
        tf_msg = TransformStamped()
        tf_msg.header.stamp = now.to_msg()
        tf_msg.header.frame_id = self.odom_frame
        tf_msg.child_frame_id = self.base_frame
        tf_msg.transform.translation.x = self.x
        tf_msg.transform.translation.y = self.y
        tf_msg.transform.translation.z = 0.0
        qx, qy, qz, qw = quaternion_from_yaw(self.yaw)
        tf_msg.transform.rotation.x = qx
        tf_msg.transform.rotation.y = qy
        tf_msg.transform.rotation.z = qz
        tf_msg.transform.rotation.w = qw
        self.tf_broadcaster.sendTransform(tf_msg)

    def push_pose_to_gazebo(self) -> None:
        if not self.set_state_client.service_is_ready():
            if self.set_state_client.wait_for_service(timeout_sec=0.0):
                if not self.service_ready_logged:
                    self.get_logger().info('/gazebo/set_entity_state is ready')
                    self.service_ready_logged = True
            else:
                now = time.monotonic()
                if now - self.last_service_wait_log > 5.0:
                    self.last_service_wait_log = now
                    self.get_logger().warn(
                        'Waiting for /gazebo/set_entity_state; load libgazebo_ros_state.so '
                        'if the Gazebo GUI model is not moving'
                    )
                return

        if self.pending_state_future is not None and not self.pending_state_future.done():
            return

        request = SetEntityState.Request()
        request.state = EntityState()
        request.state.name = self.model_name
        request.state.reference_frame = 'world'
        gazebo_x, gazebo_y, gazebo_yaw = self.map_pose_to_gazebo(self.x, self.y, self.yaw)
        request.state.pose.position.x = gazebo_x
        request.state.pose.position.y = gazebo_y
        request.state.pose.position.z = self.model_z
        qx, qy, qz, qw = quaternion_from_yaw(gazebo_yaw)
        request.state.pose.orientation.x = qx
        request.state.pose.orientation.y = qy
        request.state.pose.orientation.z = qz
        request.state.pose.orientation.w = qw
        request.state.twist.linear.x = 0.0
        request.state.twist.linear.y = 0.0
        request.state.twist.linear.z = 0.0
        request.state.twist.angular.x = 0.0
        request.state.twist.angular.y = 0.0
        request.state.twist.angular.z = 0.0
        self.pending_state_future = self.set_state_client.call_async(request)

    def map_pose_to_gazebo(self, x: float, y: float, yaw: float) -> Tuple[float, float, float]:
        if not self.display_map_in_gazebo:
            return x, y, yaw

        gazebo_x = (
            self.gazebo_x_from_map_x * x
            + self.gazebo_x_from_map_y * y
            + self.gazebo_x_offset
        )
        gazebo_y = (
            self.gazebo_y_from_map_x * x
            + self.gazebo_y_from_map_y * y
            + self.gazebo_y_offset
        )

        map_heading_x = math.cos(yaw)
        map_heading_y = math.sin(yaw)
        gazebo_heading_x = (
            self.gazebo_x_from_map_x * map_heading_x
            + self.gazebo_x_from_map_y * map_heading_y
        )
        gazebo_heading_y = (
            self.gazebo_y_from_map_x * map_heading_x
            + self.gazebo_y_from_map_y * map_heading_y
        )
        gazebo_yaw = math.atan2(gazebo_heading_y, gazebo_heading_x)
        return gazebo_x, gazebo_y, gazebo_yaw

    def world_to_map_indices(self, x: float, y: float) -> Tuple[int, int]:
        dx = x - self.origin_x
        dy = y - self.origin_y
        map_x = (self.origin_cos * dx) - (self.origin_sin * dy)
        map_y = (self.origin_sin * dx) + (self.origin_cos * dy)
        col = int(map_x / self.resolution)
        row_from_bottom = int(map_y / self.resolution)
        row = self.map_height - 1 - row_from_bottom
        return row, col

    def is_occupied(self, x: float, y: float) -> bool:
        row, col = self.world_to_map_indices(x, y)
        if row < 0 or row >= self.map_height or col < 0 or col >= self.map_width:
            return True
        return bool(self.occupied_mask[row, col])

    def is_pose_free(self, x: float, y: float) -> bool:
        offsets: List[Tuple[float, float]] = [(0.0, 0.0)]
        for angle in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False):
            offsets.append(
                (
                    x + self.robot_radius * math.cos(angle),
                    y + self.robot_radius * math.sin(angle),
                )
            )
        return all(not self.is_occupied(px, py) for px, py in offsets)

    def cast_single_ray(self, relative_angle: float) -> float:
        beam_yaw = self.yaw + float(relative_angle)
        cos_a = math.cos(beam_yaw)
        sin_a = math.sin(beam_yaw)
        distance = self.scan_range_min
        while distance < self.scan_range_max:
            x = self.x + distance * cos_a
            y = self.y + distance * sin_a
            if self.is_occupied(x, y):
                return float(distance)
            distance += self.scan_step
        return float(self.scan_range_max)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = SimpleNav2Sim()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
