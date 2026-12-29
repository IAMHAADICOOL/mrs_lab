# Assignment 2: formation control. One node for one robot.
#
# Every control step:
#   1. consensus velocity with the offsets, from everybody this robot hears:
#      other herovers, the virtual robot or the Crazyflie leader
#   2. separation velocity, from all herovers that are close
#   3. add them and limit the speed
#
# The resting rule of assignment 1 is not needed here. In a rendezvous all robots want the same
# point. In a formation every robot has its own place, so it stops when it is there.

from geometry_msgs.msg import PoseStamped

from consensus_auction.a2_formation.consensus import consensus_rule, separation_rule
from consensus_auction.a2_formation.formations import find_smallest_spacing, get_offsets
from consensus_auction.common.base_robot_node import BaseRobotNode, run_node
from consensus_auction.common.robot_state import RobotState, limit_vector


class FormationNode(BaseRobotNode):

    def __init__(self):
        super().__init__('formation_node')
        self.offsets = get_offsets(self.experiment)

        # Everybody who can be heard: the herovers (from BaseRobotNode), and these two
        self.virtual = RobotState('virtual')
        self.leader = RobotState('leader')
        self.everybody = dict(self.robots)
        self.everybody['virtual'] = self.virtual
        self.everybody['leader'] = self.leader
        self.create_subscription(PoseStamped, '/virtual_robot/pose', self.virtual_callback, 10)
        self.create_subscription(PoseStamped, '/cf_1/pose', self.leader_callback, 10)

        # Row i of the adjacency matrix: a_ij = 1 if this robot hears j
        self.heard_names = self.experiment['robots'][self.my_name].get('hears', [])
        self.adjacency_row = {}
        for name in self.everybody:
            if name in self.heard_names:
                self.adjacency_row[name] = 1
            else:
                self.adjacency_row[name] = 0
        self.get_logger().info(self.my_name + ' hears ' + str(self.heard_names)
                               + ', offset (%.2f, %.2f)' % self.offsets[self.my_name])
        self.check_spacing()

    def check_spacing(self):
        """If two places are too close, the separation pushes the robots out of the formation."""
        spacing = find_smallest_spacing(list(self.robots), self.offsets)
        if spacing < self.settings['separation_radius']:
            self.get_logger().warning('two places in the formation are only %.2f m apart, the '
                                      'separation will deform it. Make it bigger.' % spacing)

    def virtual_callback(self, message):
        self.save_virtual_or_leader_position(self.virtual, message)

    def leader_callback(self, message):
        self.save_virtual_or_leader_position(self.leader, message)

    def save_virtual_or_leader_position(self, robot, message):
        """The positions of the herovers are saved in BaseRobotNode (odom_callback). The virtual robot
        and the Crazyflie send another message type, PoseStamped, so they need their own function."""
        robot.x = message.pose.position.x
        robot.y = message.pose.position.y
        robot.has_position = True

    def get_heard_names(self):
        return self.heard_names

    def compute_velocity(self):
        # Stand still until the virtual robot or the leader is there, if this robot hears it
        for name in self.heard_names:
            if not self.everybody[name].has_position:
                self.get_logger().info('waiting for the position of ' + name, throttle_duration_sec=5.0)
                return 0.0, 0.0

        gain = self.settings['consensus_gain']
        max_speed = self.settings['max_speed']

        consensus_x, consensus_y = consensus_rule(self.me, self.everybody, self.adjacency_row, self.offsets)
        consensus_x = gain * consensus_x
        consensus_y = gain * consensus_y
        # Limit the consensus alone first, so that it can never be stronger than the separation
        consensus_x, consensus_y = limit_vector(consensus_x, consensus_y, max_speed)

        separation_x, separation_y = separation_rule(
            self.me, self.robots, self.settings['weight_separation'], self.settings['separation_radius'],
            self.settings['separation_sideways'])

        velocity_x = consensus_x + separation_x
        velocity_y = consensus_y + separation_y
        velocity_x, velocity_y = limit_vector(velocity_x, velocity_y, max_speed)
        return velocity_x, velocity_y


def main():
    run_node(FormationNode)


if __name__ == '__main__':
    main()
