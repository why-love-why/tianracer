[English](https://github.com/tianbot/tianracer/blob/master/README.md)  

[TianRacer详细中文操作手册](http://doc.tianbot.com/tianracer)  

# 天驰无人竞速车 Tianracer
Tianracer是由天之博特开发的低成本高速高仿真无人车，底盘采用闭环线性控制，具有良好的动力性能和操控性。全系列产品采用英伟达NVidia的开发板，提供强大的并行运算能力。基础款车型可以达到3m/s的速度，而专业版可达到10m/s速度。相同的软件架构可以方便进行算法开发和移植。


## 介绍
[TianRacer ROS Wiki](https://wiki.ros.org/tianracer)
我们的目标时开发一款低成本无人车，不仅能够测试建图、定位、导航等算法，同时还具有物体识别、信号灯识别、车道线保持等功能。现在，Tianracer不仅能够实现F1tenth无人竞速车的功能，还能够继承Jetracer的特性。

## 购买

基础版采用Jetson Nano控制器，包括阿克曼底盘、悬架、动力、线控、惯导、激光、视觉、编码器等等，无需繁冗的硬件开发，开机即可使用，教程和讲义丰富，方便学习以及高校无人车教学. 
 
[点击这里进入淘宝购买或咨询客服： Purchase from Taobao:](https://item.taobao.com/item.htm?id=564703378940)  

## 致谢 
2017年在ROS Summer School从台湾小帅哥林浩鋕手里接过Hypha Racecar之后，希望能把这个项目发扬光大。
https://github.com/Hypha-ROS/hypharos_racecar

开发者:   
* HaoChih, LIN  
* KaiChun, Wu  


## 参数

最大速度: 3m/s
控制：线性闭环控制 
处理器: Nvidia Jetson Nano 开发套件
底盘: 电机 + TianBoard Mini + 舵机
激光雷达: Richbeam 1L
摄像头: 1080P 鱼眼无畸变 USB3.0
遥控器: 大疆 DJI DT7
电池: 锂聚合物

# 使用
## 安装
> 注意：官方 F1TENTH 在线赛文档当前主要基于 ROS1/Noetic，本分支为 ROS2/Humble 迁移版本。

```bash
cd ~/tianracer_ros2_ws/src/
git clone https://github.com/tianbot/tianracer.git -b humble-devel
cd ~/tianracer_ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```
## 启动与接口
你可以一次性启动 Tianracer 的所有功能，也可以单独启动各个组件。

```bash
ros2 launch tianracer_bringup tianracer_bringup.launch.py \
  enable_webrtc:=false \
  enable_ackermann_mux:=false \
  enable_twist_to_ackermann:=false
```
> 纯仿真环境可额外设置：`enable_core:=false enable_lidar:=false`。

## 单独启动各组件

### Tianracer 底盘

```bash
ros2 launch tianracer_core tianracer_core.launch.py
```

### 激光雷达

```bash
ros2 launch tianracer_bringup lidar.launch.py 
```

### RGBD 摄像头 (若装备)

```bash
ros2 launch tianracer_bringup rgbd_camera.launch.py
```

### USB 摄像头 (若装备)
 
```bash
ros2 launch tianracer_bringup usb_cam.launch.py
```

### GPS (若装备)

```bash
ros2 launch tianracer_bringup gps.launch.py
```

## 使用 RVIZ 调试

### 查看激光雷达
```bash
ros2 launch tianracer_rviz view_lidar.launch.py
```

### 查看 IMU
```bash
ros2 launch tianracer_rviz view_imu.launch.py
```

### 查看里程计 (Odom)
```bash
ros2 launch tianracer_rviz view_odom.launch.py
```

### 查看图像
```bash
ros2 launch tianracer_rviz view_image.launch.py
```

### 查看机器人 URDF 或 TF
```bash
ros2 launch tianracer_rviz view_robot.launch.py
```

## 建图
启动 Tianracer 后，我们提供三种 2D 激光雷达建图方法。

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

### 查看建图过程

```bash
ros2 launch tianracer_rviz view_mapping.launch.py
```

### 保存地图
地图将默认以 `map_时间戳` 为名保存在 `tianracer_navigation2/maps/` 目录下。
```bash
ros2 launch tianracer_slam map_save.launch.py
```

## 响应式控制

### 自动跟墙 (Wall Following)
```bash
ros2 launch tianracer_navigation wall_following.launch.py
```

### NPU 竞速模式 1
```bash
ros2 launch tianracer_navigation npu_battle_fast1.launch.py
```

### NPU 竞速模式 2

```bash
ros2 launch tianracer_navigation npu_battle_fast2.launch.py
```

## 导航
保存地图后，即可使用该地图进行导航。

### NavFn (全局规划) + DWB (局部规划)
```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=navfn_dwb
```

### NavFn (全局规划) + TEB (局部规划)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=navfn_teb
```
> 说明：`navfn_teb` 需要额外安装 TEB 相关依赖。

### SMAC (全局规划) + Graceful (局部规划)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=smac_graceful
```
> 说明：`smac_graceful` 需要额外安装 graceful controller 相关依赖。

### Theta Star (全局规划) + MPPI (局部规划)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=theta_star_mppi
```

### Theta Star (全局规划) + Regulated Pure Pursuit (局部规划)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=theta_star_rpp
```

### Theta Star (全局规划) + Vector Pursuit (局部规划)

```bash
ros2 launch tianracer_navigation2 nav2.launch.py use_map:=tianbotoffice_603 use_planner:=theta_star_vector_pur
```
> 说明：`theta_star_vector_pur` 需要额外安装 vector pursuit 相关依赖。

## ROS2 最小可交付 Demo
如果你的课程目标是先完成“Gazebo + 小车 + Nav2 自动跑圈”的最小闭环，可以直接使用 `tianracer_gazebo` 包里的最小 demo。这个 demo 保留了 TianRacer 车模与比赛轨道地图，但为了降低 ROS2/Humble 环境门槛，采用了轻量化的仿真桥接节点来提供 `odom`、`scan` 和 `tf`，优先保证能稳定跑通 Nav2。

### 仅启动 Gazebo + 车模 + Nav2
```bash
ros2 launch tianracer_gazebo sim_nav2.launch.py gui:=true use_rviz:=false
```

### 一键启动三圈自动跑 demo
```bash
ros2 launch tianracer_gazebo demo_three_laps.launch.py gui:=true use_rviz:=false laps:=3
```

### 无图形界面调试
```bash
ros2 launch tianracer_gazebo sim_nav2.launch.py gui:=false use_rviz:=false
```

> 说明：
> 1. 首次调试建议先跑 `sim_nav2.launch.py`，确认 Gazebo、AMCL、Nav2 都已激活。
> 2. `demo_three_laps.launch.py` 会自动设置初始位姿，并按 `tianracer_gazebo/scripts/waypoint_race/tianracer_racetrack_path.yaml` 中的分段路径连续跑 3 圈。
> 3. 该最小 demo 的目标是“先能交作业、先稳定跑起来”，不是完整复刻 ROS1 原比赛框架。

## 修改说明

本仓库基于 Tianbot TianRacer 项目修改：
https://github.com/tianbot/tianracer

本 fork 主要用于课程作业中的 ROS 2 Humble 迁移 demo，新增/修改内容包括 Gazebo 赛道仿真、Nav2 参数、路径点跑圈脚本、Gazebo 可视车模，以及自动跑三圈 demo。

环境推荐：windows操作系统下，VMWare虚拟机，安装Ubuntu22.04，然后用鱼香肉丝一键安装ros2，然后安装git，并运行下面的命令，即可看到小车在地图里正常运行。

部署指令：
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
