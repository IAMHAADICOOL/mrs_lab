# The auctioneer: there is only one. It sells the tasks layer by layer (sIA auction).
#
#   phase 'connecting'   wait until all bidders are there
#   phase 'auction'      offer tasks -> collect one bid of every bidder -> tell who won -> offer again
#                        no task left in this layer -> lock it -> collect the schedules -> next layer
#   phase 'mission'      all tasks are sold, the robots drive. The auctioneer only watches. With
#                        start_permission: auctioneer it also says when a task may start (tip 10b)
#   phase 'finished'     stop the program, and with it the whole launch file
#
# It never sees how a bidder makes its bid. It only compares the makespans.

import signal

from rclpy.node import Node
from std_msgs.msg import Empty, String

from consensus_auction.a2_formation.formations import find_smallest_spacing, make_places
from consensus_auction.a3_auction.mission_checks import are_all_at_task, are_all_finished
from consensus_auction.a3_auction.task_graph import build_task_graph, check_tasks, make_task_sets, read_tasks, remove_tasks
from consensus_auction.a3_auction.winners import choose_winners, give_places
from consensus_auction.common.base_robot_node import run_node
from consensus_auction.common.config import get_herover_names, load_experiment
from consensus_auction_msgs.msg import Award, Bid, Schedule, TaskList, TaskStatus


