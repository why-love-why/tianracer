import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch.substitutions import  LaunchConfiguration
from launch.actions import DeclareLaunchArgument
from ament_index_python.packages import get_package_prefix



def generate_launch_description():
    pkg_gazebo_ros = get_package_share_directory("gazebo_ros")
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gazebo.launch.py')
        ),
    )

    model_path = os.path.join(get_package_prefix("tianracer_description"), 'share')
    gazebo_model_path = os.environ.get("GAZEBO_MODEL_PATH", "")
    os.environ["GAZEBO_MODEL_PATH"] = (
        model_path if not gazebo_model_path else f"{model_path}:{gazebo_model_path}"
    )

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    
    # GAZEBO_MODEL_PATH has to be correctly set for Gazebo to be able to find the model
    spawn_entity = Node(package='gazebo_ros', executable='spawn_entity.py',
                      arguments=['-entity', 'tianracer', "-topic", "robot_description"],
                      output='screen')

    urdf_file = os.path.join(
        get_package_share_directory('tianracer_description'),
        'urdf', 'tianracer_compact.urdf'
    )
    with open(urdf_file, 'r', encoding='utf-8') as urdf:
        robot_description = urdf.read()
        if robot_description.lstrip().startswith('<?xml'):
            robot_description = '\n'.join(robot_description.splitlines()[1:])
        params = {'robot_description': robot_description}


    robot_pub = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[
                    {'use_sim_time': use_sim_time},
                    params],
    )
    # gazebo launch
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation (Gazebo) clock if true'
        ),
        gazebo,
        robot_pub,
        spawn_entity,
    ])
