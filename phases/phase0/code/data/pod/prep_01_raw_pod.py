"""Write Swarm-A POD states into SQLite."""

from pathlib import Path

from phases.phase0.code.data.database.prep_raw_identifiers import time_to_us
from phases.phase0.code.data.pod.load_sp3_inventory import load_sp3_inventory
from phases.phase0.code.data.pod.load_swarm_pod import load_swarm_pod


def pod_row(state):
    """Input: {time, frame, position_m, velocity_m_s}
    Output: one swarm_a_states row"""
    position = state["position_m"]
    velocity = state["velocity_m_s"]
    return (
        time_to_us(state["time"]),
        float(position[0]), float(position[1]), float(position[2]),
        float(velocity[0]), float(velocity[1]), float(velocity[2]),
    )


def write_pod_file(connection, zip_path, time_range=None):
    """Input: SQLite connection, POD ZIP, optional [start_us, stop_us)
    Output: number of stored orbit states"""
    inventory = load_sp3_inventory(zip_path)
    if time_range is not None and (
        time_to_us(inventory["coverage_end"]) < time_range[0]
        or time_to_us(inventory["coverage_start"]) >= time_range[1]
    ):
        return 0

    states = load_swarm_pod(zip_path)
    if len(states) != inventory["epoch_count"]:
        raise ValueError(f"POD epoch count differs from SP3 header: {zip_path}.")
    if (
        states[0]["time"] != inventory["coverage_start"]
        or states[-1]["time"] != inventory["coverage_end"]
    ):
        raise ValueError(f"POD coverage differs from SP3 header: {zip_path}.")

    rows = [
        pod_row(state)
        for state in states
        if time_range is None or time_range[0] <= time_to_us(state["time"]) < time_range[1]
    ]
    connection.executemany(
        "INSERT INTO swarm_a_states VALUES (?, ?, ?, ?, ?, ?, ?)", rows
    )
    return len(rows)


def write_pod_folder(connection, pod_folder, time_range=None):
    """Input: SQLite connection, POD folder, optional [start_us, stop_us)
    Output: (POD files with states, stored states)"""
    if time_range is not None and (len(time_range) != 2 or time_range[0] >= time_range[1]):
        raise ValueError("POD time range must be [start_us, stop_us) with start < stop.")
    zip_paths = sorted(Path(pod_folder).rglob("*.ZIP"))
    if not zip_paths:
        raise ValueError(f"No POD ZIP files found in {pod_folder}.")

    stored_files = 0
    stored_states = 0
    for index, zip_path in enumerate(zip_paths, start=1):
        row_count = write_pod_file(connection, zip_path, time_range)
        if row_count:
            stored_files += 1
            stored_states += row_count
        if index % 100 == 0 or index == len(zip_paths):
            connection.commit()
            print(f"POD files: {index}/{len(zip_paths)}", flush=True)

    if stored_states == 0:
        raise ValueError("No POD states found in the selected range.")
    return stored_files, stored_states
