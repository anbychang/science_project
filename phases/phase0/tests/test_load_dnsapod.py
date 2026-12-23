from pathlib import Path
from unittest.mock import patch

import numpy as np

from phases.phase0.code.data.density.load_dnsapod import load_dnsapod, valid_density_value


def test_density_fill_value_is_not_valid_data():
    """Input: positive CDF fill value. Output: rejected density sample."""
    assert not valid_density_value(9.99e32, 9.99e32)


def test_positive_non_fill_density_is_valid():
    """Input: positive finite L2 density. Output: accepted density sample."""
    assert valid_density_value(2.0e-12, 9.99e32)


def test_loader_keeps_valid_samples():
    """Input: nominal, flagged, and invalid CDF rows. Output: one sample and legacy raw count."""
    source = {
        "time": np.array(["2023-07-01T00:00:00", "2023-07-01T00:00:10",
                          "2023-07-01T00:00:20"], dtype="datetime64[us]"),
        "density": np.array([2e-12, 3e-12, -1.0]),
        "density_orbitmean": np.array([9.99e32, 3e-12, 9.99e32]),
        "altitude": np.array([400000.0] * 3),
        "latitude": np.array([1.0] * 3),
        "longitude": np.array([2.0] * 3),
        "validity_flag": np.array([0, 1, 0]),
        "density_fill": 9.99e32,
        "orbitmean_fill": 9.99e32,
    }
    with patch("phases.phase0.code.data.density.load_dnsapod._read_cdf", return_value=source):
        result = load_dnsapod(Path("sample.ZIP"))
    assert result["raw_count"] == 3
    assert set(result) == {"raw_count", "samples"}
    assert len(result["samples"]) == 1
    assert set(result["samples"][0]) == {
        "time_us", "latitude_deg", "longitude_deg", "altitude_m",
        "rho_l2_kg_m3", "rho_l2_orbitmean_kg_m3", "source_file",
    }
    assert result["samples"][0]["source_file"] == "sample.ZIP"
    assert result["samples"][0]["rho_l2_orbitmean_kg_m3"] is None
