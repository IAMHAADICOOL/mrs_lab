# The bidder: one node for one robot.
#
# Part 1, the auction: it makes the bids for its robot and keeps the schedule of its robot.
# Nobody else knows this schedule until it is locked.
#
# Part 2, the mission: it goes through its schedule, task by task. It tells the controller node of
# its robot where to drive (FormationCommand), and tells everybody what it does (TaskStatus):
#
#   IDLE -> TRAVELLING -> READY -> WORKING -> the next task, or IDLE after the last one

from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import Empty, String

from consensus_auction.a3_auction.mission_checks import are_all_at_task, are_all_finished, is_at_task
from consensus_auction.a3_auction.schedule import ScheduledTask, StartPoint, calculate_times, find_best_position, insert_at, is_better
from consensus_auction.common.base_robot_node import run_node
from consensus_auction.common.config import get_herover_names, load_experiment
from consensus_auction.common.robot_state import RobotState, vector_length
from consensus_auction_msgs.msg import Award, Bid, FormationCommand, Schedule, TaskList, TaskStatus


class BidderNode(Node):

    def __init__(self):
        super().__init__('bidder')
        experiment_file = self.declare_parameter('experiment', '').value
        self.my_name = self.declare_parameter('robot', 'herover_1').value
        use_sim = self.declare_parameter('use_sim', False).value
        self.experiment = load_experiment(experiment_file, use_sim)
        self.auction_settings = self.experiment['auction']
        self.mission_settings = self.experiment['mission']
        self.speed = self.experiment['controller']['max_speed']
        self.me = RobotState(self.my_name)

        # The schedule
        self.locked_tasks = []       # tasks of the older layers. They never change again
        self.open_tasks = []         # tasks of the current layer. New ones can be put between them
        self.start_point = None      # where and when the open tasks begin
        self.offer = None            # the last TaskList that we have not answered yet
        self.number_of_awards = 0    # all awards so far, also the ones of other robots

        # The mission
        self.start_time = None       # None = the mission has not started
        self.tasks_to_do = []
        self.current = None          # the task we drive to, or work on
        self.state = 'IDLE'
        self.work_start = 0.0
        self.finished_tasks = []
        self.permissions = []        # only used with start_permission: auctioneer
        self.statuses = {}           # name of the robot -> its last TaskStatus
        for name in get_herover_names(self.experiment):
            self.statuses[name] = None

        self.bid_publisher = self.create_publisher(Bid, '/auction/bid', 10)
        self.schedule_publisher = self.create_publisher(Schedule, '/auction/schedule', 10)
        self.status_publisher = self.create_publisher(TaskStatus, '/mission/status', 50)
        self.command_publisher = self.create_publisher(
            FormationCommand, '/' + self.my_name + '/formation_command', 10)
        self.create_subscription(Odometry, '/' + self.my_name + '/odom', self.odom_callback, 10)
        self.create_subscription(TaskList, '/auction/task_list', self.task_list_callback, 10)
        self.create_subscription(Award, '/auction/award', self.award_callback, 10)
        self.create_subscription(Empty, '/mission/start', self.mission_start_callback, 10)
        self.create_subscription(TaskStatus, '/mission/status', self.status_callback, 50)
        self.create_subscription(String, '/mission/permission', self.permission_callback, 10)
        self.create_timer(0.1, self.step)

    def odom_callback(self, message):
        self.me.x = message.pose.pose.position.x
        self.me.y = message.pose.pose.position.y
        self.me.has_position = True

    def step(self):
        """Called 10 times per second."""
        if not self.is_connected():
            return
        if self.start_time is not None:
            self.update_state()
            self.publish_command()
        self.publish_status()

    def is_connected(self):
        """We can only bid when we know our position, and when the auctioneer can hear us."""
        if not self.me.has_position:
            self.get_logger().info('waiting for the position of ' + self.my_name, throttle_duration_sec=5.0)
            return False
        for publisher in [self.bid_publisher, self.schedule_publisher]:
            if publisher.get_subscription_count() == 0:
                return False
        return True

    # ------------------------------------------------------------------ part 1: the auction

    def task_list_callback(self, task_list):
        if self.start_point is None:
            # The first offer: our schedule starts here, at time 0
            self.start_point = StartPoint(self.me.x, self.me.y, 0.0)
        self.offer = task_list
        self.answer_offer()

    def answer_offer(self):
        """Makes a bid, or locks the schedule. If an award is still on its way, our schedule is
        too old. Then award_callback calls this function again."""
        # This check protects us from bidding with an old schedule. Offers and awards are on two
        # different topics, and ROS does not promise that they arrive in the order they were sent.
        #
        # Example: herover_1 wins T4 in round 2. The auctioneer sends the award, and then the offer
        # for round 3. If the offer arrives first, herover_1 does not know yet that it has T4:
        #   wrong order     it plans with an empty schedule   bid: T1, 40.4 s (wrong)
        #   correct order   it plans with T4                  bid: T1, 45.8 s (correct)
        # The best real bid is 41.1 s (herover_4, T2), so herover_1 would win with a wrong number.
        #
        # The solution is to count the awards. Two were sent before round 3 (T6 and T4), so the
        # offer says awards_before = 2:
        #   we have received 1 award    one is still missing, so wait
        #   we have received 2 awards   we know everything, so answer
        #
        # Why can the offer be None? award_callback also calls this function, after every award:
        #   normal order   the last offer is already answered, so it is None: nothing to do
        #   wrong order    the offer is still waiting for this award: answer it now
        # "is None" must come first. Then Python stops there and does not read None.awards_before,
        # which would crash
        if self.offer is None or self.number_of_awards < self.offer.awards_before:
            return
        offer = self.offer
        self.offer = None
        # None = this offer is answered. The other tasks in it are not lost. We send only one bid per
        # round, one task is sold, and then the auctioneer offers all tasks that are left again:
        #   offer of round 1   T1, T2, T3, T4, T5, T6   we send one bid, T6 is sold
        #   offer of round 2   T1, T2, T3, T4, T5       we send one bid, T4 is sold
        #   offer of round 3   T1, T2, T3, T5           ...
        # The auctioneer remembers the unsold tasks (self.unsold_tasks), not the bidder. We cannot go
        # on with the old list, because every sale can change our schedule and so our next bid
        if len(offer.tasks) == 0:
            self.lock_schedule(offer.layer)
        elif self.my_name in offer.bidders: 
            # the auctioneer can exclude some robots in 
            # the case of MR tasks
            self.make_bid(offer)

    def make_bid(self, task_list):
        """Tries every offered task, and bids on the one with the smallest makespan."""
        best_task = None
        best_makespan = 0.0
        best_distance = 0.0
        for task in task_list.tasks:
            position, makespan, distance = find_best_position(
                self.open_tasks, ScheduledTask(task), self.start_point, self.speed, self.auction_settings)
            # Why is_better again? find_best_position already uses it, but it compares other things:
            #   find_best_position   where in my schedule should I put this ONE task?
            #   here                 which of the offered TASKS is the best for me?
            # Example: herover_1 in round 3. It already has T4
            #         before T4   after T4   result of find_best_position
            #   T1      61.2 s     45.8 s    45.8 s   <- the smallest, so it bids on T1
            #   T2      70.9 s     55.5 s    55.5 s
            #   T3     103.5 s     70.3 s    70.3 s
            #   T5      93.0 s     72.7 s    72.7 s
            if best_task is None or is_better(makespan, distance, best_makespan, best_distance):
                best_task = task
                best_makespan = makespan
                best_distance = distance

        bid = Bid()
        bid.auction_round = task_list.auction_round
        bid.robot = self.my_name
        bid.can_do_a_task = True
        bid.task_id = best_task.task_id
        bid.makespan = best_makespan
        bid.travel_distance = best_distance
        bid.from_x = self.start_point.x
        bid.from_y = self.start_point.y
        self.bid_publisher.publish(bid)

    def award_callback(self, award):
        """Somebody has won a task. If it was us, put it into our schedule."""
        self.number_of_awards = self.number_of_awards + 1
        if self.my_name in award.winners:
            self.add_to_schedule(award)
        self.answer_offer()

    def add_to_schedule(self, award):
        scheduled = ScheduledTask(award.task)
        for k in range(len(award.predecessor_tasks)):
            scheduled.predecessors.append((award.predecessor_tasks[k], award.predecessor_robots[k]))

        # The same calculation as for the bid, so it finds the same position again
        position, makespan, distance = find_best_position(
            self.open_tasks, scheduled, self.start_point, self.speed, self.auction_settings)

        if award.task.robots_needed > 1:
            # MR task: start together with the slowest robot of the group
            scheduled.group_start = award.start_time
            for k in range(len(award.winners)):
                offset = (award.offsets_x[k], award.offsets_y[k])
                if award.winners[k] == self.my_name:
                    scheduled.offset_x, scheduled.offset_y = offset
                else:
                    scheduled.teammates[award.winners[k]] = offset

        self.open_tasks = insert_at(self.open_tasks, position, scheduled)
        # The results are saved, but not through the return value. calculate_times 
        # writes the four times directly into the ScheduledTask objects of the list
        calculate_times(self.open_tasks, self.start_point, self.speed, self.auction_settings['early_travel'])

    def lock_schedule(self, layer):
        """The layer is sold. Its tasks can not move any more, and the next layer starts after them."""
        schedule = Schedule()
        schedule.robot = self.my_name
        schedule.layer = layer
        for scheduled in self.open_tasks:
            schedule.task_ids.append(scheduled.task.task_id)
            schedule.travel_start.append(scheduled.travel_start)
            schedule.arrival.append(scheduled.arrival)
            schedule.start.append(scheduled.start)
            schedule.end.append(scheduled.end)
            schedule.x.append(scheduled.task.x + scheduled.offset_x)
            schedule.y.append(scheduled.task.y + scheduled.offset_y)

        # The following if block moves the start point to the end of the layer that was just locked, 
        # so that the bids for the next layer begin there.
        if len(self.open_tasks) > 0:
            last = self.open_tasks[-1]
            self.start_point = StartPoint(schedule.x[-1], schedule.y[-1], last.end)
        self.locked_tasks = self.locked_tasks + self.open_tasks
        self.open_tasks = []
        self.schedule_publisher.publish(schedule)

    # ------------------------------------------------------------------ part 2: the mission

    def mission_start_callback(self, message):
        self.start_time = self.get_clock().now()
        self.tasks_to_do = list(self.locked_tasks)

    def get_mission_time(self):
        """Seconds since the start of the mission."""
        if self.start_time is None:
            return 0.0
        mission_time = (self.get_clock().now() - self.start_time).nanoseconds / 1000000000.0
        return mission_time

    def status_callback(self, status):
        self.statuses[status.robot] = status

    def permission_callback(self, message):
        self.permissions.append(message.data)

    def update_state(self):
        """Goes to the next state when it is time for it."""
        if self.state == 'IDLE':
            self.take_next_task()
        elif self.state == 'TRAVELLING':
            if self.is_at_place():
                self.set_state('READY')
        elif self.state == 'READY':
            if self.may_start():
                self.work_start = self.get_mission_time()
                self.set_state('WORKING')
        elif self.state == 'WORKING':
            if self.get_mission_time() - self.work_start >= self.current.task.duration:
                self.finished_tasks.append(self.current.task.task_id)
                self.write_to_log('FINISHED')
                self.current = None
                self.state = 'IDLE'
                self.take_next_task()

    def take_next_task(self):
        if len(self.tasks_to_do) == 0:
            return
        next_task = self.tasks_to_do[0]
        # Early travel: already drive to the next task, also when others still work on its
        # predecessors. Without it, wait here until they are finished
        if self.auction_settings['early_travel'] or are_all_finished(self.statuses, next_task.predecessors):
            self.current = self.tasks_to_do.pop(0)
            self.set_state('TRAVELLING')

    def set_state(self, state):
        self.state = state
        self.write_to_log(state)

    def write_to_log(self, text):
        self.get_logger().info('%6.1f s  %s %s' % (self.get_mission_time(), text, self.current.task.task_id))

    def is_at_place(self):
        place_x = self.current.task.x + self.current.offset_x
        place_y = self.current.task.y + self.current.offset_y
        distance = vector_length(place_x - self.me.x, place_y - self.me.y)
        is_there = distance < self.mission_settings['arrive_distance']
        return is_there

    def may_start(self):
        """May we start to work? We are already at our place."""
        task_id = self.current.task.task_id
        if self.mission_settings['start_permission'] == 'auctioneer':
            # Tip 10b: the auctioneer checks everything
            has_permission = task_id in self.permissions
            return has_permission
        # Tip 10a: we check it ourselves, with the messages of the other robots
        if not are_all_finished(self.statuses, self.current.predecessors):
            return False
        is_team_complete = are_all_at_task(self.statuses, self.current.teammates, task_id)
        return is_team_complete

    def publish_command(self):
        """Tells the controller of our robot whom to hear, and its offset (tip 3)."""
        command = FormationCommand()
        command.active = self.current is not None
        if self.current is not None:
            # The virtual robot stands at the location of the task. For an SR task our offset is
            # (0, 0), so this is the P controller of the lab sheet
            command.virtual_x = self.current.task.x
            command.virtual_y = self.current.task.y
            command.offset_x = self.current.offset_x
            command.offset_y = self.current.offset_y
            for name in self.current.teammates:
                # Hear a teammate only after it has arrived. A teammate that is still far away
                # would pull us away from our place
                if is_at_task(self.statuses, name, self.current.task.task_id):
                    command.hears.append(name)
                    command.hears_offset_x.append(self.current.teammates[name][0])
                    command.hears_offset_y.append(self.current.teammates[name][1])
        self.command_publisher.publish(command)

    def publish_status(self):
        status = TaskStatus()
        status.robot = self.my_name
        status.state = self.state
        if self.current is not None:
            status.task_id = self.current.task.task_id
        status.mission_time = self.get_mission_time()
        status.finished_tasks = self.finished_tasks
        self.status_publisher.publish(status)

    def stop(self):
        """Nothing to stop here, the controller node stops the robot."""


def main():
    run_node(BidderNode)


if __name__ == '__main__':
    main()
