# Auctioneer -> bidders: "this task is sold"
int32 auction_round
Task task
string[] winners            # 1 robot for an SR task, n robots for an MR task
float64 makespan            # the winning bid. MR: the changed bid, the same for all winners
float64 start_time          # MR: all winners start at this time (s). SR: not used (-1)
float64[] offsets_x         # MR: place of every winner in the formation (same order as winners)
float64[] offsets_y
# Who does the predecessors: robot predecessor_robots[k] does task predecessor_tasks[k].
# The winner has to wait for all of them (tip 10a).
string[] predecessor_tasks
string[] predecessor_robots
