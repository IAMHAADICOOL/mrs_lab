# The virtual robot: a robot that exists only in the software. It publishes a position, and the
# real robots can hear it like any other robot. It is the centre of the formation, so the
# formation stands where the virtual robot stands, and drives where it drives.
#
# In the experiment file:
#   virtual_robot:
#     waypoints: [[-0.9, -0.6], [0.9, 0.6]]   # it starts at the first one. Only one = it stays there
#     speed: 0.05                             # m/s
#     start_delay: 45                         # s, time for the robots to make the formation

from geometry_msgs.msg import PoseStamped
from rclpy.node import Node

from consensus_auction.common.base_robot_node import run_node
from consensus_auction.common.config import load_experiment
from consensus_auction.common.robot_state import vector_length

PUBLISH_RATE = 20.0   # positions per second


class VirtualRobotNode(Node):

    def __init__(self):
        super().__init__('virtual_robot')
        experiment_file = self.declare_parameter('experiment', '').value
        use_sim = self.declare_parameter('use_sim', False).value
        settings = load_experiment(experiment_file, use_sim)['virtual_robot']

        self.waypoints = settings['waypoints']
        self.speed = settings.get('speed', 0.0)
        self.start_delay = settings.get('start_delay', 0.0)

        self.x = float(self.waypoints[0][0])
        self.y = float(self.waypoints[0][1])
        self.next_waypoint = 1     # the number of the waypoint it drives to
        self.start_time = self.get_clock().now()

        self.publisher = self.create_publisher(PoseStamped, '/virtual_robot/pose', 10)
        self.create_timer(1.0 / PUBLISH_RATE, self.step)

    def step(self):
        passed_time = (self.get_clock().now() - self.start_time).nanoseconds / 1000000000.0
        if passed_time > self.start_delay:
            self.move()

        message = PoseStamped()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = 'world'
        message.pose.position.x = self.x
        message.pose.position.y = self.y
        message.pose.orientation.w = 1.0
        self.publisher.publish(message)

    def move(self):
        """One small step towards the next waypoint."""
        if self.next_waypoint >= len(self.waypoints):
            return    # the last waypoint is reached
        goal_x, goal_y = self.waypoints[self.next_waypoint]
        dx = goal_x - self.x
        dy = goal_y - self.y
        distance = vector_length(dx, dy)
        step_length = self.speed / PUBLISH_RATE
        if distance <= step_length:
            self.x = float(goal_x)
            self.y = float(goal_y)
            self.next_waypoint = self.next_waypoint + 1
        else:
            self.x = self.x + dx / distance * step_length
            self.y = self.y + dy / distance * step_length

    def stop(self):
        """Nothing to stop, this robot is not real."""


def main():
    run_node(VirtualRobotNode)


if __name__ == '__main__':
    main()
