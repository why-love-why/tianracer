#!/usr/bin/env python3

import math

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.node import Node


class InitialPosePublisher(Node):
    def __init__(self) -> None:
        super().__init__('tianracer_initial_pose')

        self.declare_parameter('frame_id', 'map')
        self.declare_parameter('x', 0.0)
        self.declare_parameter('y', 0.0)
        self.declare_parameter('yaw', 0.0)
        self.declare_parameter('delay_sec', 3.0)
        self.declare_parameter('repeat_count', 5)
        self.declare_parameter('repeat_interval_sec', 0.8)

        self.frame_id = self.get_parameter('frame_id').value
        self.x = float(self.get_parameter('x').value)
        self.y = float(self.get_parameter('y').value)
        self.yaw = float(self.get_parameter('yaw').value)
        self.repeat_count = int(self.get_parameter('repeat_count').value)
        self.repeat_interval_sec = float(self.get_parameter('repeat_interval_sec').value)
        delay_sec = float(self.get_parameter('delay_sec').value)

        self.publisher = self.create_publisher(PoseWithCovarianceStamped, 'initialpose', 10)
        self.timer = self.create_timer(delay_sec, self.start_publishing)
        self.active_timer = None
        self.publish_count = 0

    def start_publishing(self) -> None:
        self.timer.cancel()
        self.publish_once()
        if self.repeat_count > 1:
            self.active_timer = self.create_timer(self.repeat_interval_sec, self.publish_once)

    def publish_once(self) -> None:
        if self.publish_count >= self.repeat_count:
            if self.active_timer is not None:
                self.active_timer.cancel()
            self.get_logger().info('Initial pose publishing finished')
            self.destroy_node()
            return

        msg = PoseWithCovarianceStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        msg.pose.pose.position.x = self.x
        msg.pose.pose.position.y = self.y
        msg.pose.pose.position.z = 0.0
        msg.pose.pose.orientation.z = math.sin(self.yaw * 0.5)
        msg.pose.pose.orientation.w = math.cos(self.yaw * 0.5)
        msg.pose.covariance = [
            0.25, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.25, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0685,
        ]
        self.publisher.publish(msg)
        self.publish_count += 1
        self.get_logger().info(
            f'Published initial pose {self.publish_count}/{self.repeat_count}: '
            f'x={self.x:.3f}, y={self.y:.3f}, yaw={self.yaw:.3f}'
        )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = InitialPosePublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            if hasattr(node, 'context') and node.context.ok():
                try:
                    node.destroy_node()
                except Exception:
                    pass
            rclpy.shutdown()


if __name__ == '__main__':
    main()
