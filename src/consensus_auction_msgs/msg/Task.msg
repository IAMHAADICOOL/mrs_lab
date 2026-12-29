# The common task description, used by the auctioneer and by the bidders (tip 5).
string task_id              # for example T7
float64 x                   # location (m). For an MR task: the centre of the formation
float64 y
float64 duration            # how long the work takes (s)
int32 robots_needed         # 1 = SR task, 2 or more = MR task
string formation            # shape of an MR task, for example line_horizontal
float64 formation_size      # size of the shape (m)
string[] predecessors       # tasks that must be finished before this one starts
float64 earliest_start      # set by the auctioneer: all predecessors are finished then (s)

# Only used by the optional assignments 5c and 5d
float64 window_start        # the task may not start before this time (s), 0 = no limit
float64 latest_finish       # the task must be finished at this time (s), -1 = no limit
string capability           # what a robot must be able to do: ground or aerial
