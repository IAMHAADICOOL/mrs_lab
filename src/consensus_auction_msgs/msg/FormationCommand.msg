# Bidder -> controller of the same robot. It changes the robot's row of the
# adjacency matrix and the offsets (tip 3).
bool active                 # false = stand still (only separation works)
float64 virtual_x           # position of the virtual robot (the location of the task)
float64 virtual_y
float64 offset_x            # my place in the formation (xi_i)
float64 offset_y
string[] hears              # the robots with a_ij = 1
float64[] hears_offset_x    # their places in the formation (xi_j)
float64[] hears_offset_y
