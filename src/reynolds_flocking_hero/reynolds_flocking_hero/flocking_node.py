# The ROS 2 node that makes the robots flock.
#
# One node controls all robots, but every robot only uses information about
# the robots inside its own neighbourhood (distance + field of view). So the
# logic is the same as if every robot had its own small computer.
#
# Every control step (20 times per second) for every robot:
#   1. find its neighbours
#   2. compute separation, alignment, cohesion and obstacle accelerations
#   3. combine them into one acceleration
#   4. update the velocity a little bit:  v = v + a * dt
#   5. send the velocity to the robot on /herover_X/cmd_vel
# CHANGED: the robots are herover_1, herover_2, ... (was robot_0, robot_1, ... in Stage)

import math
import random

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
# CHANGED: needed in main(), so the robots can still be stopped after Ctrl+C
from rclpy.signals import SignalHandlerOptions

# CHANGED: Point and Marker are needed to draw the field of view of every robot
from geometry_msgs.msg import Point, PoseStamped, Twist, Vector3Stamped
from nav_msgs.msg import OccupancyGrid, Odometry, Path
from visualization_msgs.msg import Marker, MarkerArray

# CHANGED: the Python folder of this package is now reynolds_flocking_hero
from reynolds_flocking_hero.reynolds_rules import RobotState, find_neighbours, separation_rule, alignment_rule, cohesion_rule, vector_length, limit_vector
from reynolds_flocking_hero.obstacle_avoidance import ObstacleMap, steer_to_avoid, touch_sensor, force_field
from reynolds_flocking_hero.navigation import PathField, goal_rule, straight_to_goal, build_heat_map_message, build_route_message, build_goal_markers


