# Draws our own things in RViz (topic /lab4/markers):
#   - a coloured disc and the name of every robot, and the way it drove
#   - an arrow from robot j to robot i when i hears j (the information flows along the arrow)
#   - a cross at the meeting point from the theory (assignment 1)
#   - the virtual robot or the Crazyflie leader, and a ring at the place of every robot in
#     the formation (assignment 2)
#   - the tasks of a mission, what every robot is doing, a ring at the place it drives to, and
#     an arrow from its virtual robot, which stands at the task (assignment 3)
#
# It only looks at the robots. Without this node they drive exactly the same.

import math

from rclpy.node import Node

from geometry_msgs.msg import Point, PoseStamped
from nav_msgs.msg import Odometry
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker, MarkerArray

from consensus_auction.a2_formation.formations import get_offsets
from consensus_auction.common.base_robot_node import run_node
from consensus_auction.common.config import get_herover_names, load_experiment
from consensus_auction.common.robot_state import RobotState, vector_length
from consensus_auction.common.topology import build_topology, compute_robot_weights
from consensus_auction_msgs.msg import FormationCommand, Links, TaskStatus

# The same colours as in the plots (red, green, blue from 0 to 1)
COLORS = {
    'herover_1': (0.15, 0.49, 0.88),   # blue
    'herover_2': (0.96, 0.45, 0.19),   # orange
    'herover_3': (0.00, 0.72, 0.58),   # aqua
    'herover_4': (0.95, 0.65, 0.00),   # yellow
    'herover_5': (0.93, 0.50, 0.67),   # magenta
    'herover_6': (0.00, 0.54, 0.09),   # green
}
WHITE = (1.0, 1.0, 1.0)
GRAY = (0.65, 0.65, 0.65)
RED = (0.92, 0.27, 0.28)
BLACK = (0.1, 0.1, 0.1)
ROBOT_RADIUS = 0.17


