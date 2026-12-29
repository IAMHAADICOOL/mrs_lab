# The state of one robot, and small vector functions.
# RobotState, vector_length and limit_vector are copied from Lab 3 (reynolds_rules.py)
# and changed where a comment says so.

import math


class RobotState:
    """Everything we know about one robot."""

    # CHANGED: the robot has a name (herover_1) instead of a number, and the field of view
    # (heading) and the measured velocity are gone, because consensus does not need them
    def __init__(self, name):
        self.name = name

        # Position in the world (metres), read from /herover_X/odom
        self.x = 0.0
        self.y = 0.0

        # Orientation of the robot in the world (radians)
        self.yaw = 0.0

        # The velocity we command to this robot (world frame, metres per second)
        self.command_vx = 0.0
        self.command_vy = 0.0

        # True once we have received at least one position
        self.has_position = False


def vector_length(x, y):
    """Length of the vector (x, y)."""
    length = math.sqrt(x * x + y * y)
    return length


def limit_vector(x, y, max_length):
    """If the vector is longer than max_length, shrink it to max_length.
    The direction stays the same."""
    length = vector_length(x, y)
    if length > max_length and length > 0.0:
        scale = max_length / length
        x = x * scale
        y = y * scale
    return x, y


def yaw_from_quaternion(q):
    """Turn the quaternion into a yaw angle (rotation around z)."""
    sine = 2.0 * (q.w * q.z + q.x * q.y)
    cosine = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
    yaw = math.atan2(sine, cosine)
    return yaw