class FlockingNode(Node):

    def __init__(self):
        super().__init__('reynolds_flocking')

        
        # 1. Read all parameters (values come from config/flocking_params.yaml)
        self.num_robots = self.declare_parameter('num_robots', 10).value
        self.control_rate = self.declare_parameter('control_rate', 20.0).value

        self.neighbour_radius = self.declare_parameter('neighbour_radius', 1.0).value
        self.fov_degrees = self.declare_parameter('fov_degrees', 360.0).value

        self.weight_separation = self.declare_parameter('weight_separation', 0.06).value
        self.weight_alignment = self.declare_parameter('weight_alignment', 1.0).value
        self.weight_cohesion = self.declare_parameter('weight_cohesion', 0.5).value
        self.separation_distance_power = self.declare_parameter('separation_distance_power', 3.0).value

        self.max_speed = self.declare_parameter('max_speed', 0.3).value
        self.min_speed = self.declare_parameter('min_speed', 0.15).value
        self.max_acceleration = self.declare_parameter('max_acceleration', 0.5).value
        self.initial_speed = self.declare_parameter('initial_speed', 0.15).value
        self.random_seed = self.declare_parameter('random_seed', 42).value

        self.obstacle_mode = self.declare_parameter('obstacle_mode', 'steer').value
        self.weight_obstacle = self.declare_parameter('weight_obstacle', 1.0).value
        self.look_ahead = self.declare_parameter('look_ahead', 0.8).value
        self.clearance = self.declare_parameter('clearance', 0.15).value
        self.touch_distance = self.declare_parameter('touch_distance', 0.2).value
        self.field_width = self.declare_parameter('field_width', 0.25).value

        self.combine_mode = self.declare_parameter('combine_mode', 'weighted_sum').value

        self.goal_mode = self.declare_parameter('goal_mode', 'straight').value
        self.weight_goal = self.declare_parameter('weight_goal', 1.0).value
        self.slow_radius = self.declare_parameter('slow_radius', 1.5).value
        #  A larger slow_radius means a gentler, longer approach. A smaller one means a late, hard brake.
        self.stop_radius = self.declare_parameter('stop_radius', 0.1).value
        # Each robot uses its own distance, not the centroid's. The swarm ends as a cluster, 
        # because separation keeps the robots from stacking on one point
        self.wall_margin = self.declare_parameter('wall_margin', 0.2).value
        # It becomes ceil(0.2 / 0.05) = 4 cells.
        # Every free cell within a 4-cell disc of any wall cell is marked "near wall".
        # In Dijkstra, a step into a near-wall cell costs 4× more (NEAR_WALL_COST_FACTOR).

        # Time between two control steps, in seconds (dt in v = v + a * dt)
        self.dt = 1.0 / self.control_rate

        
        # Create one RobotState for every robot
        self.robots = []
        for robot_id in range(self.num_robots):
            self.robots.append(RobotState(robot_id))

        # The map is received later on the /map topic
        self.obstacle_map = None

        # The goal is received on the topic /goal_pose (the "2D Goal Pose"
        # button in RViz). Until then there is no goal and the swarm flocks freely.
        self.goal_x = None
        self.goal_y = None
        self.path_field = None
        self.heat_map_message = None
        # pathfield is PathField object used by robot to navigate
        # heat_map_message is OccupancyGrid message published to /flocking/path_field for RViz visualization

        # The robots start standing still, so they have no direction yet.
        # We give each one a small random velocity once all odom has arrived.
        self.started = False
        self.random_generator = random.Random(self.random_seed)

        # Publishers and subscribers for every robot
        self.velocity_publishers = []
        self.separation_publishers = []
        self.alignment_publishers = []
        self.cohesion_publishers = []
        self.obstacle_publishers = []
        self.total_publishers = []

        for robot_id in range(self.num_robots):
            # CHANGED: hero_sim and the real robots are called herover_1, herover_2, ...
            # They start at 1, our robot_id starts at 0, so we add 1.
            robot_number = robot_id + 1
            name = 'herover_' + str(robot_number)

            self.velocity_publishers.append(
                self.create_publisher(Twist, '/' + name + '/cmd_vel', 10))

            # Extra topics only for plotting (record them with ros2 bag)
            self.separation_publishers.append(
                self.create_publisher(Vector3Stamped, '/' + name + '/flocking/separation', 10))
            self.alignment_publishers.append(
                self.create_publisher(Vector3Stamped, '/' + name + '/flocking/alignment', 10))
            self.cohesion_publishers.append(
                self.create_publisher(Vector3Stamped, '/' + name + '/flocking/cohesion', 10))
            self.obstacle_publishers.append(
                self.create_publisher(Vector3Stamped, '/' + name + '/flocking/obstacle', 10))
            self.total_publishers.append(
                self.create_publisher(Vector3Stamped, '/' + name + '/flocking/total_acceleration', 10))

            # All robots use the same callback. The callback finds out which
            # CHANGED: robot the message belongs to from msg.child_frame_id (was header.frame_id)
            self.create_subscription(Odometry, '/' + name + '/odom', self.odom_callback, 10)

        # The map server sends the map only once, and keeps it for late
        # subscribers ("transient local"). Our subscriber must ask for that too.
        # the following QoS settings are required after checking the 
        # topic settings in the terminal.
        map_qos = QoSProfile(depth=1)
        map_qos.durability = DurabilityPolicy.TRANSIENT_LOCAL
        map_qos.reliability = ReliabilityPolicy.RELIABLE
        self.create_subscription(OccupancyGrid, '/map', self.map_callback, map_qos)

        # Goal in, pictures for RViz out
        self.create_subscription(PoseStamped, '/goal_pose', self.goal_callback, 10)
        self.heat_map_publisher = self.create_publisher(OccupancyGrid, '/flocking/path_field', 1)
        self.route_publisher = self.create_publisher(Path, '/flocking/route', 1)
        self.marker_publisher = self.create_publisher(MarkerArray, '/flocking/goal_markers', 1)
        self.create_timer(0.5, self.publish_visuals)
        # CHANGED: the field of view of every robot for RViz, sent every control step
        self.fov_publisher = self.create_publisher(MarkerArray, '/flocking/fov_markers', 1)

        # Timer: call control_step() 'control_rate' times per second
        self.create_timer(self.dt, self.control_step)

        self.get_logger().info(
            'Flocking started for ' + str(self.num_robots) + ' robots, '
            + 'radius=' + str(self.neighbour_radius) + ' m, '
            + 'FOV=' + str(self.fov_degrees) + ' deg, '
            + 'obstacle_mode=' + self.obstacle_mode + ', '
            + 'combine_mode=' + self.combine_mode)

    # Callbacks: store incoming data
    def odom_callback(self, msg):
        """Save the position and velocity of one robot.
        child_frame_id looks like 'herover_3' -> this message is for robot_id 2."""
        # CHANGED: in hero_sim and on the real robots header.frame_id is 'world' for every
        # robot. The name of the robot is in child_frame_id instead, and it starts at 1.
        robot_name = msg.child_frame_id
        robot_number = int(robot_name.replace('herover_', ''))
        robot_id = robot_number - 1
        if robot_id < 0 or robot_id >= self.num_robots:
            return
        robot = self.robots[robot_id]

        robot.x = msg.pose.pose.position.x
        robot.y = msg.pose.pose.position.y

        # Turn the quaternion into a yaw angle (rotation around z)
        q = msg.pose.pose.orientation
        robot.yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))

        # Stage reports velocity in the robot's own frame. Rotate it into the
        # world frame. (yaw is 0 for us, so this changes nothing, but it is correct.)
        # CHANGED (comment only): hero_sim and the real robots also give the velocity in the
        # robot's own frame. On the real robots the yaw comes from motion capture and is not 0,
        # so this rotation is really needed there.
        body_vx = msg.twist.twist.linear.x
        body_vy = msg.twist.twist.linear.y
        robot.measured_vx = math.cos(robot.yaw) * body_vx - math.sin(robot.yaw) * body_vy
        robot.measured_vy = math.sin(robot.yaw) * body_vx + math.cos(robot.yaw) * body_vy

        robot.has_odom = True

    def map_callback(self, msg):
        self.obstacle_map = ObstacleMap(msg)
        self.get_logger().info(
            'Map received: ' + str(msg.info.width) + ' x ' + str(msg.info.height)
            + ' cells, ' + str(msg.info.resolution) + ' m per cell')

    def goal_callback(self, msg):
        """A new goal was clicked in RViz (or published). Only x and y are used."""
        # CHANGED: the map frame of hero_sim and of the real robots is 'world', not 'map'
        if msg.header.frame_id != 'world' and msg.header.frame_id != '':
            self.get_logger().warn('Goal ignored: its frame is ' + msg.header.frame_id + ', it must be world')
            return
        if self.obstacle_map is None:
            self.get_logger().warn('Goal ignored: no map received yet')
            return

        goal_x = msg.pose.position.x
        goal_y = msg.pose.position.y
        if self.obstacle_map.is_wall(goal_x, goal_y):
            self.get_logger().warn('Goal ignored: (' + str(round(goal_x, 2)) + ', '
                                   + str(round(goal_y, 2)) + ') is inside a wall')
            return

        path_field = None
        if self.goal_mode == 'path':
            path_field = PathField(self.obstacle_map, goal_x, goal_y, self.wall_margin)
            # Can at least one robot reach the goal?
            reachable = 0
            for robot in self.robots:
                if robot.has_odom and path_field.distance_and_direction(robot.x, robot.y) is not None:
                    reachable = reachable + 1
            if reachable == 0:
                self.get_logger().warn('Goal ignored: no robot can reach it (walls all around?)')
                return

        self.goal_x = goal_x
        self.goal_y = goal_y
        self.path_field = path_field
        now = self.get_clock().now().to_msg()
        self.heat_map_message = build_heat_map_message(
            self.obstacle_map, goal_x, goal_y, path_field, now)
        self.get_logger().info('New goal: (' + str(round(goal_x, 2)) + ', ' + str(round(goal_y, 2))
                               + '), goal_mode=' + self.goal_mode)

    def publish_visuals(self):
        """Pictures for RViz, twice a second: heat map, planned route, goal markers."""
        if self.goal_x is None:
            return
        now = self.get_clock().now().to_msg()

        self.heat_map_message.header.stamp = now
        self.heat_map_publisher.publish(self.heat_map_message)

        sum_x = 0.0
        sum_y = 0.0
        for robot in self.robots:
            sum_x = sum_x + robot.x
            sum_y = sum_y + robot.y
        centroid_x = sum_x / self.num_robots
        centroid_y = sum_y / self.num_robots
        self.route_publisher.publish(build_route_message(
            self.path_field, centroid_x, centroid_y, self.goal_x, self.goal_y, now))

        self.marker_publisher.publish(build_goal_markers(
            self.goal_x, self.goal_y, self.slow_radius, self.stop_radius, now))

    # The main loop
    def control_step(self):
        # Wait until we know where every robot is
        for robot in self.robots:
            if not robot.has_odom:
                self.get_logger().info('Waiting for odom from all robots', throttle_duration_sec=2.0)
                return

        if not self.started:
            self.give_random_start_velocities()
            self.started = True

        if self.obstacle_mode != 'none' and self.obstacle_map is None:
            self.get_logger().warn('No map received yet, obstacle avoidance is off for now',
                                   throttle_duration_sec=2.0)

        # Compute the new velocity of every robot first 
        results = []
        for robot in self.robots:
            result = self.compute_robot(robot)
            results.append(result)

        # and only then send them, so every robot used the same snapshot
        for robot_id in range(self.num_robots):
            if not rclpy.ok():
                return
            robot = self.robots[robot_id]
            result = results[robot_id]
            robot.command_vx = result['new_vx']
            robot.command_vy = result['new_vy']
            self.update_heading(robot)
            self.send_velocity(robot)
            self.publish_accelerations(robot_id, result)

        # CHANGED: draw the field of view with the new headings
        self.publish_fov_markers()

    def compute_robot(self, robot):
        """All the flocking math for one robot. Returns a dictionary with
        every acceleration and the new velocity."""

        # 1: who can I see?
        neighbours = find_neighbours(robot, self.robots, self.neighbour_radius, self.fov_degrees)

        # 2: the three Reynolds rules
        separation_x, separation_y = separation_rule(
            robot, neighbours, self.weight_separation, self.separation_distance_power)
        alignment_x, alignment_y = alignment_rule(robot, neighbours, self.weight_alignment)
        cohesion_x, cohesion_y = cohesion_rule(robot, neighbours, self.weight_cohesion)

        # 3: obstacle avoidance
        obstacle_x, obstacle_y = self.compute_obstacle_acceleration(robot)

        # 3b: navigation to the goal (zero if no goal was given)
        goal_acceleration_x, goal_acceleration_y, min_speed_scale = self.compute_goal(robot)

        # 4: combine everything into one acceleration
        if self.combine_mode == 'priority':
            total_x, total_y = self.combine_with_priority(
                [[obstacle_x, obstacle_y],
                 [separation_x, separation_y],
                 [goal_acceleration_x, goal_acceleration_y],
                 [alignment_x, alignment_y],
                 [cohesion_x, cohesion_y]])
        else:
            # Weighted sum (the weights are already inside each rule)
            total_x = separation_x + alignment_x + cohesion_x + obstacle_x + goal_acceleration_x
            total_y = separation_y + alignment_y + cohesion_y + obstacle_y + goal_acceleration_y
            # A real robot cannot accelerate faster than its motors allow
            total_x, total_y = limit_vector(total_x, total_y, self.max_acceleration)

        # 5: change the velocity a little bit:  v_new = v_old + a * dt
        new_vx = robot.command_vx + total_x * self.dt
        new_vy = robot.command_vy + total_y * self.dt
        new_vx, new_vy = self.limit_speed(new_vx, new_vy, robot, min_speed_scale)
        # min_speed_scale is 0 near the goal, so the robots may slow down and stop. 
        # Far from the goal it is 1, so the robots keep moving at least at min_speed.
        result = {
            'neighbours': len(neighbours),
            'separation_x': separation_x, 'separation_y': separation_y,
            'alignment_x': alignment_x, 'alignment_y': alignment_y,
            'cohesion_x': cohesion_x, 'cohesion_y': cohesion_y,
            'obstacle_x': obstacle_x, 'obstacle_y': obstacle_y,
            'total_x': total_x, 'total_y': total_y,
            'new_vx': new_vx, 'new_vy': new_vy,
        }
        return result

    def compute_goal(self, robot):
        """Navigation to the goal. Returns the acceleration and a factor for
        min_speed. The factor is 0 inside slow_radius, so the robot may stop."""
        # Handles the case when there is no goal set.
        if self.goal_x is None:
            return 0.0, 0.0, 1.0

        distance, direction_x, direction_y = self.distance_and_direction_to_goal(robot)
        acceleration_x, acceleration_y = goal_rule(
            robot, distance, direction_x, direction_y,
            self.weight_goal, self.max_speed, self.slow_radius, self.stop_radius)

        # Far from the goal the robots keep moving (min_speed). Close to the
        # goal they must be allowed to stop, otherwise they circle around it.
        min_speed_scale = 1.0
        if distance < self.slow_radius:
            min_speed_scale = 0.0
        return acceleration_x, acceleration_y, min_speed_scale

    def distance_and_direction_to_goal(self, robot):
        """Distance left and unit vector towards the goal: around the walls in
        'path' mode, along the straight line in 'straight' mode."""
        if self.path_field is not None:
            answer = self.path_field.distance_and_direction(robot.x, robot.y)
            if answer is not None:
                return answer
            # The robot is in a cell without a number: use the straight line
        return straight_to_goal(robot, self.goal_x, self.goal_y)

    def compute_obstacle_acceleration(self, robot):
        if self.obstacle_map is None:
            return 0.0, 0.0

        if self.obstacle_mode == 'steer':
            steer_x, steer_y = steer_to_avoid(
                self.obstacle_map, robot, self.look_ahead, self.clearance, self.weight_obstacle)
            touch_x, touch_y = touch_sensor(
                self.obstacle_map, robot, self.touch_distance, self.weight_obstacle)
            return steer_x + touch_x, steer_y + touch_y
        # both are combined so that one covers the blind spots of the other. 
        # The touch sensor is very short range, but it can detect walls that are too close to the robot's side. 
        # The tube is a long range sensor, but it has blind spots on the sides of the robot.

        if self.obstacle_mode == 'field':
            return force_field(self.obstacle_map, robot, self.field_width, self.weight_obstacle)

        # obstacle_mode == 'none'
        return 0.0, 0.0

    def combine_with_priority(self, accelerations_in_priority_order):
        """Prioritised acceleration allocation (Reynolds 1987).

        We have a budget of 'max_acceleration'. The most important request
        (obstacle) is served first, then separation, alignment, cohesion.
        When the budget is used up, the remaining requests are cut off.
        """
        total_x = 0.0
        total_y = 0.0
        budget_left = self.max_acceleration

        for acceleration in accelerations_in_priority_order:
            acceleration_x = acceleration[0]
            acceleration_y = acceleration[1]
            size = vector_length(acceleration_x, acceleration_y)

            if size <= budget_left:
                # Enough budget: take the full request
                total_x = total_x + acceleration_x
                total_y = total_y + acceleration_y
                budget_left = budget_left - size
            else:
                # Not enough: take only the part that still fits, then stop
                if size > 0.0:
                    fraction = budget_left / size
                    total_x = total_x + acceleration_x * fraction
                    total_y = total_y + acceleration_y * fraction
                break

        return total_x, total_y

    def limit_speed(self, vx, vy, robot, min_speed_scale):
        """Keep the speed between min_speed and max_speed. Near the goal
        min_speed_scale is smaller than 1, so the robots may slow down and stop."""
        speed = vector_length(vx, vy)
        minimum_speed = self.min_speed * min_speed_scale

        if speed > self.max_speed:
            vx = vx / speed * self.max_speed
            vy = vy / speed * self.max_speed
        elif speed < minimum_speed:
            if speed > 0.000001:
                # Same direction, but at least the minimum speed
                vx = vx / speed * minimum_speed
                vy = vy / speed * minimum_speed
            else:
                # Velocity is exactly zero: keep going along the last heading
                vx = math.cos(robot.heading) * minimum_speed
                vy = math.sin(robot.heading) * minimum_speed

        return vx, vy

    def update_heading(self, robot):
        """The robots are omnidirectional, so the heading is the direction of
        the velocity vector. If the robot is (almost) standing still the
        direction is not defined, so we keep the old heading."""
        speed = vector_length(robot.command_vx, robot.command_vy)
        if speed > 0.01:
            robot.heading = math.atan2(robot.command_vy, robot.command_vx)

    def publish_fov_markers(self):
        """CHANGED: new. Draws the neighbourhood of every robot in RViz: a sector of a circle
        with radius neighbour_radius and angle fov_degrees, centred on the robot's heading.
        The robots inside it are the neighbours. With fov_degrees 360 it is a full circle."""
        now = self.get_clock().now().to_msg()
        markers = MarkerArray()

        for robot in self.robots:
            centre = Point()
            centre.x = robot.x
            centre.y = robot.y
            centre.z = 0.01   # just above the map, so the map does not hide it
            arc_points = self.fov_arc_points(robot, centre.z)

            # Filled sector, see-through: one thin triangle
            # (centre, point on the arc, next point on the arc) for every piece of the arc
            fill = Marker()
            fill.header.frame_id = 'world'
            fill.header.stamp = now
            fill.ns = 'fov_fill'
            fill.id = robot.robot_id
            fill.type = Marker.TRIANGLE_LIST
            fill.action = Marker.ADD
            fill.pose.orientation.w = 1.0
            fill.scale.x = 1.0
            fill.scale.y = 1.0
            fill.scale.z = 1.0
            fill.color.r = 0.3
            fill.color.g = 0.7
            fill.color.b = 1.0
            fill.color.a = 0.12
            for index in range(len(arc_points) - 1):
                fill.points.append(centre)
                fill.points.append(arc_points[index])
                fill.points.append(arc_points[index + 1])

            # Border line: from the centre along the arc and back to the centre.
            # For a full circle only the arc is drawn.
            border = Marker()
            border.header.frame_id = 'world'
            border.header.stamp = now
            border.ns = 'fov_border'
            border.id = robot.robot_id
            border.type = Marker.LINE_STRIP
            border.action = Marker.ADD
            border.pose.orientation.w = 1.0
            border.scale.x = 0.015   # line width (m)
            border.color.r = 0.3
            border.color.g = 0.7
            border.color.b = 1.0
            border.color.a = 0.8
            full_circle = self.fov_degrees >= 360.0
            if not full_circle:
                border.points.append(centre)
            for point in arc_points:
                border.points.append(point)
            if not full_circle:
                border.points.append(centre)

            markers.markers.append(fill)
            markers.markers.append(border)

        self.fov_publisher.publish(markers)

    def fov_arc_points(self, robot, height):
        """CHANGED: new. Points on the arc of the field of view, from the right edge
        (heading - half the angle) to the left edge (heading + half the angle)."""
        fov_degrees = min(self.fov_degrees, 360.0)
        half_fov = math.radians(fov_degrees) / 2.0
        start_angle = robot.heading - half_fov
        number_of_pieces = 64
        piece_angle = 2.0 * half_fov / number_of_pieces

        points = []
        for count in range(number_of_pieces + 1):
            angle = start_angle + count * piece_angle
            point = Point()
            point.x = robot.x + self.neighbour_radius * math.cos(angle)
            point.y = robot.y + self.neighbour_radius * math.sin(angle)
            point.z = height
            points.append(point)
        return points

    def give_random_start_velocities(self):
        """Every robot starts with a small velocity in a random direction.
        The random generator uses a fixed seed, so every run is the same."""
        for robot in self.robots:
            angle = self.random_generator.uniform(-math.pi, math.pi)
            robot.command_vx = self.initial_speed * math.cos(angle)
            robot.command_vy = self.initial_speed * math.sin(angle)
            robot.heading = angle
        self.get_logger().info('All robots found. Giving random start velocities (seed '
                               + str(self.random_seed) + ').')

    # Output: velocity commands and plotting topics
    def send_velocity(self, robot):
        """Stage expects the velocity in the robot's own frame, so rotate the
        world velocity by -yaw. We never send a rotation (angular.z = 0)."""
        world_vx = robot.command_vx
        world_vy = robot.command_vy

        message = Twist()
        message.linear.x = math.cos(robot.yaw) * world_vx + math.sin(robot.yaw) * world_vy
        message.linear.y = -math.sin(robot.yaw) * world_vx + math.cos(robot.yaw) * world_vy
        message.angular.z = 0.0
        self.velocity_publishers[robot.robot_id].publish(message)

    def publish_accelerations(self, robot_id, result):
        now = self.get_clock().now().to_msg()
        self.publish_vector(self.separation_publishers[robot_id], now,
                            result['separation_x'], result['separation_y'])
        self.publish_vector(self.alignment_publishers[robot_id], now,
                            result['alignment_x'], result['alignment_y'])
        self.publish_vector(self.cohesion_publishers[robot_id], now,
                            result['cohesion_x'], result['cohesion_y'])
        self.publish_vector(self.obstacle_publishers[robot_id], now,
                            result['obstacle_x'], result['obstacle_y'])
        self.publish_vector(self.total_publishers[robot_id], now,
                            result['total_x'], result['total_y'])

    def publish_vector(self, publisher, stamp, x, y):
        message = Vector3Stamped()
        message.header.stamp = stamp
        # CHANGED: the map frame of hero_sim and of the real robots is 'world', not 'map'
        message.header.frame_id = 'world'
        message.vector.x = x
        message.vector.y = y
        message.vector.z = 0.0
        publisher.publish(message)

    def stop_all_robots(self):
        for robot in self.robots:
            self.velocity_publishers[robot.robot_id].publish(Twist())


def main():
    # CHANGED: with the default settings, ROS 2 Humble shuts down right after Ctrl+C,
    # so stop_all_robots() below could not send anything any more. hero_sim keeps the
    # last velocity until a new one arrives, so the robots would drive on forever (and
    # the real robots for 2 more seconds). With this option Ctrl+C only raises
    # KeyboardInterrupt, and we can still send the stop command.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = FlockingNode()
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
    # Stop the robots before quitting (if ROS is still running)
    try:
        if rclpy.ok():
            node.stop_all_robots()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    except KeyboardInterrupt:
        pass   # a second Ctrl+C while shutting down


if __name__ == '__main__':
    main()
