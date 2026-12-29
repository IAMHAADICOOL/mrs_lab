# What every controller node needs: read the positions of all robots, and send
# the velocity to ONE robot. The nodes of the assignments are built on this one.
#
# Every robot has its own controller node (its own process), so the system is
# decentralized: the node of herover_1 only decides about herover_1.

import math
import signal

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry

from consensus_auction.common.config import get_herover_names, load_experiment
from consensus_auction.common.robot_state import RobotState, limit_vector, yaw_from_quaternion
from consensus_auction_msgs.msg import Links


class BaseRobotNode(Node):

    def __init__(self, node_name):
        super().__init__(node_name)
        experiment_file = self.declare_parameter('experiment', '').value
        # herover_1' is only the default value. It's used only if nobody 
        # gives the node a name. Our launch file always gives one, so every node 
        # gets a different name.
        self.my_name = self.declare_parameter('robot', 'herover_1').value
        use_sim = self.declare_parameter('use_sim', False).value

        self.experiment = load_experiment(experiment_file, use_sim)
        self.settings = self.experiment['controller']
        self.dt = 1.0 / self.settings['control_rate']

        # The robots. We subscribe to all of them at the start (tip 3). Which ones are
        # used in the consensus is decided later, with the adjacency matrix.
        self.robots = {}
        for name in get_herover_names(self.experiment):
            self.robots[name] = RobotState(name)
            self.create_subscription(Odometry, '/' + name + '/odom', self.odom_callback, 10)
        self.me = self.robots[self.my_name]

        self.velocity_publisher = self.create_publisher(Twist, '/' + self.my_name + '/cmd_vel', 10)
        self.links_publisher = self.create_publisher(Links, '/' + self.my_name + '/links', 10)

        self.create_timer(self.dt, self.control_step)
        self.create_timer(0.5, self.publish_links)

    def odom_callback(self, message):
        # The name of the robot is in child_frame_id
        robot = self.robots[message.child_frame_id]
        robot.x = message.pose.pose.position.x
        robot.y = message.pose.pose.position.y
        robot.yaw = yaw_from_quaternion(message.pose.pose.orientation)
        robot.has_position = True

    def compute_velocity(self):
        """Every assignment writes its own version of this function.
        It returns the wanted velocity in the world frame."""
        raise NotImplementedError

    def get_heard_names(self):
        """Every assignment writes its own version of this function.
        It returns the names of everybody with a_ij = 1."""
        raise NotImplementedError

    def control_step(self):
        # Wait until we know where all robots are
        for robot in self.robots.values():
            if not robot.has_position:
                self.get_logger().info('waiting for the position of ' + robot.name,
                                       throttle_duration_sec=5.0)
                return

        wanted_vx, wanted_vy = self.compute_velocity()

        # The velocity changes at most max_acceleration * dt in one step
        max_change = self.settings['max_acceleration'] * self.dt
        change_x = wanted_vx - self.me.command_vx
        change_y = wanted_vy - self.me.command_vy
        change_x, change_y = limit_vector(change_x, change_y, max_change)
        self.me.command_vx = self.me.command_vx + change_x
        self.me.command_vy = self.me.command_vy + change_y
        self.send_velocity()

    def send_velocity(self):
        """cmd_vel is in the robot's own frame, so rotate the world velocity by -yaw.
        We never send a rotation (angular.z = 0)."""
        cosine = math.cos(self.me.yaw)
        sine = math.sin(self.me.yaw)
        message = Twist()
        message.linear.x = cosine * self.me.command_vx + sine * self.me.command_vy
        message.linear.y = -sine * self.me.command_vx + cosine * self.me.command_vy
        self.velocity_publisher.publish(message)

    def publish_links(self):
        if not self.experiment['publish_debug_topics']:
            return
        message = Links()
        message.robot = self.my_name
        message.hears = self.get_heard_names()
        self.links_publisher.publish(message)

    def stop(self):
        """Called after Ctrl+C. hero_sim keeps the last velocity, so send a zero."""
        self.velocity_publisher.publish(Twist())


def run_node(node_class):
    """The main function of all our nodes."""
    # With this option ROS does not react to Ctrl+C itself, so it still works when the
    # node sends the stop command to its robot.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = node_class()

    # Ctrl+C (SIGINT) only adds something to this list. The loop below sees it after
    # the current callback is finished. (SIGTERM is what ros2 launch sends when a
    # program does not stop after Ctrl+C.)
    stop_requests = []

    def remember_stop_request(signal_number, frame):
        stop_requests.append(signal_number)

    signal.signal(signal.SIGINT, remember_stop_request)
    signal.signal(signal.SIGTERM, remember_stop_request)

    executor = SingleThreadedExecutor()
    executor.add_node(node)
    try:
        while len(stop_requests) == 0:
            executor.spin_once(timeout_sec=0.1)
    finally:
        # Also after an error in our code: never leave the robot driving
        node.stop()
        node.destroy_node()
        rclpy.shutdown()
