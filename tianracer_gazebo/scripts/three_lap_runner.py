#!/usr/bin/env python3

import math
import time
from typing import Iterable, List, Optional, Sequence

import rclpy
import yaml
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def yaw_from_quaternion(z: float, w: float) -> float:
    return 2.0 * math.atan2(z, w)


def make_pose_stamped(clock, x: float, y: float, yaw: float) -> PoseStamped:
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = clock.now().to_msg()
    pose.pose.position.x = float(x)
    pose.pose.position.y = float(y)
    pose.pose.position.z = 0.0
    pose.pose.orientation.z = math.sin(yaw * 0.5)
    pose.pose.orientation.w = math.cos(yaw * 0.5)
    return pose


def load_waypoints(path: str) -> List[dict]:
    with open(path, 'r', encoding='utf-8') as stream:
        data = yaml.safe_load(stream)
    return data.get('waypoints', [])


def point_distance(a: Sequence[float], b: Sequence[float]) -> float:
    return math.hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))


def first_distinct_point(
    points: Optional[List[list]],
    current: Sequence[float],
    min_distance: float = 1.0e-6,
) -> Optional[Sequence[float]]:
    if not points:
        return None
    for point in points:
        if point_distance(point, current) > min_distance:
            return point
    return None


def infer_point_yaw(
    points: List[list],
    index: int,
    next_points: Optional[List[list]] = None,
) -> float:
    point = points[index]
    x = float(point[0])
    y = float(point[1])

    target = points[index + 1] if index + 1 < len(points) else None
    if target is not None and point_distance(point, target) <= 1.0e-6:
        target = None

    if target is None:
        target = first_distinct_point(next_points, point)

    if target is not None:
        return math.atan2(float(target[1]) - y, float(target[0]) - x)

    if index > 0:
        previous = points[index - 1]
        if point_distance(previous, point) > 1.0e-6:
            return math.atan2(y - float(previous[1]), x - float(previous[0]))

    return 0.0


def points_to_entries(
    points: List[list],
    next_points: Optional[List[list]] = None,
) -> List[tuple]:
    entries = []
    for index, point in enumerate(points):
        x = float(point[0])
        y = float(point[1])
        if len(point) > 2:
            yaw = float(point[2])
        else:
            yaw = infer_point_yaw(points, index, next_points)
        entries.append((x, y, yaw))
    return entries


def load_path_entries(path: str, laps: int) -> List[tuple]:
    with open(path, 'r', encoding='utf-8') as stream:
        data = yaml.safe_load(stream)

    if 'entry_points' in data or 'cycle_points' in data:
        points = data.get('entry_points', []) + (data.get('cycle_points', []) * laps)
        return points_to_entries(points)

    if 'path_points' in data:
        return points_to_entries(data.get('path_points', []) * laps)

    entries = []
    for _ in range(laps):
        for waypoint in data.get('waypoints', []):
            pose = waypoint['pose']
            position = pose['position']
            orientation = pose['orientation']
            entries.append((
                float(position['x']),
                float(position['y']),
                yaw_from_quaternion(
                    float(orientation.get('z', 0.0)),
                    float(orientation.get('w', 1.0)),
                ),
            ))
    return entries


def load_path_groups(path: str, laps: int) -> List[List[tuple]]:
    with open(path, 'r', encoding='utf-8') as stream:
        data = yaml.safe_load(stream)

    if 'segments' in data:
        raw_groups = []
        entry_points = data.get('entry_points', [])
        if entry_points:
            raw_groups.append(entry_points)

        segment_groups = data.get('segments', [])
        for _ in range(laps):
            raw_groups.extend(segment_groups)

        groups = []
        for index, group in enumerate(raw_groups):
            next_group = raw_groups[index + 1] if index + 1 < len(raw_groups) else None
            groups.append(points_to_entries(group, next_group))
        return groups

    return [load_path_entries(path, laps)]


