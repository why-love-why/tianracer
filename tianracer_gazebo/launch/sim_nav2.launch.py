import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable, TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    gazebo_dir = get_package_share_directory('tianracer_gazebo')
    description_dir = get_package_share_directory('tianracer_description')
    navigation_dir = get_package_share_directory('tianracer_navigation2')
    gazebo_ros_dir = get_package_share_directory('gazebo_ros')
    rviz_dir = get_package_share_directory('tianracer_rviz')
    urdf_file = os.path.join(description_dir, 'urdf', 'tianracer_compact.urdf')
    default_gazebo_model_file = os.path.join(
        gazebo_dir, 'models', 'tianracer_visible', 'model.sdf'
    )

    with open(urdf_file, 'r', encoding='utf-8') as stream:
        robot_description = stream.read()
    if robot_description.lstrip().startswith('<?xml'):
        robot_description = '\n'.join(robot_description.splitlines()[1:])

    world = LaunchConfiguration('world')
    map_yaml = LaunchConfiguration('map')
    params_file = LaunchConfiguration('params_file')
    model_name = LaunchConfiguration('model_name')
    gazebo_model_file = LaunchConfiguration('gazebo_model_file')
    use_rviz = LaunchConfiguration('use_rviz')
    publish_initial_pose = LaunchConfiguration('publish_initial_pose')
    gui = LaunchConfiguration('gui')
    spawn_x = LaunchConfiguration('spawn_x')
    spawn_y = LaunchConfiguration('spawn_y')
    spawn_yaw = LaunchConfiguration('spawn_yaw')
    gazebo_spawn_x = LaunchConfiguration('gazebo_spawn_x')
    gazebo_spawn_y = LaunchConfiguration('gazebo_spawn_y')
    gazebo_spawn_yaw = LaunchConfiguration('gazebo_spawn_yaw')
    robot_z = LaunchConfiguration('robot_z')
    enforce_map_collision = LaunchConfiguration('enforce_map_collision')
    max_linear_speed = LaunchConfiguration('max_linear_speed')
    max_angular_speed = LaunchConfiguration('max_angular_speed')
    display_map_in_gazebo = LaunchConfiguration('display_map_in_gazebo')
    gazebo_x_from_map_x = LaunchConfiguration('gazebo_x_from_map_x')
    gazebo_x_from_map_y = LaunchConfiguration('gazebo_x_from_map_y')
    gazebo_x_offset = LaunchConfiguration('gazebo_x_offset')
    gazebo_y_from_map_x = LaunchConfiguration('gazebo_y_from_map_x')
    gazebo_y_from_map_y = LaunchConfiguration('gazebo_y_from_map_y')
    gazebo_y_offset = LaunchConfiguration('gazebo_y_offset')

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(gazebo_dir, 'worlds', 'tianracer_racetrack.world'),
            description='Gazebo world file',
        ),
        DeclareLaunchArgument(
            'map',
            default_value=os.path.join(gazebo_dir, 'maps', 'tianracer_racetrack.yaml'),
            description='Navigation map yaml',
        ),
        DeclareLaunchArgument(
            'params_file',
            default_value=os.path.join(gazebo_dir, 'params', 'nav2_demo_params.yaml'),
            description='Nav2 parameter file',
        ),
        DeclareLaunchArgument(
            'model_name',
            default_value='tianracer',
            description='Spawned robot entity name',
        ),
        DeclareLaunchArgument(
            'gazebo_model_file',
            default_value=default_gazebo_model_file,
            description='Gazebo SDF/URDF file used only for the visible simulated entity',
        ),
        DeclareLaunchArgument(
            'use_rviz',
            default_value='false',
            description='Whether to launch RViz',
        ),
        DeclareLaunchArgument(
            'publish_initial_pose',
            default_value='true',
            description='Whether to publish /initialpose from this launch file',
        ),
        DeclareLaunchArgument(
            'gui',
            default_value='true',
            description='Whether to launch Gazebo GUI',
        ),
        DeclareLaunchArgument('spawn_x', default_value='-0.0625'),
        DeclareLaunchArgument('spawn_y', default_value='-0.44833553840890483'),
        DeclareLaunchArgument('spawn_yaw', default_value='1.5707963267948966'),
        DeclareLaunchArgument('gazebo_spawn_x', default_value='1.456668346206015'),
        DeclareLaunchArgument('gazebo_spawn_y', default_value='-1.46074139043575'),
        DeclareLaunchArgument('gazebo_spawn_yaw', default_value='0.0'),
        DeclareLaunchArgument('robot_z', default_value='0.08'),
        DeclareLaunchArgument('max_linear_speed', default_value='1.0'),
        DeclareLaunchArgument('max_angular_speed', default_value='1.4'),
        DeclareLaunchArgument(
            'enforce_map_collision',
            default_value='false',
            description='Stop the kinematic simulator when its footprint touches occupied map cells',
        ),
        DeclareLaunchArgument(
            'display_map_in_gazebo',
            default_value='true',
            description='Transform map-frame robot poses into the visible Gazebo racetrack frame',
        ),
        DeclareLaunchArgument('gazebo_x_from_map_x', default_value='0.0'),
        DeclareLaunchArgument('gazebo_x_from_map_y', default_value='0.989141848375'),
        DeclareLaunchArgument('gazebo_x_offset', default_value='1.900135789360'),
        DeclareLaunchArgument('gazebo_y_from_map_x', default_value='-0.986581442836'),
        DeclareLaunchArgument('gazebo_y_from_map_y', default_value='0.0'),
        DeclareLaunchArgument('gazebo_y_offset', default_value='-1.522402730613'),
        SetEnvironmentVariable(
            'GAZEBO_MODEL_PATH',
            [
                os.path.join(gazebo_dir, 'models'),
                ':',
                os.path.join(gazebo_dir, 'worlds'),
                ':',
                EnvironmentVariable('GAZEBO_MODEL_PATH', default_value=''),
            ],
        ),
        SetEnvironmentVariable('GAZEBO_MODEL_DATABASE_URI', ''),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(gazebo_ros_dir, 'launch', 'gazebo.launch.py')),
            launch_arguments={
                'world': world,
                'gui': gui,
                'verbose': 'false',
            }.items(),
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{
                'use_sim_time': True,
                'robot_description': robot_description,
            }],
        ),
        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            output='screen',
            arguments=[
                '-entity',
                model_name,
                '-file',
                gazebo_model_file,
                '-x',
                gazebo_spawn_x,
                '-y',
                gazebo_spawn_y,
                '-z',
                robot_z,
                '-Y',
                gazebo_spawn_yaw,
            ],
        ),
        Node(
            package='tianracer_gazebo',
            executable='simple_nav2_sim.py',
            output='screen',
            parameters=[{
                'use_sim_time': True,
                'model_name': model_name,
                'map_yaml': map_yaml,
                'initial_x': LaunchConfiguration('spawn_x'),
                'initial_y': LaunchConfiguration('spawn_y'),
                'initial_yaw': LaunchConfiguration('spawn_yaw'),
                'model_z': robot_z,
                'display_map_in_gazebo': display_map_in_gazebo,
                'gazebo_x_from_map_x': gazebo_x_from_map_x,
                'gazebo_x_from_map_y': gazebo_x_from_map_y,
                'gazebo_x_offset': gazebo_x_offset,
                'gazebo_y_from_map_x': gazebo_y_from_map_x,
                'gazebo_y_from_map_y': gazebo_y_from_map_y,
                'gazebo_y_offset': gazebo_y_offset,
                'robot_radius': 0.16,
                'enforce_map_collision': enforce_map_collision,
                'max_linear_speed': max_linear_speed,
                'max_angular_speed': max_angular_speed,
            }],
        ),
        Node(
            package='tianracer_gazebo',
            executable='set_initial_pose.py',
            condition=IfCondition(publish_initial_pose),
            output='screen',
            parameters=[{
                'use_sim_time': True,
                'x': spawn_x,
                'y': spawn_y,
                'yaw': spawn_yaw,
                'delay_sec': 3.0,
                'repeat_count': 6,
                'repeat_interval_sec': 0.8,
            }],
        ),
        TimerAction(
            period=3.0,
            actions=[
                IncludeLaunchDescription(
                    PythonLaunchDescriptionSource(
                        os.path.join(navigation_dir, 'launch', 'bringup_launch.py')
                    ),
                    launch_arguments={
                        'namespace': '',
                        'use_namespace': 'false',
                        'slam': 'False',
                        'map': map_yaml,
                        'use_sim_time': 'true',
                        'params_file': params_file,
                        'autostart': 'true',
                        'use_composition': 'False',
                        'use_respawn': 'False',
                    }.items(),
                ),
            ],
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(navigation_dir, 'launch', 'rviz_launch.py')
            ),
            condition=IfCondition(use_rviz),
            launch_arguments={
                'namespace': '',
                'use_sim_time': 'true',
                'rviz_config': os.path.join(rviz_dir, 'rviz_cfg', 'nav2_namespaced_view.rviz'),
            }.items(),
        ),
    ])
