# Draws the way every robot has driven, as a line in RViz.
#
# It listens to /herover_X/odom and keeps a list of the positions of every robot.
# Every 0.5 seconds it publishes the list as a nav_msgs/Path on /herover_X/path.
# In RViz, add a "Path" display for each robot and give each one a colour.
# CHANGED: the robots are herover_1, herover_2, ... (was robot_0, robot_1, ... in Stage)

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
            # CHANGED: the robots are herover_1, herover_2, ... They start at 1, robot_id at 0
            robot_number = robot_id + 1
            name = 'herover_' + str(robot_number)
            path = Path()
            # CHANGED: hero_sim and the real robots use the frame 'world', not 'map'
            path.header.frame_id = 'world'
            self.paths.append(path)
            self.path_publishers.append(self.create_publisher(Path, '/' + name + '/path', 1))
            self.create_subscription(Odometry, '/' + name + '/odom', self.odom_callback, 10)

        self.create_timer(0.5, self.publish_paths)
        # CHANGED: herover instead of robot in the message
        self.get_logger().info('Publishing /herover_X/path for ' + str(self.num_robots) + ' robots')

    def odom_callback(self, msg):
        # CHANGED: header.frame_id is 'world' for every robot in hero_sim and on the real
        # robots. The name is in child_frame_id: 'herover_3' -> robot_id 2
        robot_name = msg.child_frame_id
        robot_number = int(robot_name.replace('herover_', ''))
        robot_id = robot_number - 1
        if robot_id < 0 or robot_id >= self.num_robots:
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
        # CHANGED: hero_sim and the real robots use the frame 'world', not 'map'
        pose.header.frame_id = 'world'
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
