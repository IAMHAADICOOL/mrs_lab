# Draws the way every robot has driven, as a line in RViz.
#
# It listens to /robot_X/odom and keeps a list of the positions of every robot.
# Every 0.5 seconds it publishes the list as a nav_msgs/Path on /robot_X/path.
# In RViz, add a "Path" display for each robot and give each one a colour.

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry, Path

# A new point is added when the robot moved at least this far (metres)
MINIMUM_STEP = 0.05

# A path never gets longer than this many points (the oldest are dropped)
MAXIMUM_POINTS = 4000


class PathPublisher(Node):

    def __init__(self):
        super().__init__('path_publisher')
        self.num_robots = self.declare_parameter('num_robots', 10).value

        self.paths = []
        self.path_publishers = []
        for robot_id in range(self.num_robots):
            name = 'robot_' + str(robot_id)
            path = Path()
            path.header.frame_id = 'map'
            self.paths.append(path)
            self.path_publishers.append(self.create_publisher(Path, '/' + name + '/path', 1))
            self.create_subscription(Odometry, '/' + name + '/odom', self.odom_callback, 10)

        self.create_timer(0.5, self.publish_paths)
        self.get_logger().info('Publishing /robot_X/path for ' + str(self.num_robots) + ' robots')

    def odom_callback(self, msg):
        # frame_id looks like 'robot_3/odom' -> this message is for robot 3
        robot_name = msg.header.frame_id.split('/')[0]
        robot_id = int(robot_name.replace('robot_', ''))
        if robot_id >= self.num_robots:
            return

        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y
        poses = self.paths[robot_id].poses

        if len(poses) > 0:
            last_x = poses[-1].pose.position.x
            last_y = poses[-1].pose.position.y
            moved = ((x - last_x) ** 2 + (y - last_y) ** 2) ** 0.5
            if moved < MINIMUM_STEP:
                return

        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.pose.position.x = x
        pose.pose.position.y = y
        pose.pose.orientation.w = 1.0
        poses.append(pose)
        if len(poses) > MAXIMUM_POINTS:
            del poses[0]

    def publish_paths(self):
        now = self.get_clock().now().to_msg()
        for robot_id in range(self.num_robots):
            self.paths[robot_id].header.stamp = now
            self.path_publishers[robot_id].publish(self.paths[robot_id])


def main():
    rclpy.init()
    node = PathPublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except ExternalShutdownException:
        pass
    except Exception:
        # A publish can fail while ROS shuts down after Ctrl+C. That is fine.
        if rclpy.ok():
            raise
    try:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    except KeyboardInterrupt:
        pass   # a second Ctrl+C while shutting down


if __name__ == '__main__':
    main()
