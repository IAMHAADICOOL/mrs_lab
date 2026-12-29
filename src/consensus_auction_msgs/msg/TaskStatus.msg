# Robot -> everybody: what the robot is doing now. Used while the mission is executed.
string robot
string task_id
string state                # IDLE, TRAVELLING, READY or WORKING
float64 mission_time        # seconds since the start of the mission
string[] finished_tasks     # all tasks this robot has finished until now
