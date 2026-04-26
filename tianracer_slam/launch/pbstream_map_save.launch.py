import os
import time
from launch.actions import ExecuteProcess
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription

default_namespace = os.environ.get("TIANBOT_NAME", "")
default_namespace = f"" if default_namespace == '' or default_namespace =='/' else default_namespace
service_namespace_prefix = f"" if default_namespace == '' else f"/{default_namespace}"

def generate_launch_description():

    # map named is map+current time
    current_time = time.strftime("%Y-%m-%d-%H%M%S", time.localtime())
    map_filename = 'map_' + current_time + '.pbstream'

    # get pbstream directory from navigation2 package
    map_directory = os.path.join(
        get_package_share_directory('tianracer_navigation2'), 'pbstreams')

    # set and check save files
    os.makedirs(map_directory, exist_ok=True)

    map_save_config = os.path.join(map_directory, map_filename)
    finish_request = "{trajectory_id: 0}"
    write_state_request = (
        "{filename: '"
        + map_save_config
        + "', include_unfinished_submaps: true}"
    )

    return LaunchDescription(
        [
            ExecuteProcess(
                cmd=[
                    "ros2 service call "
                    + f"{service_namespace_prefix}/finish_trajectory "
                    + "cartographer_ros_msgs/srv/FinishTrajectory "
                    + f"\"{finish_request}\""
                ],
                shell=True
            ),

            ExecuteProcess(
                cmd=[
                    "ros2 service call "
                    + f"{service_namespace_prefix}/write_state "
                    + "cartographer_ros_msgs/srv/WriteState "
                    + f"\"{write_state_request}\""
                ],
                shell=True
            ),
        ]
    )
