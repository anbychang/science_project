"""Historical-only phase-orbit readers for frozen downstream studies; no writer entry point."""

from dataclasses import dataclass
from math import cos, floor, hypot, pi, sin


MEAN_ORBIT_TABLE = "swarm_a_mean_orbit_elements_v1"


TWO_PI = 2.0 * pi


MAXIMUM_POD_GAP_S = 10.0


MINIMUM_ORBIT_SAMPLES = 500


MINIMUM_PHASE_COVERAGE_RAD = TWO_PI - 0.05


MICROSECONDS_PER_SECOND = 1_000_000


ALGORITHM_VERSION = "phase_weighted_orbit_h2_h3_local_ols_v1"


@dataclass(frozen=True)
class PhaseSample:
    """Input: one usable mean-element sample
    Output: phase-domain sample within one chunk"""

    chunk_id: int
    time_us: int
    semi_major_axis_m: float
    phase_rad: float


def unwrapped_phase(raw_phase_rad, previous_raw_phase_rad, previous_phase_rad):
    """Input: raw phase and prior raw/unwrapped phase in rad
    Output: continuous phase in rad"""
    if previous_raw_phase_rad is None:
        return raw_phase_rad
    phase_increment_rad = (raw_phase_rad - previous_raw_phase_rad + pi) % TWO_PI - pi
    return previous_phase_rad + phase_increment_rad


def phase_weights(samples):
    """Input: [PhaseSample, ...] from one orbit
    Output: trapezoidal phase weights in rad"""
    phases = [sample.phase_rad for sample in samples]
    if len(phases) < 2:
        return []
    return [(phases[1] - phases[0]) / 2.0, *(
        (right_phase - left_phase) / 2.0
        for left_phase, right_phase in zip(phases, phases[2:])
    ), (phases[-1] - phases[-2]) / 2.0]


def harmonic_coefficient(samples, weights, harmonic_order, trig_function):
    """Input: samples, weights, harmonic order, and sine/cosine
    Output: phase Fourier coefficient in m"""
    phase_weight_sum = sum(weights)
    mean_a_m = sum(weight * sample.semi_major_axis_m for sample, weight in zip(samples, weights)) / phase_weight_sum
    return 2.0 * sum(
        weight * (sample.semi_major_axis_m - mean_a_m)
        * trig_function(harmonic_order * sample.phase_rad)
        for sample, weight in zip(samples, weights)
    ) / phase_weight_sum


def accepted_orbit_row(samples):
    """Input: [PhaseSample, ...] from one candidate orbit
    Output: phase-orbit row, or None when incomplete"""
    if len(samples) < MINIMUM_ORBIT_SAMPLES:
        return None
    weights = phase_weights(samples)
    phase_coverage_rad = samples[-1].phase_rad - samples[0].phase_rad
    maximum_gap_s = max(
        (later.time_us - earlier.time_us) / MICROSECONDS_PER_SECOND
        for earlier, later in zip(samples, samples[1:])
    )
    if phase_coverage_rad < MINIMUM_PHASE_COVERAGE_RAD or maximum_gap_s > MAXIMUM_POD_GAP_S:
        return None
    phase_weight_sum = sum(weights)
    mean_a_m = sum(weight * sample.semi_major_axis_m for sample, weight in zip(samples, weights)) / phase_weight_sum
    h2_cosine_m = harmonic_coefficient(samples, weights, 2, cos)
    h2_sine_m = harmonic_coefficient(samples, weights, 2, sin)
    h3_cosine_m = harmonic_coefficient(samples, weights, 3, cos)
    h3_sine_m = harmonic_coefficient(samples, weights, 3, sin)
    return (
        samples[-1].time_us, samples[0].time_us, mean_a_m,
        h2_cosine_m, h2_sine_m, hypot(h2_cosine_m, h2_sine_m),
        h3_cosine_m, h3_sine_m, hypot(h3_cosine_m, h3_sine_m),
        len(samples), phase_coverage_rad, maximum_gap_s, samples[-1].chunk_id,
        ALGORITHM_VERSION,
    )


def phase_orbit_rows(rows):
    """Input: ordered rows {chunk_id, time_us, mean a, omega, M}
    Output: phase-weighted rows, never crossing chunk or source gap"""
    current_samples = []
    previous_row = None
    previous_raw_phase_rad = None
    previous_phase_rad = None
    orbit_number = None
    for row in rows:
        chunk_id, time_us, semi_major_axis_m, omega_rad, mean_anomaly_rad = row
        new_chunk = previous_row is not None and chunk_id != previous_row[0]
        source_gap = previous_row is not None and (
            time_us - previous_row[1]
        ) / MICROSECONDS_PER_SECOND > MAXIMUM_POD_GAP_S
        if new_chunk or source_gap:
            accepted_row = accepted_orbit_row(current_samples)
            if accepted_row is not None:
                yield accepted_row
            current_samples = []
            previous_raw_phase_rad = None
            previous_phase_rad = None
            orbit_number = None
        raw_phase_rad = (omega_rad + mean_anomaly_rad) % TWO_PI
        phase_rad = unwrapped_phase(raw_phase_rad, previous_raw_phase_rad, previous_phase_rad)
        current_orbit_number = floor(phase_rad / TWO_PI)
        if orbit_number is not None and current_orbit_number != orbit_number:
            accepted_row = accepted_orbit_row(current_samples)
            if accepted_row is not None:
                yield accepted_row
            current_samples = []
        current_samples.append(PhaseSample(chunk_id, time_us, semi_major_axis_m, phase_rad))
        previous_row = row
        previous_raw_phase_rad = raw_phase_rad
        previous_phase_rad = phase_rad
        orbit_number = current_orbit_number
    accepted_row = accepted_orbit_row(current_samples)
    if accepted_row is not None:
        yield accepted_row


def trailing_mean_element_rows(connection, start_time_us, stop_time_us):
    """Input: SQLite connection and optional [start, stop) source scope
    Output: ordered usable rows for a trailing H2/H3 fit"""
    query = f"""
        SELECT quality.chunk_id, mean.time_us, mean.mean_semi_major_axis_m,
               mean.mean_argument_of_perigee_rad, mean.mean_anomaly_rad
        FROM {MEAN_ORBIT_TABLE} AS mean
        JOIN swarm_a_pod_quality AS quality ON quality.time_us = mean.time_us
        WHERE quality.is_usable = 1 AND quality.chunk_id IS NOT NULL
          AND mean.rejection_reason IS NULL
          AND mean.mean_semi_major_axis_m IS NOT NULL
          AND mean.mean_argument_of_perigee_rad IS NOT NULL
          AND mean.mean_anomaly_rad IS NOT NULL
    """
    parameters = []
    if start_time_us is not None:
        query += " AND mean.time_us >= ?"
        parameters.append(start_time_us)
    if stop_time_us is not None:
        query += " AND mean.time_us < ?"
        parameters.append(stop_time_us)
    return connection.execute(
        query + " ORDER BY quality.chunk_id, mean.time_us", parameters,
    )
