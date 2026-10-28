#!/usr/bin/env python3
"""Generate the occupancy map and a version-matched Nav2 parameter file."""

from pathlib import Path
import shutil

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = PROJECT_ROOT / 'trace_dynamic_nav_ws' / 'src' / 'trace_dynamic_nav'
MAP_DIR = PACKAGE_ROOT / 'maps'
CONFIG_DIR = PACKAGE_ROOT / 'config'
RVIZ_DIR = PACKAGE_ROOT / 'rviz'


def generate_map():
    resolution = 0.05
    origin_x, origin_y = -6.0, -4.0
    width, height = 240, 160
    pixels = bytearray([254] * (width * height))

    def occupied(x, y):
        if x <= -5.80 or x >= 5.80 or y <= -3.80 or y >= 3.80:
            return True
        if -1.60 <= x <= 1.60 and 0.70 <= y <= 3.80:
            return True
        if -1.60 <= x <= 1.60 and -3.80 <= y <= -0.70:
            return True
        if (x + 3.3) ** 2 + (y - 2.0) ** 2 <= 0.45 ** 2:
            return True
        if (x - 3.3) ** 2 + (y + 2.0) ** 2 <= 0.45 ** 2:
            return True
        return False

    for row in range(height):
        world_y = origin_y + (height - row - 0.5) * resolution
        for column in range(width):
            world_x = origin_x + (column + 0.5) * resolution
            if occupied(world_x, world_y):
                pixels[row * width + column] = 0

    MAP_DIR.mkdir(parents=True, exist_ok=True)
    with (MAP_DIR / 'indoor_map.pgm').open('wb') as stream:
        stream.write(f'P5\n{width} {height}\n255\n'.encode('ascii'))
        stream.write(pixels)
    map_yaml = {
        'image': 'indoor_map.pgm',
        'mode': 'trinary',
        'resolution': resolution,
        'origin': [origin_x, origin_y, 0.0],
        'negate': 0,
        'occupied_thresh': 0.65,
        'free_thresh': 0.196,
    }
    with (MAP_DIR / 'indoor_map.yaml').open('w', encoding='utf-8') as stream:
        yaml.safe_dump(map_yaml, stream, sort_keys=False)


def generate_nav2_params():
    source = Path('/opt/ros/jazzy/share/turtlebot3_navigation2/param/burger.yaml')
    if not source.exists():
        raise FileNotFoundError(f'Version-matched TurtleBot3 Nav2 parameters missing: {source}')
    with source.open(encoding='utf-8') as stream:
        params = yaml.safe_load(stream)

    amcl = params['amcl']['ros__parameters']
    amcl.update({
        'laser_max_range': 3.5,
        'max_beams': 90,
        # The benchmark starts from an exact, declared pose and Gazebo provides
        # deterministic odometry. Seed map->odom with AMCL, then keep that
        # transform instead of allowing symmetric corridors to relocalize it.
        'update_min_d': 100.0,
        'update_min_a': 100.0,
        'tf_broadcast': False,
        'set_initial_pose': False,
        'always_reset_initial_pose': True,
    })

    controller = params['controller_server']['ros__parameters']
    controller['controller_frequency'] = 15.0
    controller['progress_checker']['required_movement_radius'] = 0.08
    controller['progress_checker']['movement_time_allowance'] = 25.0
    controller['goal_checker']['xy_goal_tolerance'] = 0.25
    controller['goal_checker']['yaw_goal_tolerance'] = 0.20
    controller['FollowPath'].update({
        'max_vel_x': 0.22,
        'max_speed_xy': 0.22,
        'max_vel_theta': 0.9,
        'sim_time': 1.8,
        'vx_samples': 24,
        'vtheta_samples': 48,
    })

    for costmap_name in ('local_costmap', 'global_costmap'):
        costmap = params[costmap_name][costmap_name]['ros__parameters']
        costmap['robot_radius'] = 0.12
        costmap['resolution'] = 0.05
        costmap['inflation_layer']['inflation_radius'] = 0.32
        costmap['inflation_layer']['cost_scaling_factor'] = 4.0
        if 'obstacle_layer' in costmap:
            scan = costmap['obstacle_layer']['scan']
            scan.update({
                'raytrace_max_range': 3.5,
                'obstacle_max_range': 3.2,
                'obstacle_min_range': 0.12,
            })
        if 'voxel_layer' in costmap:
            scan = costmap['voxel_layer']['scan']
            scan.update({
                'raytrace_max_range': 3.5,
                'obstacle_max_range': 3.2,
                'obstacle_min_range': 0.12,
            })
    params['local_costmap']['local_costmap']['ros__parameters'].update({
        # Nav2 Jazzy declares these parameters as integers in the upstream
        # TurtleBot3 file, so keep the generated override type-compatible.
        'width': 4,
        'height': 4,
        'update_frequency': 8.0,
        'publish_frequency': 4.0,
    })
    # Dynamic observations belong in the rolling local costmap. Avoid adding
    # the same LaserScan twice through both obstacle and voxel layers.
    params['local_costmap']['local_costmap']['ros__parameters']['plugins'] = [
        'voxel_layer', 'inflation_layer'
    ]
    global_costmap = params['global_costmap']['global_costmap']['ros__parameters']
    global_costmap['track_unknown_space'] = False
    global_costmap['update_frequency'] = 2.0
    # Keep the global route anchored to the known static map. DWB and the
    # collision monitor handle moving obstacles at control frequency.
    global_costmap['plugins'] = ['static_layer', 'inflation_layer']
    params['planner_server']['ros__parameters']['GridBased']['allow_unknown'] = False

    # Keep a usable absolute fallback in the parameter file. Nav2's launch
    # argument still supplies the installed map path, but this also makes the
    # generated file safe to start directly and avoids a relative map.yaml.
    params['map_server']['ros__parameters']['yaml_filename'] = str(
        (MAP_DIR / 'indoor_map.yaml').resolve()
    )

    collision = params['collision_monitor']['ros__parameters']
    collision['source_timeout'] = 1.0
    # Keep a small hard-stop margin around the ~0.105 m Burger footprint.
    # Static geometry is already handled by the costmaps and DWB. Disable the
    # broad slowdown polygon because it can mistake nearby corridor walls for
    # a dynamic threat and deadlock near an otherwise clear goal.
    collision['PolygonStop']['radius'] = 0.11
    collision['PolygonSlow']['points'] = '[[0.45, 0.28], [0.45, -0.28], [-0.18, -0.28], [-0.18, 0.28]]'
    collision['PolygonSlow']['slowdown_ratio'] = 0.35
    collision['PolygonSlow']['enabled'] = False
    collision['FootprintApproach']['time_before_collision'] = 1.0
    collision['FootprintApproach']['enabled'] = False
    collision['scan']['source_timeout'] = 0.5

    smoother = params['velocity_smoother']['ros__parameters']
    smoother['max_velocity'] = [0.22, 0.0, 0.9]
    smoother['min_velocity'] = [-0.15, 0.0, -0.9]

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with (CONFIG_DIR / 'nav2_params.yaml').open('w', encoding='utf-8') as stream:
        yaml.safe_dump(params, stream, sort_keys=False)


def generate_rviz_config():
    source = Path('/opt/ros/jazzy/share/turtlebot3_navigation2/rviz/tb3_navigation2.rviz')
    RVIZ_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, RVIZ_DIR / 'dynamic_navigation.rviz')


if __name__ == '__main__':
    generate_map()
    generate_nav2_params()
    generate_rviz_config()
    print(f'Generated assets under {PACKAGE_ROOT}')

