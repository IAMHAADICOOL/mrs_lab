# How the auctioneer decides who wins. No ROS in here, only the rules.

import itertools

from consensus_auction.a2_formation.formations import make_places
from consensus_auction.common.robot_state import vector_length


def get_sorting_key(bid):
    """Bids are sorted by the makespan. If it is equal, by the length of the way, then by the name."""
    key = (round(bid.makespan, 3), round(bid.travel_distance, 3), bid.robot)
    return key


def choose_winners(bids, tasks):
    """Selects the task that is sold in this round, and the winning bids.

    A task for n robots gets its n best bids. All n robots must start together, so the slowest of
    them decides. Its makespan is the changed bid of the whole group. For an SR task n is 1,
    so this is simply the best bid.

    Returns None, [] if no task has enough bids."""
    best_task = None
    best_bids = []
    for task in tasks:
        task_bids = []
        for bid in bids:
            if bid.task_id == task.task_id:
                task_bids.append(bid)
        if len(task_bids) < task.robots_needed:
            continue
        task_bids.sort(key=get_sorting_key)
        group = task_bids[:task.robots_needed]
        slowest = group[-1]
        if best_task is None or get_sorting_key(slowest) < get_sorting_key(best_bids[-1]):
            best_task = task
            best_bids = group
    return best_task, best_bids


def give_places(task, winning_bids):
    """Who stands where in the formation. Tries all possibilities, and takes the one where the
    robots drive the shortest way together. Returns a list of offsets, same order as the bids."""
    if task.robots_needed == 1:
        return [(0.0, 0.0)]

    # Why make_places and not get_offsets of assignment 2? get_offsets does not fit here, because
    #   - it reads one formation for the whole run, but here every MR task has its own shape
    #   - it gives a place to all robots, but here only the winners take part
    #   - it always gives the first place to the first robot, but here we look for the shortest way
    # make_places only returns the places of the shape, without names.
    # Example T7: R1 left and R2 right is 2.97 m together, R1 right and R2 left is 2.93 m. So R1
    # gets the right place
    places = make_places(task.formation, task.robots_needed, task.formation_size)
    best_order = None
    best_distance = 0.0
    for order in itertools.permutations(places):
        distance = 0.0
        for k in range(len(winning_bids)):
            place_x = task.x + order[k][0]
            place_y = task.y + order[k][1]
            distance = distance + vector_length(place_x - winning_bids[k].from_x, place_y - winning_bids[k].from_y)
        if best_order is None or distance < best_distance - 0.001:
            best_order = order
            best_distance = distance
    # A list with one (x, y) offset for each winner. Example T7, a line with 2 robots at (2.0, 3.5):
    #   [(0.4, 0.0), (-0.4, 0.0)]
    # The offsets have no names. They are in the same order as the winning bids:
    #   position 0   herover_1   offset ( 0.4, 0.0)   its place is (2.4, 3.5)
    #   position 1   herover_2   offset (-0.4, 0.0)   its place is (1.6, 3.5)
    return list(best_order)
