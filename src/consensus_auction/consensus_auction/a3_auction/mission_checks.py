# Small questions about the state of the mission. They are answered with the last TaskStatus
# message of every robot (statuses: name of the robot -> message, or None).
#
# The bidders use them when the robots inform each other (tip 10a), and the auctioneer uses the
# same functions when it gives the permission to start (tip 10b).


def has_finished(statuses, robot, task_id):
    """True if this robot has finished its part of this task."""
    status = statuses[robot]
    if status is None:
        return False
    is_finished = task_id in status.finished_tasks
    return is_finished


def are_all_finished(statuses, predecessors):
    """predecessors: a list of (task, robot). True if every robot has finished its task."""
    for task_id, robot in predecessors:
        if not has_finished(statuses, robot, task_id):
            return False
    return True


def is_at_task(statuses, robot, task_id):
    """True if this robot has arrived at its place for this task: it waits there, or it works."""
    status = statuses[robot]
    if status is None or status.task_id != task_id:
        return False
    has_arrived = status.state in ['READY', 'WORKING']
    return has_arrived


def are_all_at_task(statuses, robots, task_id):
    for robot in robots:
        if not is_at_task(statuses, robot, task_id):
            return False
    return True
