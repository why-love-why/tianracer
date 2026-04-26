import os
from ament_index_python.packages import get_package_share_directory, PackageNotFoundError
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, LogInfo
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

default_namespace = os.environ.get("TIANBOT_NAME", "")

def _has_package(package_name):
    try:
        get_package_share_directory(package_name)
        return True
    except PackageNotFoundError:
        return False

def _default_enable_lidar():
    lidar = os.environ.get("TIANRACER_LIDAR", "oradar_lidar")
    if "oradar" in lidar:
        return _has_package("oradar_lidar")
    if "richbeam" in lidar:
        return _has_package("lakibeam1")
    if "rplidar" in lidar:
        return _has_package("rplidar_ros2")
    if "velodyne" in lidar:
        return _has_package("velodyne")
    if "osight" in lidar or "rslidar" in lidar:
        return True
    return False

def generate_launch_description():

    namespace = LaunchConfiguration(
        'namespace',
        default = f'{default_namespace}',
    )

    enable_webrtc = LaunchConfiguration('enable_webrtc')
    enable_bridge = LaunchConfiguration('enable_bridge')
    enable_ackermann_mux = LaunchConfiguration('enable_ackermann_mux')
    enable_twist_to_ackermann = LaunchConfiguration('enable_twist_to_ackermann')
    enable_core = LaunchConfiguration('enable_core')
    enable_tf = LaunchConfiguration('enable_tf')
    enable_lidar = LaunchConfiguration('enable_lidar')

    actions = [
        DeclareLaunchArgument(
            'namespace',
            default_value=default_namespace,
            description='Top-level namespace'
        ),
        DeclareLaunchArgument(
            'enable_webrtc',
            default_value=str(_has_package("webrtc_ros_bridge")).lower(),
            description='Enable WebRTC bridge if available'
        ),
        DeclareLaunchArgument(
            'enable_bridge',
            default_value='true',
            description='Enable rosbridge / tf2 web republisher launch'
        ),
        DeclareLaunchArgument(
            'enable_ackermann_mux',
            default_value=str(_has_package("ackermann_mux")).lower(),
            description='Enable ackermann mux (requires ackermann_mux package)'
        ),
        DeclareLaunchArgument(
            'enable_twist_to_ackermann',
            default_value=str(_has_package("twist_to_ackermann")).lower(),
            description='Enable twist_to_ackermann node (requires twist_to_ackermann package)'
        ),
        DeclareLaunchArgument(
            'enable_core',
            default_value='true',
            description='Enable tianracer_core chassis driver'
        ),
        DeclareLaunchArgument(
            'enable_tf',
            default_value='true',
            description='Enable static tf launch'
        ),
        DeclareLaunchArgument(
            'enable_lidar',
            default_value=str(_default_enable_lidar()).lower(),
            description='Enable lidar launch if lidar driver package is available'
        ),

        # chassis driver
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("tianracer_core"),
                'launch', 'tianracer_core.launch.py')),
            condition=IfCondition(enable_core),
            launch_arguments=[
                ('namespace', namespace)
            ]
        ),

        # TF boardcaster
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("tianracer_description"),
                'launch', 'tianracer_tf.launch.py')),
            condition=IfCondition(enable_tf),
            launch_arguments=[
                ('namespace', namespace)
            ]
        ),

        # lidar driver (2D/3D)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("tianracer_bringup"),
                'launch', 'lidar.launch.py')),
            condition=IfCondition(enable_lidar),
            launch_arguments=[
                ('namespace', namespace)
            ]
        ),

        # ROS Bridge
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("tianracer_bringup"),
                'launch', 'bridge.launch.py')),
            condition=IfCondition(enable_bridge),
            launch_arguments=[
                ('namespace', namespace)
            ]
        ),
    ]

    # webrtc Driver
    if _has_package("webrtc_ros_bridge"):
        actions.append(
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(os.path.join(
                    get_package_share_directory("webrtc_ros_bridge"),
                    'launch', 'webrtc.launch.py')),
                condition=IfCondition(enable_webrtc),
                launch_arguments=[
                    ('namespace', namespace)
                ]
            )
        )
    else:
        actions.append(LogInfo(msg="[tianracer_bringup] webrtc_ros_bridge not found, skipping WebRTC bridge."))

    # Ackermann Mux
    if _has_package("ackermann_mux"):
        actions.append(
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(os.path.join(
                    get_package_share_directory("tianracer_bringup"),
                    'launch', 'ackermann_mux.launch.py')),
                condition=IfCondition(enable_ackermann_mux),
                launch_arguments=[
                    ('namespace', namespace)
                ]
            )
        )
    else:
        actions.append(LogInfo(msg="[tianracer_bringup] ackermann_mux not found, skipping ackermann mux."))

    # Twist to Ackermann
    if _has_package("twist_to_ackermann"):
        actions.append(
            Node(
                package='twist_to_ackermann',
                executable='twist_to_ackermann_node',
                name='twist_to_ackermann',
                namespace=namespace,
                condition=IfCondition(enable_twist_to_ackermann),
                output='screen',
                parameters=[
                    {'cmd_vel_topic': 'cmd_vel'},
                    {'drive_topic': 'ackermann_cmd'}
                ]
            )
        )
    else:
        actions.append(LogInfo(msg="[tianracer_bringup] twist_to_ackermann not found, skipping converter node."))

    return LaunchDescription(actions)
