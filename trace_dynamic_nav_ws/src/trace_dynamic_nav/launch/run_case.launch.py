import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import AppendEnvironmentVariable, DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def launch_setup(context):
    package_share = get_package_share_directory('trace_dynamic_nav')
    tb3_share = get_package_share_directory('turtlebot3_gazebo')
    nav2_share = get_package_share_directory('nav2_bringup')
    ros_gz_share = get_package_share_directory('ros_gz_sim')

    case_id = LaunchConfiguration('case_id').perform(context)
    result_dir = LaunchConfiguration('result_dir').perform(context)
    cases_file = LaunchConfiguration('cases_file').perform(context)
    with open(cases_file, encoding='utf-8') as stream:
        cases = yaml.safe_load(stream)['cases']
    if case_id not in cases:
        raise RuntimeError(f'Unknown case_id {case_id}; available: {sorted(cases)}')
    case = cases[case_id]
    start = case['start']
    goal = case['goal']
    obstacle = case['obstacle']

    world = os.path.join(package_share, 'worlds', 'indoor_dynamic.sdf')
    map_yaml = os.path.join(package_share, 'maps', 'indoor_map.yaml')
    params_file = os.path.join(package_share, 'config', 'nav2_params.yaml')
    rviz_file = os.path.join(package_share, 'rviz', 'dynamic_navigation.rviz')
    robot_sdf = os.path.join(tb3_share, 'models', 'turtlebot3_burger', 'model.sdf')
    bridge_params = os.path.join(tb3_share, 'params', 'turtlebot3_burger_bridge.yaml')

    gz_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(ros_gz_share, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': ['-r -s -v2 ', world], 'on_exit_shutdown': 'true'}.items(),
    )
    gz_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(ros_gz_share, 'launch', 'gz_sim.launch.py')),
        launch_arguments={'gz_args': '-g -v2', 'on_exit_shutdown': 'true'}.items(),
        condition=IfCondition(LaunchConfiguration('gui')),
    )
    robot_state_publisher = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(tb3_share, 'launch', 'robot_state_publisher.launch.py')),
        launch_arguments={'use_sim_time': 'true'}.items(),
    )
    ground_truth_localizer = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='ground_truth_localizer',
        arguments=[
            '--x', str(start[0]), '--y', str(start[1]), '--z', '0.0',
            '--yaw', str(start[2]), '--pitch', '0.0', '--roll', '0.0',
            '--frame-id', 'map', '--child-frame-id', 'odom',
        ],
        output='screen',
    )
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        name='spawn_turtlebot3',
        arguments=[
            '-name', 'burger', '-file', robot_sdf,
            '-x', str(start[0]), '-y', str(start[1]), '-z', '0.01',
            '-Y', str(start[2]),
        ],
        output='screen',
    )
    robot_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='turtlebot3_bridge',
        arguments=['--ros-args', '-p', f'config_file:={bridge_params}'],
        output='screen',
    )
    set_pose_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='set_pose_bridge',
        arguments=['/world/trace_indoor/set_pose@ros_gz_interfaces/srv/SetEntityPose'],
        output='screen',
    )
    contact_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='contact_bridge',
        arguments=[
            '/moving_obstacle/contacts@ros_gz_interfaces/msg/Contacts[gz.msgs.Contacts'
        ],
        output='screen',
    )
    moving_obstacle = Node(
        package='trace_dynamic_nav',
        executable='moving_obstacle',
        name='moving_obstacle',
        output='screen',
        parameters=[{
            'enabled': bool(obstacle['enabled']),
            'center_x': float(obstacle['center'][0]),
            'center_y': float(obstacle['center'][1]),
            'amplitude_x': float(obstacle['amplitude'][0]),
            'amplitude_y': float(obstacle['amplitude'][1]),
            'period': float(obstacle['period']),
            'delay': float(obstacle['delay']),
            'phase': float(obstacle['phase']),
            'use_sim_time': True,
        }],
    )
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav2_share, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': map_yaml,
            'params_file': params_file,
            'use_sim_time': 'true',
            'autostart': 'true',
            'use_composition': 'False',
        }.items(),
    )
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_file],
        parameters=[{'use_sim_time': True}],
        output='screen',
        condition=IfCondition(LaunchConfiguration('rviz')),
    )
    collector = TimerAction(
        period=12.0,
        actions=[Node(
            package='trace_dynamic_nav',
            executable='result_collector',
            name='result_collector',
            output='screen',
            parameters=[{
                'case_id': case_id,
                'result_dir': result_dir,
                'start_x': float(start[0]),
                'start_y': float(start[1]),
                'start_yaw': float(start[2]),
                'goal_x': float(goal[0]),
                'goal_y': float(goal[1]),
                'goal_yaw': float(goal[2]),
                'timeout_sec': float(case['timeout_sec']),
                'use_sim_time': True,
            }],
        )],
    )

    return [
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', os.path.join(tb3_share, 'models')),
        gz_server,
        gz_gui,
        robot_state_publisher,
        ground_truth_localizer,
        spawn_robot,
        robot_bridge,
        set_pose_bridge,
        contact_bridge,
        moving_obstacle,
        nav2,
        rviz,
        collector,
    ]


def generate_launch_description():
    package_share = get_package_share_directory('trace_dynamic_nav')
    return LaunchDescription([
        DeclareLaunchArgument('case_id', default_value='01_nominal_crossing'),
        DeclareLaunchArgument(
            'cases_file',
            default_value=os.path.join(package_share, 'config', 'test_cases.yaml')),
        DeclareLaunchArgument('result_dir', default_value='/tmp/trace_dynamic_nav_result'),
        DeclareLaunchArgument('gui', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='false'),
        OpaqueFunction(function=launch_setup),
    ])

