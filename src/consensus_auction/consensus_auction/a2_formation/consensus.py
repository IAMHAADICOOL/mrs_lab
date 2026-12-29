# Assignment 2: the consensus protocol for formations, and the separation rule.

from consensus_auction.common.robot_state import vector_length


# CHANGED, copied from assignment 1 (a1_rendezvous/consensus.py). The change:
#   - it uses the offsets xi, so the robots agree on a formation and not on one point
def consensus_rule(my_robot, robots, adjacency_row, offsets):
    """The consensus protocol, formula (1) of the lab sheet:

        dx_i/dt = sum over j of  a_ij * [(x_j - x_i) - (xi_j - xi_i)]

    robots         everybody who can be heard: the herovers, the virtual robot, the leader
    adjacency_row  row i of the adjacency matrix: name -> a_ij (0 or 1)
    offsets        the place in the formation: name -> (xi_x, xi_y). The virtual robot and the
                   leader are in the centre of the formation, so their offset is (0, 0)
    """
    my_offset_x, my_offset_y = offsets[my_robot.name]
    sum_x = 0.0
    sum_y = 0.0
    for name in robots:
        a_ij = adjacency_row[name]
        offset_x, offset_y = offsets[name]
        # Where robot j is now, and where it should be, seen from robot i
        actual_x = robots[name].x - my_robot.x
        actual_y = robots[name].y - my_robot.y
        wanted_x = offset_x - my_offset_x
        wanted_y = offset_y - my_offset_y
        sum_x = sum_x + a_ij * (actual_x - wanted_x)
        sum_y = sum_y + a_ij * (actual_y - wanted_y)
    return sum_x, sum_y


# CHANGED, copied from assignment 1 (a1_rendezvous/consensus.py). The change:
#   - a part of the push goes sideways (lecture 4, slide 11). In a formation every robot
#     drives to its own place, so two robots can meet head-on. With the push of assignment 1
#     they would block each other. Now both turn to their own side and drive around each other
def separation_rule(my_robot, robots, weight_separation, separation_radius, sideways):
    """Separation: push away from robots that are too close.

        push  = w * (1 / d^2 - 1 / radius^2)
        v_sep = - push * (direction to j)  -  sideways * push * (direction to j, turned by 90 degrees)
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
        away_x = -push * dx / distance
        away_y = -push * dy / distance
        # Turned by 90 degrees counterclockwise: (x, y) -> (-y, x)
        velocity_x = velocity_x + away_x - sideways * away_y
        velocity_y = velocity_y + away_y + sideways * away_x
    return velocity_x, velocity_y
