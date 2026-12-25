"""Fit one multiplier per storm and one positive gain at a shared tau."""

import numpy as np


def fit_shared_tau(storms: list, responses: list[np.ndarray]) -> tuple[np.ndarray, float, float]:
    """Input: [storm phase data], [phase H nT]. Output: [R_k], G 1/nT, equal-event RMSE."""
    if len(storms) != len(responses):
        raise ValueError("Density and response event counts differ.")
    targets = [storm.log_density_anomaly for storm in storms]
    x_var = sum(float(np.var(response)) for response in responses)
    xy_cov = sum(float(np.mean((response - response.mean()) * (target - target.mean())))
                 for response, target in zip(responses, targets, strict=True))
    gain = xy_cov / x_var
    if gain <= 0:
        raise ValueError("Shared gain must be positive.")
    log_r = np.array([float(np.mean(target - gain * response))
                      for response, target in zip(responses, targets, strict=True)])
    losses = [float(np.mean((target - offset - gain * response) ** 2))
              for response, target, offset in zip(responses, targets, log_r, strict=True)]
    return np.exp(log_r), gain, float(np.sqrt(np.mean(losses)))
