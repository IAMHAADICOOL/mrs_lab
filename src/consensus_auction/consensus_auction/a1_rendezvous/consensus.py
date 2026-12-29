# Assignment 1: the consensus protocol for a rendezvous, and the separation rule.

from consensus_auction.common.robot_state import vector_length


def consensus_rule(my_robot, robots, adjacency_row):
    """The consensus protocol, formula (1) of the lab sheet with all offsets xi = 0:

        dx_i/dt = sum over j of  a_ij * (x_j - x_i)

    adjacency_row is row i of the adjacency matrix: robot name -> a_ij (0 or 1).
    """
    sum_x = 0.0
    sum_y = 0.0
    for name in robots:
        a_ij = adjacency_row[name]
        sum_x = sum_x + a_ij * (robots[name].x - my_robot.x)
        sum_y = sum_y + a_ij * (robots[name].y - my_robot.y)
    return sum_x, sum_y


# CHANGED, copied from Lab 3 (reynolds_rules.py). The changes:
#   - it returns a velocity, not an acceleration, because consensus gives a velocity too
#   - it finds the close robots itself: all robots inside separation_radius
#   - the push is exactly 0 at separation_radius and grows from there. In Lab 3 it started
#     with a jump, and here the robots would shake at the edge of the circle
#   - it is not divided by the number of neighbours, so two close robots push twice as much
def separation_rule(my_robot, robots, weight_separation, separation_radius):
    """Separation: push away from robots that are too close.

        v_sep = - w * sum( direction to j * (1 / d^2 - 1 / radius^2) )
    """
    velocity_x = 0.0
    velocity_y = 0.0
    for other_robot in robots.values():
        if other_robot.name == my_robot.name:
            continue
        # (x_j - x_i): vector pointing from this robot to the other robot
        dx = other_robot.x - my_robot.x
        dy = other_robot.y - my_robot.y
        distance = vector_length(dx, dy)
        if distance > separation_radius:
            continue
        # Never divide by zero if two robots are exactly on top of each other
        if distance < 0.01:
            distance = 0.01

        push = weight_separation * (1.0 / distance ** 2 - 1.0 / separation_radius ** 2)
        # The minus sign turns "towards the robot" into "away from the robot"
        velocity_x = velocity_x - push * dx / distance
        velocity_y = velocity_y - push * dy / distance
    return velocity_x, velocity_y
