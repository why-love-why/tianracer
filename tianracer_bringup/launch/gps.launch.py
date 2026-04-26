# Copyright 2018 Open Source Robotics Foundation, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

""" A simple launch file for the nmea_serial_driver node. """

import os

from ament_index_python.packages import get_package_share_directory, PackageNotFoundError
from launch import LaunchDescription
from launch_ros import actions
from launch.substitutions import LaunchConfiguration
from launch.actions import DeclareLaunchArgument, LogInfo

default_namespace = os.environ.get("TIANBOT_NAME", "")
default_namespace = f"" if default_namespace == ' ' or default_namespace =='/' else default_namespace
default_serial_port = os.environ.get("TIANRACER_GPS", "")
default_frame_id = f"gps" if default_namespace ==  '' else f"{default_namespace}/gps"

def _has_package(package_name):
    try:
        get_package_share_directory(package_name)
        return True
    except PackageNotFoundError:
        return False

def generate_launch_description():
    namespace = LaunchConfiguration('namespace')
    frame_id = LaunchConfiguration('frame_id')
    serial_port = LaunchConfiguration('serial_port')

    declare_namespace_cmd = DeclareLaunchArgument(
        'namespace',
        default_value=default_namespace,
        description='Whether to apply a namespace to the navigation stack'
    )

    declare_serial_port_cmd = DeclareLaunchArgument(
        'serial_port',
        default_value=default_serial_port,
        description='Which serial port to be applied'
    )

    declare_frame_id_cmd = DeclareLaunchArgument(
        'frame_id',
        default_value=default_frame_id,
        description='Whether to apply a namespace to the sensor topic frame_id'
    )

    ld = LaunchDescription([
        declare_namespace_cmd,
        declare_serial_port_cmd,
        declare_frame_id_cmd
    ])

    if _has_package("nmea_navsat_driver"):
        config_file = os.path.join(
            get_package_share_directory("nmea_navsat_driver"),
            "config",
            "nmea_serial_driver.yaml"
        )
        driver_node = actions.Node(
            package='nmea_navsat_driver',
            executable='nmea_serial_driver',
            output='screen',
            namespace=namespace,
            parameters=[
                config_file,
                {
                    'port': serial_port,
                    'baud': 38400,
                    'frame_id': frame_id,
                    'time_ref_source': "gps",
                }
            ]
        )
        ld.add_action(driver_node)
    else:
        ld.add_action(LogInfo(msg="[tianracer_bringup] nmea_navsat_driver not found, skipping gps.launch.py"))

    return ld
