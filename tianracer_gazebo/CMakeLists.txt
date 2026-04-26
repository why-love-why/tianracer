cmake_minimum_required(VERSION 3.8)
project(tianracer_gazebo)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch maps params worlds config scripts models
  DESTINATION share/${PROJECT_NAME})

install(PROGRAMS
  scripts/simple_nav2_sim.py
  scripts/set_initial_pose.py
  scripts/three_lap_runner.py
  DESTINATION lib/${PROJECT_NAME})

ament_package()
