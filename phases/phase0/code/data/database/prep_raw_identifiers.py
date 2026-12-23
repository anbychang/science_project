"""Convert UTC observation times to SQLite keys."""

def time_to_us(time_utc):
    """Input: UTC datetime
    Output: Unix time in microseconds"""
    return round(time_utc.timestamp() * 1_000_000)
