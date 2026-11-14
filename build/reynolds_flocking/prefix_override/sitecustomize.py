import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/juan/Documents/IFROS/Multi_robot_systems/Lab2/mrs_lab1/install/reynolds_flocking'