class VisualizerNode(Node):

    def __init__(self):
        super().__init__('visualizer')
        experiment_file = self.declare_parameter('experiment', '').value
        use_sim = self.declare_parameter('use_sim', False).value
        self.experiment = load_experiment(experiment_file, use_sim)

        self.robots = {}
        self.links = {}    # name -> names of the robots it hears
        self.paths = {}    # name -> list of points
        for name in get_herover_names(self.experiment):
            self.robots[name] = RobotState(name)
            self.links[name] = []
            self.paths[name] = []
            self.create_subscription(Odometry, '/' + name + '/odom', self.odom_callback, 10)
            self.create_subscription(Links, '/' + name + '/links', self.links_callback, 10)
        self.meeting_point = None
        self.start_is_known = False

        # The centre of the formation: the virtual robot, the leader, or None (assignment 1)
        self.centre = None
        if 'virtual_robot' in self.experiment:
            self.centre = RobotState('virtual')
            self.create_subscription(PoseStamped, '/virtual_robot/pose', self.centre_callback, 10)
        elif 'leader' in self.experiment:
            self.centre = RobotState('leader')
            self.create_subscription(PoseStamped, '/cf_1/pose', self.centre_callback, 10)
        if self.centre is not None:
            self.offsets = get_offsets(self.experiment)
            self.paths[self.centre.name] = []

        # A mission: what every robot is doing, and where it should be
        self.has_mission = 'tasks' in self.experiment
        self.statuses = {}    # name -> its last TaskStatus
        self.places = {}      # name -> (x, y), or None without a task
        # In a mission every robot has its own virtual robot, which stands at its task.
        # name -> RobotState, or None without a task
        self.virtual_robots = {}
        if self.has_mission:
            self.create_subscription(TaskStatus, '/mission/status', self.status_callback, 50)
            for name in self.robots:
                self.places[name] = None
                self.virtual_robots[name] = None
                self.create_subscription(FormationCommand, '/' + name + '/formation_command',
                                         self.make_command_callback(name), 10)

        self.publisher = self.create_publisher(MarkerArray, '/lab4/markers', 10)
        self.create_timer(0.1, self.draw)

    def odom_callback(self, message):
        robot = self.robots[message.child_frame_id]
        robot.x = message.pose.pose.position.x
        robot.y = message.pose.pose.position.y
        robot.has_position = True
        self.add_to_path(robot)

    def centre_callback(self, message):
        self.centre.x = message.pose.position.x
        self.centre.y = message.pose.position.y
        self.centre.has_position = True
        self.add_to_path(self.centre)

    def add_to_path(self, robot):
        # Add a point to the path when the robot has moved more than 2 cm
        path = self.paths[robot.name]
        if len(path) > 0:
            moved = vector_length(robot.x - path[-1].x, robot.y - path[-1].y)
            if moved < 0.02:
                return
        path.append(Point(x=robot.x, y=robot.y, z=0.01))

    def links_callback(self, message):
        self.links[message.robot] = message.hears

    def status_callback(self, message):
        self.statuses[message.robot] = message

    def make_command_callback(self, name):
        """A FormationCommand does not contain the name of the robot. So every robot gets its own
        callback function, which remembers the name."""
        def command_callback(message):
            if message.active:
                self.places[name] = (message.virtual_x + message.offset_x, message.virtual_y + message.offset_y)
                virtual_robot = RobotState('virtual')
                virtual_robot.x = message.virtual_x
                virtual_robot.y = message.virtual_y
                self.virtual_robots[name] = virtual_robot
            else:
                self.places[name] = None
                self.virtual_robots[name] = None
        return command_callback

    def find_meeting_point(self):
        """The weighted average of the start positions, see topology.py"""
        weights = compute_robot_weights(build_topology(self.experiment))
        if weights is None:
            self.get_logger().info('no spanning tree: there is no common meeting point')
            return
        x = 0.0
        y = 0.0
        for name in weights:
            x = x + weights[name] * self.robots[name].x
            y = y + weights[name] * self.robots[name].y
        self.meeting_point = (x, y)
        self.get_logger().info('meeting point from the theory: (%.2f, %.2f)' % (x, y))

    def create_marker(self, group, number, marker_type, color):
        """RViz knows a marker by its group (ns) and number (id). The same group and
        number again replaces the old marker."""
        marker = Marker()
        marker.header.frame_id = 'world'
        marker.ns = group
        marker.id = number
        marker.type = marker_type
        marker.action = Marker.ADD
        marker.pose.orientation.w = 1.0
        marker.color = ColorRGBA(r=color[0], g=color[1], b=color[2], a=1.0)
        return marker

    def draw(self):
        for robot in self.robots.values():
            if not robot.has_position:
                return
        if self.centre is not None and not self.centre.has_position:
            return
        if self.centre is None and not self.has_mission and not self.start_is_known:
            self.start_is_known = True
            self.find_meeting_point()

        # The first marker removes everything that was drawn before
        clear = Marker()
        clear.action = Marker.DELETEALL
        markers = [clear]

        number = 0
        for name in self.robots:
            number = number + 1
            self.draw_robot(markers, name, number)
            for heard_name in self.links[name]:
                if heard_name in self.robots:
                    self.draw_arrow(markers, self.robots[heard_name], self.robots[name])
                elif self.centre is not None:
                    # Assignment 2: one virtual robot (or the Crazyflie) for everybody
                    self.draw_arrow(markers, self.centre, self.robots[name])
                elif self.virtual_robots[name] is not None:
                    # Mission: the virtual robot of this robot, at the location of its task
                    self.draw_arrow(markers, self.virtual_robots[name], self.robots[name])
        self.draw_meeting_point(markers)
        if self.centre is not None:
            self.draw_formation(markers)
        if self.has_mission:
            self.draw_tasks(markers)

        message = MarkerArray()
        message.markers = markers
        self.publisher.publish(message)

    def draw_robot(self, markers, name, number):
        robot = self.robots[name]
        color = COLORS[name]

        disc = self.create_marker('robots', number, Marker.CYLINDER, color)
        disc.pose.position.x = robot.x
        disc.pose.position.y = robot.y
        disc.scale.x = 2.0 * ROBOT_RADIUS
        disc.scale.y = 2.0 * ROBOT_RADIUS
        disc.scale.z = 0.02
        markers.append(disc)

        text = self.create_marker('names', number, Marker.TEXT_VIEW_FACING, WHITE)
        text.pose.position.x = robot.x
        text.pose.position.y = robot.y
        text.pose.position.z = 0.45
        text.scale.z = 0.14
        text.text = name
        if name in self.statuses and self.statuses[name].task_id != '':
            # No spaces: RViz draws them much too wide
            text.text = name + '\n' + self.statuses[name].task_id + ':' + self.statuses[name].state
        markers.append(text)

        if len(self.paths[name]) > 1:
            path = self.create_marker('paths', number, Marker.LINE_STRIP, color)
            path.scale.x = 0.02
            path.points = self.paths[name]
            markers.append(path)

    def draw_arrow(self, markers, talker, listener):
        dx = listener.x - talker.x
        dy = listener.y - talker.y
        distance = vector_length(dx, dy)
        if distance < 2.0 * ROBOT_RADIUS:
            return
        # From the edge of one robot to the edge of the other one
        edge_x = dx / distance * ROBOT_RADIUS
        edge_y = dy / distance * ROBOT_RADIUS
        arrow = self.create_marker('links', len(markers), Marker.ARROW, WHITE)
        arrow.color.a = 0.6
        arrow.scale.x = 0.015   # thickness of the line
        arrow.scale.y = 0.06    # thickness of the head
        arrow.scale.z = 0.09    # length of the head
        arrow.points = [Point(x=talker.x + edge_x, y=talker.y + edge_y, z=0.2),
                        Point(x=listener.x - edge_x, y=listener.y - edge_y, z=0.2)]
        markers.append(arrow)

    def draw_formation(self, markers):
        """The centre of the formation as a small black disc, and a ring at every place."""
        disc = self.create_marker('centre', 0, Marker.CYLINDER, BLACK)
        disc.pose.position.x = self.centre.x
        disc.pose.position.y = self.centre.y
        disc.scale.x = 0.12
        disc.scale.y = 0.12
        disc.scale.z = 0.02
        markers.append(disc)

        text = self.create_marker('centre', 1, Marker.TEXT_VIEW_FACING, WHITE)
        text.pose.position.x = self.centre.x
        text.pose.position.y = self.centre.y
        text.pose.position.z = 0.7
        text.scale.z = 0.12
        text.text = self.centre.name
        markers.append(text)

        path_points = self.paths[self.centre.name]
        if len(path_points) > 1:
            path = self.create_marker('centre', 2, Marker.LINE_STRIP, BLACK)
            path.scale.x = 0.015
            path.points = path_points
            markers.append(path)

        number = 10
        for name in self.robots:
            number = number + 1
            offset_x, offset_y = self.offsets[name]
            ring = self.create_marker('places', number, Marker.LINE_STRIP, COLORS[name])
            ring.scale.x = 0.02
            ring.points = make_circle(self.centre.x + offset_x, self.centre.y + offset_y, 0.22)
            markers.append(ring)

    def draw_tasks(self, markers):
        """A small disc and the name of every task: white = not started, red = a robot is working
        on it, gray = done. And a ring at the place where every robot should be."""
        number = 0
        for task_id in self.experiment['tasks']:
            number = number + 1
            settings = self.experiment['tasks'][task_id]
            finished_robots = 0
            is_working = False
            for status in self.statuses.values():
                if task_id in status.finished_tasks:
                    finished_robots = finished_robots + 1
                if status.task_id == task_id and status.state == 'WORKING':
                    is_working = True

            color = WHITE
            label = task_id
            if finished_robots >= settings.get('robots', 1):
                color = GRAY
                label = task_id + ':done'
            elif is_working:
                color = RED

            disc = self.create_marker('tasks', number, Marker.CYLINDER, color)
            disc.pose.position.x = float(settings['location'][0])
            disc.pose.position.y = float(settings['location'][1])
            disc.scale.x = 0.14
            disc.scale.y = 0.14
            disc.scale.z = 0.02
            markers.append(disc)

            text = self.create_marker('task_names', number, Marker.TEXT_VIEW_FACING, color)
            text.pose.position.x = disc.pose.position.x
            text.pose.position.y = disc.pose.position.y - 0.17
            text.pose.position.z = 0.05
            text.scale.z = 0.14
            text.text = label
            markers.append(text)

        number = 0
        for name in self.robots:
            number = number + 1
            if self.places[name] is None:
                continue
            place_x, place_y = self.places[name]
            ring = self.create_marker('places', number, Marker.LINE_STRIP, COLORS[name])
            ring.scale.x = 0.02
            ring.points = make_circle(place_x, place_y, 0.22)
            markers.append(ring)

    def draw_meeting_point(self, markers):
        if self.meeting_point is None:
            return
        x, y = self.meeting_point
        cross = self.create_marker('meeting_point', 0, Marker.LINE_LIST, (0.92, 0.27, 0.28))
        cross.scale.x = 0.03
        cross.points = [Point(x=x - 0.1, y=y - 0.1, z=0.02), Point(x=x + 0.1, y=y + 0.1, z=0.02),
                        Point(x=x - 0.1, y=y + 0.1, z=0.02), Point(x=x + 0.1, y=y - 0.1, z=0.02)]
        markers.append(cross)

    def stop(self):
        """Nothing to stop, this node does not move a robot."""


def make_circle(centre_x, centre_y, radius):
    points = []
    for k in range(25):
        angle = 2.0 * math.pi * k / 24.0
        x = centre_x + radius * math.cos(angle)
        y = centre_y + radius * math.sin(angle)
        points.append(Point(x=x, y=y, z=0.03))
    return points


def main():
    run_node(VisualizerNode)


if __name__ == '__main__':
    main()
