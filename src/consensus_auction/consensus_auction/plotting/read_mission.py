# Reads the planned and the actual schedule of a mission from the bag of a run.
#
# Both have the same form: name of the robot -> list of tasks. Every task is a dictionary with
#     task, travel_start, arrival, start, end     (times in seconds after the start of the mission)

import os

import rosbag2_py
from rclpy.serialization import deserialize_message

from consensus_auction_msgs.msg import Schedule, TaskStatus


def read_mission(run_folder, robot_names):
    """Returns planned, actual"""
    planned = {}
    actual = {}
    for name in robot_names:
        planned[name] = []
        actual[name] = []

    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=os.path.join(run_folder, 'bag'), storage_id=''),
                rosbag2_py.ConverterOptions('', ''))
    while reader.has_next():
        topic_name, raw_data, time_nanoseconds = reader.read_next()
        if topic_name == '/auction/schedule':
            schedule = deserialize_message(raw_data, Schedule)
            add_planned_tasks(planned[schedule.robot], schedule)
        elif topic_name == '/mission/status':
            status = deserialize_message(raw_data, TaskStatus)
            add_status(actual[status.robot], status)
    return planned, actual


def add_planned_tasks(tasks, schedule):
    """One Schedule message contains the tasks of one layer."""
    for k in range(len(schedule.task_ids)):
        tasks.append({'task': schedule.task_ids[k], 'travel_start': schedule.travel_start[k],
                      'arrival': schedule.arrival[k], 'start': schedule.start[k], 'end': schedule.end[k]})


def add_status(tasks, status):
    """The robot sends its state 10 times per second. We keep the time when a state is new."""
    # The last task is finished when it is in the list of finished tasks
    if len(tasks) > 0 and tasks[-1]['end'] is None and tasks[-1]['task'] in status.finished_tasks:
        tasks[-1]['end'] = status.mission_time

    if status.task_id == '':
        return
    if len(tasks) == 0 or tasks[-1]['task'] != status.task_id:
        tasks.append({'task': status.task_id, 'travel_start': status.mission_time,
                      'arrival': None, 'start': None, 'end': None})
    task = tasks[-1]
    if status.state == 'READY' and task['arrival'] is None:
        task['arrival'] = status.mission_time
    if status.state == 'WORKING' and task['start'] is None:
        task['start'] = status.mission_time


def keep_finished_tasks(schedules):
    """If a run was stopped too early, the last tasks have no end. They are left out."""
    finished = {}
    for name in schedules:
        finished[name] = []
        for task in schedules[name]:
            if task['end'] is not None:
                finished[name].append(task)
    return finished


def get_makespan(schedules):
    """The end of the last task of all robots."""
    makespan = 0.0
    for tasks in schedules.values():
        for task in tasks:
            makespan = max(makespan, task['end'])
    return makespan


def get_task_times(schedules, task_id):
    """The start times and the end times of all robots that do this task."""
    starts = []
    ends = []
    for tasks in schedules.values():
        for task in tasks:
            if task['task'] == task_id:
                starts.append(task['start'])
                ends.append(task['end'])
    return starts, ends
