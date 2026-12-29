# The schedule of one robot: a simple list of tasks with their times (tip 7).
#
#   travel_start    arrival        start         end
#        |------------|-------------|-------------|
#           driving       waiting       working
#
# All times are in seconds after the start of the mission.

from consensus_auction.common.robot_state import vector_length


class ScheduledTask:
    """One task in the schedule of one robot."""

    def __init__(self, task):
        self.task = task                       # the Task message
        # MR task: all robots of the group start together at this time. It comes with the award
        self.group_start = 0.0

        # Where this robot stands while it works. For an MR task the award changes it.
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.teammates = {}                    # MR: name -> (offset x, offset y)

        # The robot has to wait for these: a list of (task, robot)
        self.predecessors = []

        self.travel_start = 0.0
        self.arrival = 0.0
        self.start = 0.0
        self.end = 0.0


class StartPoint:
    """Where the robot is, and when, after the locked part of its schedule."""

    def __init__(self, x, y, time):
        self.x = x
        self.y = y
        self.time = time


def calculate_times(scheduled_tasks, start_point, speed, early_travel):
    """Writes the four times into every task of the list. The robot does the tasks in this order.
        travel_start   it starts to drive to the task
        arrival        it arrives there
        start          it starts to work
        end            it is finished
    Returns the end of the last task, and the length of the whole way in metres."""
    x = start_point.x
    y = start_point.y
    time = start_point.time
    total_distance = 0.0
    for scheduled in scheduled_tasks:
        task = scheduled.task
        # The location of an MR task is the centre of the formation, as in the lab sheet
        distance = vector_length(task.x - x, task.y - y)
        total_distance = total_distance + distance

        scheduled.travel_start = time
        if not early_travel:
            # Two things must be true before the robot may drive, so take the later one:
            #   time                  the robot has finished its previous task
            #   task.earliest_start   all predecessors of the new task are finished
            # Example: R1 finishes T4 at 25.0 s, but the predecessors of T7 are finished at 45.3 s.
            # So it waits at T4 and starts to drive at max(25.0, 45.3) = 45.3 s.
            # With early travel this is skipped: it drives at 25.0 s and waits at T7
            scheduled.travel_start = max(time, task.earliest_start)
        scheduled.arrival = scheduled.travel_start + distance / speed
        # The work starts when the robot is there AND all predecessors are finished AND, for an MR
        # task, the group is complete
        scheduled.start = max(scheduled.arrival, task.earliest_start, scheduled.group_start)
        scheduled.end = scheduled.start + task.duration

        # The next task starts here
        x = task.x + scheduled.offset_x
        y = task.y + scheduled.offset_y
        time = scheduled.end
    return time, total_distance


def insert_at(scheduled_tasks, position, new_task):
    """Returns a new list with the new task at this position. The old list does not change."""
    new_list = list(scheduled_tasks)
    new_list.insert(position, new_task)
    return new_list


def find_best_position(scheduled_tasks, new_task, start_point, speed, settings):
    """Tries the new task at every position between the other tasks: first, second, ..., last.
    Returns the position with the smallest makespan, this makespan, and the length of the way.

    settings['insertion']: best = try all positions, append = only at the end"""
    if settings['insertion'] == 'append':
        positions = [len(scheduled_tasks)]
    else:
        positions = range(len(scheduled_tasks) + 1)

    best_position = None
    best_makespan = 0.0
    best_distance = 0.0
    for position in positions:
        tried_list = insert_at(scheduled_tasks, position, new_task)
        makespan, distance = calculate_times(tried_list, start_point, speed, settings['early_travel'])
        if best_position is None or is_better(makespan, distance, best_makespan, best_distance):
            best_position = position
            best_makespan = makespan
            best_distance = distance
    return best_position, best_makespan, best_distance


def is_better(makespan, distance, other_makespan, other_distance):
    """The smaller makespan wins. If they are equal (less than 1 ms apart), the shorter way wins."""
    # Why 0.001? Computers make tiny rounding errors (0.1 + 0.2 = 0.30000000000000004), so two equal
    # makespans can look different. Only a difference of more than 1 ms counts
    if makespan < other_makespan - 0.001:
        return True
    if makespan > other_makespan + 0.001:
        return False
    is_shorter = distance < other_distance - 0.001
    return is_shorter
