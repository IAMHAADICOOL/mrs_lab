# Bidder -> auctioneer: the task-makespan pair of the best task for this robot
int32 auction_round
string robot
bool can_do_a_task          # false = this robot can do none of the tasks (only assignment 5)
string task_id
float64 makespan            # end of the whole schedule of the robot, if it wins this task (s)
float64 travel_distance     # length of the whole way (m), decides when two makespans are equal
float64 from_x              # where the robot comes from, used to give out the formation places
float64 from_y
