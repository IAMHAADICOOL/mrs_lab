# Assignment 3: the controller of one robot during a mission.
#
# CHANGED, copied from assignment 2 (a2_formation/formation_node.py). The changes:
#   - whom this robot hears, and the offsets, do not come from the experiment file. They come from
#     the bidder of this robot (FormationCommand), and change with every task (tip 3)
#   - the virtual robot is not a node with a topic. Several tasks are done at the same time and each
#     one needs its own virtual robot, so its position is also in the FormationCommand
#   - no Crazyflie leader
#   - without a task the robot stands still, only the separation works
# The formulas (consensus_rule and separation_rule) are the same functions as in assignment 2.

from consensus_auction.a2_formation.consensus import consensus_rule, separation_rule
from consensus_auction.common.base_robot_node import BaseRobotNode, run_node
from consensus_auction.common.robot_state import RobotState, limit_vector
from consensus_auction_msgs.msg import FormationCommand


class ControllerNode(BaseRobotNode):

    def __init__(self):
        super().__init__('controller')

        # Everybody who can be heard: the herovers (from BaseRobotNode), and the virtual robot
        self.virtual = RobotState('virtual')
        self.everybody = dict(self.robots)
        self.everybody['virtual'] = self.virtual

        # Hear nobody until the first command arrives
        self.has_task = False
        self.heard_names = []
        self.adjacency_row = {}
        self.offsets = {}
        self.forget_everybody()

        self.create_subscription(FormationCommand, '/' + self.my_name + '/formation_command',
                                 self.command_callback, 10)

    def forget_everybody(self):
        """All a_ij = 0 and all offsets = (0, 0)"""
        self.heard_names = []
        for name in self.everybody:
            self.adjacency_row[name] = 0
            self.offsets[name] = (0.0, 0.0)

    def command_callback(self, command):
        """Writes row i of the adjacency matrix and the offsets again."""
        self.forget_everybody()
        self.has_task = command.active
        if not self.has_task:
            return
        self.virtual.x = command.virtual_x
        self.virtual.y = command.virtual_y
        self.offsets[self.my_name] = (command.offset_x, command.offset_y)
        self.heard_names.append('virtual')
        for k in range(len(command.hears)):
            name = command.hears[k]
            self.heard_names.append(name)
            self.offsets[name] = (command.hears_offset_x[k], command.hears_offset_y[k])
        for name in self.heard_names:
            self.adjacency_row[name] = 1

    def get_heard_names(self):
        return self.heard_names

    def compute_velocity(self):
        gain = self.settings['consensus_gain']
        max_speed = self.settings['max_speed']

        # Without a task all a_ij are 0, so this is (0, 0)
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
    run_node(ControllerNode)


if __name__ == '__main__':
    main()
