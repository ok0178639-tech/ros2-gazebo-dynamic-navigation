import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import AppendEnvironmentVariable, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    package_share = get_package_share_directory('trace_dynamic_nav')
    tb3_share = get_package_share_directory('turtlebot3_gazebo')
    ros_gz_share = get_package_share_directory('ros_gz_sim')
    slam_share = get_package_share_directory('slam_toolbox')

    world = os.path.join(package_share, 'worlds', 'indoor_dynamic.sdf')
    robot_sdf = os.path.join(tb3_share, 'models', 'turtlebot3_burger', 'model.sdf')
    bridge_params = os.path.join(tb3_share, 'params', 'turtlebot3_burger_bridge.yaml')

    gz_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(ros_gz_share, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': ['-r -s -v2 ', world], 'on_exit_shutdown': 'true'}.items(),
    )
    robot_state_publisher = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(tb3_share, 'launch', 'robot_state_publisher.launch.py')),
        launch_arguments={'use_sim_time': 'true'}.items(),
    )
    spawn_robot = Node(
        package='ros_gz_sim', executable='create', name='spawn_turtlebot3',
        arguments=['-name', 'burger', '-file', robot_sdf, '-x', '-4.0', '-y', '0.0', '-z', '0.01'],
        output='screen',
    )
    robot_bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge', name='turtlebot3_bridge',
        arguments=['--ros-args', '-p', f'config_file:={bridge_params}'], output='screen',
    )
    slam = TimerAction(
        period=4.0,
        actions=[IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(slam_share, 'launch', 'online_async_launch.py')),
            launch_arguments={'use_sim_time': 'true', 'autostart': 'true'}.items(),
        )],
    )

    return LaunchDescription([
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(tb3_share, 'models')),
        gz_server,
        robot_state_publisher,
        spawn_robot,
        robot_bridge,
        slam,
    ])
