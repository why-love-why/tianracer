cmake_minimum_required(VERSION 3.8)
project(tianracer_navigation2)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
# uncomment the following section in order to fill in
# further dependencies manually.
# find_package(<dependency> REQUIRED)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  # the following line skips the linter which checks for copyrights
  # comment the line when a copyright and license is added to all source files
  set(ament_cmake_copyright_FOUND TRUE)
  # the following line skips cpplint (only works in a git repo)
  # comment the line when this package is in a git repo and when
  # a copyright and license is added to all source files
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

set(_install_dirs
  launch
  params
  behavior_trees
)

# Optional runtime assets. Keep build working even if user has not created
# local map/pbstream folders yet.
foreach(_opt_dir IN ITEMS maps pbstreams pbstream)
  if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/${_opt_dir}")
    list(APPEND _install_dirs "${_opt_dir}")
  endif()
endforeach()

install(DIRECTORY ${_install_dirs}
  DESTINATION share/${PROJECT_NAME})

ament_package()
