"""Check that readers stop on minute values known to be unfit."""

import unittest

from phases.phase1.code.minute_limits import START_US, STOP_US, check_minute_use, utc_us


class MinuteLimitTests(unittest.TestCase):
    """Input: columns and time ranges. Output: an error only for unfit use."""

    def test_fit_columns_pass(self):
        """Input: columns with no known limit over three years. Output: no error."""
        check_minute_use(("minute_time_us", "sym_h_nt", "usable", "u_rad", "rho_l2_kg_m3"), START_US, STOP_US)

    def test_unfit_columns_stop(self):
        """Input: Ap, AE or a mean element. Output: error that names the limit."""
        for column, name in (("ap_now", "ap_not_msis_input"), ("ae_nt", "ae_real_time"),
                             ("mean_semi_major_axis_m", "mean_short_period")):
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, name):
                check_minute_use(("minute_time_us", column), START_US, STOP_US)

    def test_sme_stops_only_in_the_few_station_days(self):
        """Input: SME before and over 2026-04-30. Output: error only for the late range, unless allowed."""
        check_minute_use(("sme_nt",), START_US, utc_us(2026, 4, 30))
        with self.assertRaisesRegex(ValueError, "sme_few_stations"):
            check_minute_use(("sme_nt",), START_US, STOP_US)
        check_minute_use(("sme_nt",), START_US, STOP_US, allowed=("sme_few_stations",))


if __name__ == "__main__":
    unittest.main()
