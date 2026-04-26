import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    gazebo_dir = get_package_share_directory('tianracer_gazebo')

    three_lap_runner = Node(
        package='tianracer_gazebo',
        executable='three_lap_runner.py',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'laps': LaunchConfiguration('laps'),
            'waypoints_file': os.path.join(
                gazebo_dir, 'scripts', 'waypoint_race', 'tianracer_racetrack_path.yaml'
            ),
            'spawn_pose_file': os.path.join(gazebo_dir, 'config', 'spawn_pose.yaml'),
        }],
    )

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('use_rviz', default_value='false'),
        DeclareLaunchArgument('laps', default_value='3'),
        DeclareLaunchArgument('max_linear_speed', default_value='1.0'),
        DeclareLaunchArgument('max_angular_speed', default_value='1.4'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(gazebo_dir, 'launch', 'sim_nav2.launch.py')
            ),
            launch_arguments={
                'gui': LaunchConfiguration('gui'),
                'use_rviz': LaunchConfiguration('use_rviz'),
                'publish_initial_pose': 'false',
                'max_linear_speed': LaunchConfiguration('max_linear_speed'),
                'max_angular_speed': LaunchConfiguration('max_angular_speed'),
            }.items(),
        ),
        three_lap_runner,
        RegisterEventHandler(
            OnProcessExit(
                target_action=three_lap_runner,
                on_exit=[
                    EmitEvent(event=Shutdown(reason='three_lap_runner exited')),
                ],
            )
        ),
    ])
