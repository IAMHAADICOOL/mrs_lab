# Bidder -> auctioneer: the locked schedule of one robot. All lists have the same order.
string robot
int32 layer                 # the layer that was locked. Only the tasks of this layer are in the lists
string[] task_ids
float64[] travel_start      # the robot starts driving to the task (s)
float64[] arrival           # it arrives, and waits if it is too early (s)
float64[] start             # the work starts (s)
float64[] end               # the work is finished (s)
float64[] x
float64[] y