def to_pose(clock, waypoint: dict) -> PoseStamped:
    pose = waypoint['pose']
    position = pose['position']
    orientation = pose['orientation']
    yaw = yaw_from_quaternion(float(orientation.get('z', 0.0)), float(orientation.get('w', 1.0)))
    return make_pose_stamped(clock, position['x'], position['y'], yaw)


def path_entries_to_poses(clock, entries: Iterable[tuple]) -> List[PoseStamped]:
    poses: List[PoseStamped] = []
    for x, y, yaw in entries:
        poses.append(make_pose_stamped(clock, x, y, yaw))
    return poses


def build_path(clock, entries: Iterable[tuple]) -> Path:
    path = Path()
    path.header.frame_id = 'map'
    path.header.stamp = clock.now().to_msg()
    path.poses = path_entries_to_poses(clock, entries)
    for pose in path.poses:
        pose.header.stamp = path.header.stamp
    return path


def main(args=None) -> None:
    rclpy.init(args=args)

    navigator = BasicNavigator('three_lap_runner')
    navigator.declare_parameter('waypoints_file', '')
    navigator.declare_parameter('spawn_pose_file', '')
    navigator.declare_parameter('laps', 3)

    waypoints_file = navigator.get_parameter('waypoints_file').value
    spawn_pose_file = navigator.get_parameter('spawn_pose_file').value
    laps = int(navigator.get_parameter('laps').value)

    if not waypoints_file or not spawn_pose_file:
        raise ValueError('waypoints_file and spawn_pose_file parameters are required')

    spawn_entries = load_waypoints(spawn_pose_file)
    if not spawn_entries:
        raise ValueError(f'No spawn pose found in {spawn_pose_file}')
    initial_pose = to_pose(navigator.get_clock(), spawn_entries[0])
    navigator.setInitialPose(initial_pose)
    navigator.get_logger().info(
        f'Set initial pose to x={initial_pose.pose.position.x:.2f}, '
        f'y={initial_pose.pose.position.y:.2f}'
    )

    time.sleep(1.0)
    navigator.waitUntilNav2Active(localizer='amcl')

    path_groups = load_path_groups(waypoints_file, laps)
    if not path_groups:
        raise ValueError(f'No waypoints found in {waypoints_file}')

    total_segments = len(path_groups)
    navigator.get_logger().info(
        f'Starting followPath with {total_segments} segment(s) for {laps} lap(s)'
    )

    final_result = TaskResult.SUCCEEDED
    for segment_index, path_entries in enumerate(path_groups, start=1):
        path = build_path(navigator.get_clock(), path_entries)
        navigator.get_logger().info(
            f'Executing path segment {segment_index}/{total_segments} with {len(path.poses)} poses'
        )
        navigator.followPath(path)

        last_report_time = time.monotonic()
        while not navigator.isTaskComplete():
            feedback = navigator.getFeedback()
            if feedback is None:
                continue
            now = time.monotonic()
            if now - last_report_time > 5.0:
                last_report_time = now
                distance = getattr(feedback, 'distance_to_goal', None)
                speed = getattr(feedback, 'speed', None)
                if distance is not None and speed is not None:
                    navigator.get_logger().info(
                        f'Segment {segment_index}/{total_segments}: '
                        f'distance_to_goal={distance:.2f} m, speed={speed:.2f} m/s'
                    )
                else:
                    navigator.get_logger().info(
                        f'Segment {segment_index}/{total_segments} is still running'
                    )

        final_result = navigator.getResult()
        if final_result != TaskResult.SUCCEEDED:
            break
        navigator.get_logger().info(f'Path segment {segment_index}/{total_segments} succeeded')

    if final_result == TaskResult.SUCCEEDED:
        navigator.get_logger().info('Three-lap demo finished successfully')
    elif final_result == TaskResult.CANCELED:
        navigator.get_logger().error('Three-lap demo was canceled')
    else:
        navigator.get_logger().error('Three-lap demo failed')

    navigator.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