class AuctioneerNode(Node):

    def __init__(self):
        super().__init__('auctioneer')
        experiment_file = self.declare_parameter('experiment', '').value
        use_sim = self.declare_parameter('use_sim', False).value
        self.experiment = load_experiment(experiment_file, use_sim)
        self.robot_names = get_herover_names(self.experiment)

        # All tasks, and the graph of the tasks that are not planned yet
        self.tasks = read_tasks(self.experiment)
        self.graph = build_task_graph(self.tasks)
        check_tasks(self.tasks, self.graph, len(self.robot_names))
        self.check_formation_sizes()

        self.phase = 'connecting'
        self.statuses = {}          # name of the robot -> its last TaskStatus
        for name in self.robot_names:
            self.statuses[name] = None

        # The current layer
        self.layer = 0
        self.unsold_tasks = []      # names of the tasks that nobody has won yet
        self.sold_tasks = []        # names of the tasks that are sold in this layer
        self.busy_robots = []       # robots that may not bid any more in this layer
        self.layer_has_mr_task = False
        self.schedules = {}         # name of the robot -> its locked schedule of this layer

        # The current round. In every round one task is sold
        self.auction_round = 0
        self.number_of_awards = 0
        # CHANGED A4: new variable, the time when the last offer was sent. None = no offer yet.
        # report_missing_answers needs it to know how long we are already waiting for the bids
        self.offer_time = None
        self.offered_tasks = []
        self.round_bidders = []
        self.bids = {}              # name of the robot -> its bid

        # The result
        self.task_robots = {}       # name of the task -> names of the robots that won it
        self.planned_start = {}     # name of the task -> time (s)
        self.planned_end = {}
        self.finish_time = None

        self.task_list_publisher = self.create_publisher(TaskList, '/auction/task_list', 10)
        self.award_publisher = self.create_publisher(Award, '/auction/award', 10)
        self.start_publisher = self.create_publisher(Empty, '/mission/start', 10)
        self.permission_publisher = self.create_publisher(String, '/mission/permission', 10)
        self.create_subscription(Bid, '/auction/bid', self.bid_callback, 10)
        self.create_subscription(Schedule, '/auction/schedule', self.schedule_callback, 10)
        self.create_subscription(TaskStatus, '/mission/status', self.status_callback, 50)
        self.create_timer(0.1, self.step)

    def check_formation_sizes(self):
        separation_radius = self.experiment['controller']['separation_radius']
        for task in self.tasks.values():
            if task.robots_needed == 1:
                continue
            places = make_places(task.formation, task.robots_needed, task.formation_size)
            numbered_places = dict(enumerate(places))
            spacing = find_smallest_spacing(list(numbered_places), numbered_places)
            if spacing < separation_radius:
                self.get_logger().warning(task.task_id + ': two places are only %.2f m apart, the separation '
                                          'will deform the formation. Make its size bigger.' % spacing)

    def step(self):
        """Called 10 times per second."""
        if self.phase == 'connecting':
            if self.is_everybody_connected():
                self.get_logger().info('all bidders are here, the auction starts')
                self.phase = 'auction'
                self.start_layer()
        elif self.phase == 'auction':
            self.report_missing_answers()
        elif self.phase == 'mission':
            self.watch_mission()
        elif self.phase == 'finished':
            self.stop_program()

    def is_everybody_connected(self):
        """A bidder sends its first status when it knows its position and is connected to us."""
        for name in self.robot_names:
            if self.statuses[name] is None:
                self.get_logger().info('waiting for the bidder of ' + name, throttle_duration_sec=5.0)
                return False
        number_of_robots = len(self.robot_names)
        for publisher in [self.task_list_publisher, self.award_publisher, self.start_publisher]:
            if publisher.get_subscription_count() < number_of_robots:
                return False
        return True

    # ------------------------------------------------------------------ one layer of the auction

    def start_layer(self):
        """Makes the sets T_F, T_L, T_H from the tasks that are left, and starts to sell T_F."""
        if self.graph.number_of_nodes() == 0:
            self.finish_auction()
            return

        free_tasks, next_tasks, hidden_tasks = make_task_sets(self.graph)
        self.layer = self.layer + 1
        self.get_logger().info('--- layer %d ---   T_F = %s   T_L = %s   T_H = %s'
                               % (self.layer, free_tasks, next_tasks, hidden_tasks))
        self.unsold_tasks = free_tasks
        self.sold_tasks = []
        self.busy_robots = []
        self.schedules = {}
        self.layer_has_mr_task = False
        for task_id in free_tasks:
            task = self.tasks[task_id]
            if task.robots_needed > 1:
                self.layer_has_mr_task = True
            # Its predecessors are in older layers, so we already know when they are finished
            task.earliest_start = 0.0
            for predecessor in task.predecessors:
                task.earliest_start = max(task.earliest_start, self.planned_end[predecessor])
        self.start_round()

    def start_round(self):
        """Offers all tasks of this layer that are not sold yet."""
        bidders = []
        for name in self.robot_names:
            if name not in self.busy_robots:
                bidders.append(name)

        tasks = []
        for task_id in self.unsold_tasks:
            # An MR task cannot be sold if there are not enough bidders left
            if self.tasks[task_id].robots_needed <= len(bidders):
                tasks.append(self.tasks[task_id])

        if len(tasks) > 0:
            self.offer(tasks, bidders)
        else:
            # Everything is sold. Or all robots already have a task of this layer: then the
            # tasks that are left stay in the graph, and are sold in the next layer
            self.lock_layer()

    def offer(self, tasks, bidders):
        if len(tasks) > 0:
            self.auction_round = self.auction_round + 1
        # CHANGED A4: remember when this offer is sent. Every new offer saves a new time, so
        # the 2 seconds in report_missing_answers start again in every round
        self.offer_time = self.get_clock().now()
        self.offered_tasks = tasks
        self.round_bidders = bidders
        self.bids = {}
        # offer starts a new round, and the bids of the old 
        # round don't count any more. So the auctioneer begins 
        # with an empty dictionary and collects new bids.
        message = TaskList()
        message.auction_round = self.auction_round
        message.layer = self.layer
        message.awards_before = self.number_of_awards
        message.bidders = bidders
        message.tasks = tasks
        self.task_list_publisher.publish(message)

    def bid_callback(self, bid):
        if bid.auction_round != self.auction_round:
            return
        # very rarely this may happen
        self.bids[bid.robot] = bid
        if len(self.bids) == len(self.round_bidders):
            self.sell_one_task()

    def sell_one_task(self):
        """All bids of this round are here."""
        task, winning_bids = choose_winners(list(self.bids.values()), self.offered_tasks)
        if task is None:
            # No task got enough bids. This is only possible if all bids are for MR tasks: an SR
            # task needs one bid, so with a single bid it could already be sold. But an MR task
            # needs 2 or more, and every robot sends only one bid, so the bids can be split.
            # Example: TA and TB need 3 robots each, and there are 4 robots:
            #   herover_1 -> TA, herover_2 -> TA, herover_3 -> TB, herover_4 -> TB
            # Both have 2 bids, but need 3. The same offer again would only bring the same bids
            # again, for ever. So we offer the first MR task (TA) alone. Now all 4 robots can only
            # bid on TA, and the best 3 win. Then only one robot is free, so TB moves to the
            # next layer (see start_round)
            task = self.find_first_mr_task()
            self.get_logger().info('not enough bids for an MR task, ' + task.task_id + ' is offered alone')
            # A new round with the same robots. offer also deletes the old bids
            self.offer([task], self.round_bidders)
            # Nothing was sold in this round, so the award below must not be published
            return

        self.publish_award(task, winning_bids)
        self.unsold_tasks.remove(task.task_id)
        self.sold_tasks.append(task.task_id)
        if self.layer_has_mr_task:
            # Only one task per robot in this layer. A second one could be inserted before the
            # MR task, and then the robots would not start together any more
            for bid in winning_bids:
                self.busy_robots.append(bid.robot)
        self.start_round()

    def find_first_mr_task(self):
        for task in self.offered_tasks:
            if task.robots_needed > 1:
                return task

    def publish_award(self, task, winning_bids):
        offsets = give_places(task, winning_bids)
        # The changed bid: the group is as slow as its slowest robot. For an SR task this is
        # simply the bid of the winner
        makespan = winning_bids[-1].makespan

        award = Award()
        award.auction_round = self.auction_round
        award.task = task
        award.makespan = makespan
        award.start_time = -1.0
        # Because a single-robot task has no common start time, 
        # and -1 means "not used". A real time can never be 
        # negative, so nobody can confuse it with a real start 
        # time. It is the same idea as latest_finish = -1.0 in 
        # the task.
        if task.robots_needed > 1:
            award.start_time = makespan - task.duration
        for k in range(len(winning_bids)):
            award.winners.append(winning_bids[k].robot)
            award.offsets_x.append(offsets[k][0])
            award.offsets_y.append(offsets[k][1])
        self.task_robots[task.task_id] = list(award.winners)
        for predecessor, robot in self.get_predecessors(task.task_id):
            award.predecessor_tasks.append(predecessor)
            award.predecessor_robots.append(robot)
        self.award_publisher.publish(award)
        self.number_of_awards = self.number_of_awards + 1

        bid_texts = []
        for name in self.round_bidders:
            bid_texts.append('%s: %s %.1f s' % (name, self.bids[name].task_id, self.bids[name].makespan))
        self.get_logger().info('round %d   bids: %s   ->   %s goes to %s (makespan %.1f s)' % (
            self.auction_round, ', '.join(bid_texts), task.task_id, ' + '.join(award.winners), makespan))

    def get_predecessors(self, task_id):
        """A list of (task, robot): everything that must be finished before this task starts."""
        predecessors = []
        for predecessor in self.tasks[task_id].predecessors:
            for robot in self.task_robots[predecessor]:
                predecessors.append((predecessor, robot))
        return predecessors

    def lock_layer(self):
        """An offer without tasks means: this layer is sold, lock your schedule and send it."""
        self.schedules = {}
        self.offer([], self.robot_names)

    def schedule_callback(self, schedule):
        self.schedules[schedule.robot] = schedule
        for k in range(len(schedule.task_ids)):
            task_id = schedule.task_ids[k]
            self.planned_start[task_id] = schedule.start[k]
            self.planned_end[task_id] = schedule.end[k]
        if len(self.schedules) == len(self.robot_names):
            self.graph = remove_tasks(self.graph, self.sold_tasks)
            self.start_layer()

    def report_missing_answers(self):
        """The rounds need only milliseconds. If we wait longer than 2 seconds, a bidder has stopped."""
        # CHANGED A4: the next three lines are new. The message comes only after 2 seconds.
        # Why: this function is called 10 times per second. Sometimes that is exactly in the few
        # milliseconds between the offer and the last bid. Example:
        #   0 ms   the offer is sent
        #   2 ms   this function is called, the bid of herover_1 is not here yet -> message
        #   5 ms   the bid of herover_1 arrives, so nothing was wrong
        # now - offer_time is how long we are waiting. ROS gives it in nanoseconds, and divided
        # by 1000000000 it is in seconds. Less than 2 seconds is normal: return, print nothing.
        # After 2 seconds a bidder has really stopped. We only report it, and keep waiting
        waiting_time = (self.get_clock().now() - self.offer_time).nanoseconds / 1000000000.0
        if waiting_time < 2.0:
            return
        for name in self.round_bidders:
            if name not in self.bids and name not in self.schedules:
                self.get_logger().info('waiting for an answer of ' + name, throttle_duration_sec=5.0)

    # ------------------------------------------------------------------ after the auction

    def finish_auction(self):
        self.get_logger().info('--- all tasks are sold ---')
        for task_id in sorted(self.planned_start, key=self.planned_start.get):
            self.get_logger().info('plan: %s  %.1f s to %.1f s  %s' % (
                task_id, self.planned_start[task_id], self.planned_end[task_id],
                ' + '.join(self.task_robots[task_id])))
        self.get_logger().info('planned makespan of the mission: %.1f s' % max(self.planned_end.values()))

        if self.experiment['mission']['drive']:
            self.phase = 'mission'
            self.start_publisher.publish(Empty())
        else:
            self.get_logger().info('drive is false in the config file, so the robots stay where they are')
            self.finish_program()

    def status_callback(self, status):
        self.statuses[status.robot] = status

    def watch_mission(self):
        if self.experiment['mission']['start_permission'] == 'auctioneer':
            self.give_permissions()

        everything = []
        for task_id in self.tasks:
            for robot in self.task_robots[task_id]:
                everything.append((task_id, robot))
        if are_all_finished(self.statuses, everything):
            mission_time = 0.0
            for status in self.statuses.values():
                mission_time = max(mission_time, status.mission_time)
            self.get_logger().info('--- the mission is finished after %.1f s (planned: %.1f s) ---'
                                   % (mission_time, max(self.planned_end.values())))
            self.finish_program()

    def give_permissions(self):
        """Tip 10b: a task may start when its robots are there and its predecessors are finished.
        The same message is sent again until the robots work, so it does not matter if one is lost."""
        # Why this loop? It finds out which TASKS are waiting for a permission right now, because we
        # have no list of them. The team of each task is checked inside the loop (are_all_at_task).
        # Example:
        #   R1  READY T7     check T7: R1 and R2 are there, so it may start
        #   R2  READY T7     check T7 again. Not needed, but it does no harm
        #   R3  READY T8     check T8: R4 is missing, so it has to wait
        #   R4  WORKING T3   it does not wait for a permission, skip it
        for status in self.statuses.values():
            if status.state != 'READY':
                continue
            task_id = status.task_id
            is_complete = are_all_at_task(self.statuses, self.task_robots[task_id], task_id)
            if is_complete and are_all_finished(self.statuses, self.get_predecessors(task_id)):
                self.permission_publisher.publish(String(data=task_id))

    def finish_program(self):
        self.phase = 'finished'
        self.finish_time = self.get_clock().now()

    def stop_program(self):
        """Three seconds later, so that the last messages are still in the bag. The signal does
        the same as Ctrl+C, and run.launch.py stops everything when the auctioneer stops."""
        passed_time = (self.get_clock().now() - self.finish_time).nanoseconds / 1000000000.0
        if passed_time > 3.0:
            signal.raise_signal(signal.SIGINT)

    def stop(self):
        """Nothing to stop, this node does not move a robot."""


def main():
    run_node(AuctioneerNode)


if __name__ == '__main__':
    main()
