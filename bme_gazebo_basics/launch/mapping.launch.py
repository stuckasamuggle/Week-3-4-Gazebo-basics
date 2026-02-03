import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():

    pkg_bme_ros2_navigation = get_package_share_directory('bme_ros2_navigation')

    # Fix Gazebo Paths
    gazebo_models_path, _ = os.path.split(pkg_bme_ros2_navigation)
    if "GZ_SIM_RESOURCE_PATH" in os.environ:
        os.environ["GZ_SIM_RESOURCE_PATH"] += os.pathsep + gazebo_models_path
    else:
        os.environ["GZ_SIM_RESOURCE_PATH"] = gazebo_models_path

    # --- Arguments ---
    rviz_launch_arg = DeclareLaunchArgument('rviz', default_value='true')
    rviz_config_arg = DeclareLaunchArgument('rviz_config', default_value='mapping.rviz')
    sim_time_arg = DeclareLaunchArgument('use_sim_time', default_value='True')

    # --- Paths to Config Files ---
    nav2_params_path = os.path.join(pkg_bme_ros2_navigation, 'config', 'navigation.yaml')
    slam_toolbox_params_path = os.path.join(pkg_bme_ros2_navigation, 'config', 'slam_toolbox_mapping.yaml')
    
    # --- Nodes ---

    # 1. RViz
    rviz_node = Node(
        package='rviz2', executable='rviz2',
        arguments=['-d', PathJoinSubstitution([pkg_bme_ros2_navigation, 'rviz', LaunchConfiguration('rviz_config')])],
        condition=IfCondition(LaunchConfiguration('rviz')),
        parameters=[{'use_sim_time': LaunchConfiguration('use_sim_time')}]
    )

    # 2. Slam Toolbox (For 2D Map)
    slam_toolbox_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('slam_toolbox'), 'launch', 'online_async_launch.py')),
        launch_arguments={
            'use_sim_time': LaunchConfiguration('use_sim_time'),
            'slam_params_file': slam_toolbox_params_path,
        }.items()
    )

    # 3. Local Costmap (This loads the Voxel Layer)
    local_costmap_node = Node(
        package='nav2_costmap_2d',
        executable='nav2_costmap_2d',
        name='local_costmap',
        output='screen',
        parameters=[nav2_params_path, {'use_sim_time': True}],
    )

    # 4. Voxel Visualizer (FIXED SYNTAX BELOW)
    voxel_visualizer_node = Node(
        package='nav2_costmap_2d',
        executable='nav2_costmap_2d_markers',
        name='voxel_visualizer',
        parameters=[{
            'use_sim_time': True,
            'voxel_grid_topic': 'voxel_grid',
            'visualization_topic': 'voxel_grid_markers',
            'global_frame': 'odom'
        }],
        output='screen'
    )

    # 5. Lifecycle Manager (Required to "turn on" the costmap node)
    lifecycle_manager_node = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_costmap',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'autostart': True,
            'node_names': ['local_costmap']
        }]
    )

    # --- Build Launch Description ---
    ld = LaunchDescription()
    ld.add_action(rviz_launch_arg)
    ld.add_action(rviz_config_arg)
    ld.add_action(sim_time_arg)
    ld.add_action(rviz_node)
    ld.add_action(slam_toolbox_launch)
    ld.add_action(local_costmap_node)
    ld.add_action(voxel_visualizer_node)
    ld.add_action(lifecycle_manager_node)

    return ld
