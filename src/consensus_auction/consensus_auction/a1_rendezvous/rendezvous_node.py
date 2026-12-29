# Assignment 1: rendezvous. One node for one robot.
#
# Every control step:
#   1. consensus velocity, from the robots this robot hears
#   2. separation velocity, from all robots that are close
#   3. add them, limit the speed
#   4. rest if the robot has met the others

from consensus_auction.a1_rendezvous.consensus import consensus_rule, separation_rule
from consensus_auction.common.base_robot_node import BaseRobotNode, run_node
from consensus_auction.common.robot_state import limit_vector, vector_length


class RendezvousNode(BaseRobotNode):

    def __init__(self):
        super().__init__('rendezvous_node')
        self.is_resting = False

        # Row i of the adjacency matrix: a_ij = 1 if this robot hears robot j
        self.heard_names = self.experiment['robots'][self.my_name].get('hears', [])
        self.adjacency_row = {}
        for name in self.robots:
            if name in self.heard_names:
                self.adjacency_row[name] = 1
            else:
                self.adjacency_row[name] = 0
        self.get_logger().info(self.my_name + ' hears ' + str(self.heard_names))

    def get_heard_names(self):
        return self.heard_names

    def compute_velocity(self):
        gain = self.settings['consensus_gain']
        max_speed = self.settings['max_speed']

        consensus_x, consensus_y = consensus_rule(self.me, self.robots, self.adjacency_row)
        consensus_x = gain * consensus_x
        consensus_y = gain * consensus_y
        # Limit the consensus alone first, so that it can never be stronger than the separation
        consensus_x, consensus_y = limit_vector(consensus_x, consensus_y, max_speed)

        separation_x, separation_y = separation_rule(
            self.me, self.robots, self.settings['weight_separation'], self.settings['separation_radius'])

        velocity_x = consensus_x + separation_x
        velocity_y = consensus_y + separation_y
        velocity_x, velocity_y = limit_vector(velocity_x, velocity_y, max_speed)

        # The separation is only different from zero when another robot is close
        somebody_is_close = vector_length(separation_x, separation_y) > 0.0
        speed = vector_length(velocity_x, velocity_y)
        self.is_resting = self.check_rest(speed, somebody_is_close)
        if self.is_resting:
            velocity_x = 0.0
            velocity_y = 0.0
        return velocity_x, velocity_y

    def check_rest(self, speed, somebody_is_close):
        """Decides if the robot should stand still. speed is the speed the robot wants
        (consensus + separation), it is also calculated while the robot rests.

        There are two limits, so that small changes of the speed do not make the robot
        stop and go many times per second. Between the limits it continues what it was doing."""
        rest_speed = self.settings['rest_speed']
        if self.is_resting:
            # Case 1, the robot rests: it starts again when it wants to drive clearly faster
            resting = speed < 1.5 * rest_speed
        else:
            # Case 2, the robot drives: it stops when it is slow AND another robot is close.
            # A slow robot that is alone has not arrived yet, so it keeps driving.
            resting = somebody_is_close and speed < rest_speed
        return resting


def main():
    run_node(RendezvousNode)


if __name__ == '__main__':
    main()
