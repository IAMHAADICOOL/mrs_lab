# Messages must be made by CMake, so they are in their own small package.
cmake_minimum_required(VERSION 3.8)
project(consensus_auction_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/Task.msg"
  "msg/TaskList.msg"
  "msg/Bid.msg"
  "msg/Award.msg"
  "msg/Schedule.msg"
  "msg/TaskStatus.msg"
  "msg/FormationCommand.msg"
  "msg/Links.msg"
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
