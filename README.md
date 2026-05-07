[中文版说明](https://github.com/tianbot/tianracer/blob/master/README_CN.md)  

[TianRacer详细中文操作手册](http://doc.tianbot.com/tianracer)  

# Tianracer
Tianracer is a series of low cost auotonomous vehicles controlled in closed-loop, which could follow input commands more faithfully. All series Tianracers are equipped with NVIDIA development boards, e.g, Jetson Nano, Jetson TX2, Xavier, etc. Basic version Tianracer can reach a maximum speed at 3m/s and pro version can reach 10m/s.   

## Introduction
[TianRacer ROS Wiki](https://wiki.ros.org/tianracer)
Our goal is to develop a low cost autonomous racing car with not only basic mapping, localization, navigation ability but also object detection, traffic light detection, lane keeping, etc. Now Tianracer inherits AI aiblity from Jetracer.  

## Purchase from Tianbot Official Taobao Store

Tianracer Nano version is a standard platform with all the hardware and software installed, ready-to go racing car. 
 
[点击这里进入淘宝购买或咨询客服： Purchase from Taobao:](https://item.taobao.com/item.htm?id=564703378940)  

## Appreciation to HyphaROS RaceCar 
We developed the Tianracer based on Hypha racecar. Please checkout the original authors' repo for more details.
https://github.com/Hypha-ROS/hypharos_racecar

Developer:   
* HaoChih, LIN  
* KaiChun, Wu

## Specifications 

Speed: 3m/s
Control：closed-loop speed control
Computer: Nvidia Jetson Nano Developer Kit
Chassis: Motor + TianBoard Mini + Servo
Lidar: Richbeam 1L
Camera: 1080P Fisheye Undistorted USB3.0
Remote Controller: DJI DT7
Battery: LiPo

# Instructions
## Installation
> Note: official F1TENTH online competition docs are still mainly ROS1/Noetic; this branch is a ROS2/Humble migration.

```
cd ~/tianracer_ros2_ws/src/
git clone https://github.com/tianbot/tianracer.git -b humble-devel
cd ~/tianracer_ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Interfacing
Tianracer can be brought up all at once, or separately.

```bash
ros2 launch tianracer_bringup tianracer_bringup.launch.py \
  enable_webrtc:=false \
  enable_ackermann_mux:=false \
  enable_twist_to_ackermann:=false
```
For pure simulation, you can also set `enable_core:=false enable_lidar:=false`.

## Separately launch Single

### Tianracer Base

```bash
ros2 launch tianracer_core tianracer_core.launch.py
```

### Lidar

```bash
ros2 launch tianracer_bringup lidar.launch.py 
```

### RGBD Camera (if applicable)

```bash
ros2 launch tianracer_bringup rgbd_camera.launch.py
```

### USB Camera  (if applicable)
 
```bash
ros2 launch tianracer_bringup usb_cam.launch.py
```

### GPS (if applicable)

```bash
ros2 launch tianracer_bringup gps.launch.py
```
## Debug with RVIZ

### View Lidar
```bash
ros2 launch tianracer_rviz view_lidar.launch.py
```

### View IMU
```bash
ros2 launch tianracer_rviz view_imu.launch.py
```

### View Odom
```bash
ros2 launch tianracer_rviz view_odom.launch.py
```

### View Image
```bash
ros2 launch tianracer_rviz view_image.launch.py
```

### View Robot URDF or TF
```bash
ros2 launch tianracer_rviz view_robot.launch.py
```

## Mapping
After bringing up the Tianracer, we provide three methods to perform slam for 2D laser.

### GMapping

```bash
ros2 launch tianracer_slam gmapping.launch.py
```
### SLAM TOOLBOX

```bash
ros2 launch tianracer_slam slam_toolbox.launch.py
```
### Cartographer

```bash
ros2 launch tianracer_slam cartographer.launch.py
```

### View the mapping

```bash
ros2 launch tianracer_rviz view_mapping.launch.py
```


### Save the Map
Map will be saved as `map_<timestamp>` in `tianracer_navigation2/maps/`.
```bash
ros2 launch tianracer_slam map_save.launch.py
```

## Reactive Method

### wall following
```bash
ros2 launch tianracer_navigation wall_following.launch.py
```

### npu battle fast1
```bash
ros2 launch tianracer_navigation npu_battle_fast1.launch.py
```

### npu battle fast2

```bash
ros2 launch tianracer_navigation npu_battle_fast2.launch.py
```

## Navigation
After saving the map, the map can be used to perform navigation.

### NavFn (planner) + DWB (controller)
```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=navfn_dwb
```

### NavFn (planner) + TEB (controller)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=navfn_teb
```
Note: `navfn_teb` requires extra TEB-related dependencies.

### SMAC (planner) + Graceful (controller)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=smac_graceful
```
Note: `smac_graceful` requires extra graceful-controller dependencies.

### Theta Star (planner) + MPPI (controller)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=theta_star_mppi
```

### Theta Starn (planner) + Regulated Pure Pursuit (controller)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=theta_star_rpp
```

### Theta Star (planner) + Vector Pursuit (controller)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=theta_star_vector_pur
```
Note: `theta_star_vector_pur` requires extra vector-pursuit dependencies.

## ROS 2 Minimum Deliverable Demo
If your short-term goal is simply "Gazebo + racecar + Nav2 laps" on Ubuntu 22.04 / ROS 2 Humble, use the minimal demo in `tianracer_gazebo`. It keeps the TianRacer model and racetrack map, but uses a lightweight simulation bridge to provide `odom`, `scan`, and `tf` so the Nav2 stack can run reliably without fully reproducing the old ROS1 competition framework first.

### Start Gazebo + robot + Nav2 only
```bash
ros2 launch tianracer_gazebo sim_nav2.launch.py gui:=true use_rviz:=false
```

### Start the three-lap autonomous demo
```bash
ros2 launch tianracer_gazebo demo_three_laps.launch.py gui:=true use_rviz:=false laps:=3
```

### Headless debugging
```bash
ros2 launch tianracer_gazebo sim_nav2.launch.py gui:=false use_rviz:=false
```

Notes:
1. Start with `sim_nav2.launch.py` to confirm Gazebo, AMCL, and Nav2 all become active.
2. `demo_three_laps.launch.py` automatically sets the initial pose and follows the segmented racetrack path in `tianracer_gazebo/scripts/waypoint_race/tianracer_racetrack_path.yaml` for 3 laps.
3. This path is intentionally optimized for "working course demo first", not for complete parity with the original ROS1 contest stack.

## Modification Notice

This repository is based on the Tianbot TianRacer project:
https://github.com/tianbot/tianracer

Modifications in this fork include ROS 2 Humble migration work for a course demo, including a Gazebo racetrack simulation, Nav2 configuration, waypoint runner, visible Gazebo vehicle model, and a three-lap autonomous driving demo.

Environment recommendation: Under the Windows operating system, use a VMWare virtual machine to install Ubuntu 22.04. Then, install ROS2 with the Fish-flavored Shredded Pork One-click Installer, and install Git. Run the following command, and you will see the car running normally in the map. 
Deployment instructions:

```bash
mkdir -p ~/tianracer_ros2_ws/src
cd ~/tianracer_ros2_ws/src
git clone -b humble-devel https://github.com/why-love-why/tianracer.git

cd ~/tianracer_ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch tianracer_gazebo demo_three_laps.launch.py gui:=true use_rviz:=false laps:=3
```


# License: GPL v3
