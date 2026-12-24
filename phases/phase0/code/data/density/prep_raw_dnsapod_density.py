"""Write Swarm-A DNSAPOD density samples into SQLite."""

from phases.phase0.code.data.database.source_manifest import manifest_files
from phases.phase0.code.data.density.load_dnsapod import load_dnsapod


def write_density_files(connection, manifest_path, time_range=None):
    """Input: SQLite connection, DNSAPOD manifest, optional [start_us, stop_us)
    Output: number of stored density samples"""
    zip_paths = manifest_files(manifest_path)

    stored_rows = 0
    for index, zip_path in enumerate(zip_paths, start=1):
        samples = load_dnsapod(zip_path)["samples"]
        rows = [
            (
                sample["time_us"], sample["latitude_deg"], sample["longitude_deg"],
                sample["altitude_m"], sample["rho_l2_kg_m3"],
                sample["rho_l2_orbitmean_kg_m3"],
            )
            for sample in samples
            if time_range is None or time_range[0] <= sample["time_us"] < time_range[1]
        ]
        connection.executemany(
            "INSERT INTO swarm_a_density VALUES (?, ?, ?, ?, ?, ?)", rows
        )
        stored_rows += len(rows)
        if index % 100 == 0 or index == len(zip_paths):
            connection.commit()
            print(f"DNSAPOD files: {index}/{len(zip_paths)}", flush=True)

    return stored_rows
