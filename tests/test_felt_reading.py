"""WO-FELT E1: constructed, no organism. CC0.

Appendix A prints summaries, not complete A/C sample arrays. The interior
samples below reconstruct its described paths; B is printed in §5, D flat.
All numerical cuts here are fixture inputs only, not proposed calibration.
"""
import unittest
from dataclasses import replace

from consortium.embodied_sensor import EPI_CONFIDENCE_CEILING
from consortium.felt_reading import (
    CHANNELS, STAGE_LADDERS, ChannelReading, FeltReading, read_channel,
)

A = (0.0, 0.8, 1.6, 1.6, 1.6)
B = (0.0, 1.6, -1.6, 1.6, 0.0)
C = (2.0, 1.5, 1.0, 0.5, 0.1)
D = (1.6, 1.6, 1.6, 1.6, 1.6)
REFERENCE = (-0.05, 0.05)  # constructed, excludes C's final 0.1
K = 2.0                     # caller-supplied, not inferred
TAU = 3.0                   # constructed seconds; k*tau=6 s


def timed(values, step=1.0):
    return tuple((i * step, x) for i, x in enumerate(values))


def synthetic_stage(series):
    """Fixture-only path labels using autonomic ladder indices.
    Stage 4 means constant high over the constructed window, NOT days.
    Stage 1 means activation observed within the constructed window,
    even if currently plateaued. Stage 2 means return underway.
    A scalar series cannot establish biological stage membership.
    """
    values = tuple(x for _, x in series)
    if not values:
        return None
    if values[-1] == 0:
        return 0
    if values[0] == 0:
        return 1
    if all(v == values[0] for v in values):
        return 4
    if abs(values[-1]) < abs(values[0]):
        return 2
    return None


def synthetic_balance(channel, observations):
    # In E1 balance is held fixed by construction, not inferred from the
    # uninstrumented channels. No such rule is installed in production.
    return False


def reading(series, **overrides):
    args = dict(channel="phys_autonomic", units="constructed unit",
                setpoint=0.0, current_setpoint=0.0, tau=TAU, k=K,
                tau_source="CONSTRUCTED E1", reference_interval=REFERENCE,
                cross_channel_rule=synthetic_balance, overload_duration=None,
                onset_time=0.0, stage=synthetic_stage(series),
                stage_source="CONSTRUCTED E1 path labels", epi="inferred",
                confidence=0.5)
    args.update(overrides)
    return read_channel(series, **args)


def triple(row):
    return row.stage, row.direction, row.range_state


class TestE1(unittest.TestCase):
    def test_four_distinct_and_expected_states(self):
        a, b, c, d = (reading(timed(values)) for values in (A, B, C, D))
        self.assertEqual(len({triple(r) for r in (a, b, c, d)}), 4)
        self.assertEqual(b.range_state, "IN_RANGE")
        self.assertTrue(b.excursion)
        self.assertEqual(b.excursion_bounds, (-1.6, 1.6))
        self.assertEqual(c.range_state, "MANAGED")
        self.assertEqual(c.direction, "TOWARD_SETPOINT")
        self.assertEqual(d.range_state, "ALLOSTATIC_STATE")
        self.assertEqual(d.amplitude, 1.6)
        self.assertFalse(d.setpoint_shift)  # flat output != measured shift
        self.assertEqual(a.range_state, "ALLOSTATIC_STATE")
        for label, row in zip("ABCD", (a, b, c, d)):
            print(label, triple(row), "amplitude", row.amplitude,
                  "excursion", row.excursion, "bounds", row.excursion_bounds)
        # Stage is external evidence, not deduced biological identity.
        self.assertNotEqual(a.stage, d.stage)
        self.assertNotEqual(b.excursion_bounds, (0.0, 0.0))

    def test_null_same_path_different_sampling_rate(self):
        for values in (A, B, C, D):
            fine = tuple(y for a, b in zip(values, values[1:])
                         for y in (a, (a + b) / 2)) + (values[-1],)
            with self.subTest(values=values):
                low = reading(timed(values))
                high = reading(timed(fine, 0.5))
                self.assertEqual(triple(low), triple(high))
                self.assertEqual(low.t_since_onset, high.t_since_onset)
                self.assertEqual(low.excursion_bounds, high.excursion_bounds)
        print("NULL: all four paths invariant under linear midpoint resampling")

    def test_no_stage_evidence_limits_triple(self):
        # Without the independently supplied constructed path stages,
        # A and D have the same present-state triple. Their paths remain
        # separately visible, but biological stage cannot be invented.
        a = reading(timed(A), stage=None, stage_source=None)
        d = reading(timed(D), stage=None, stage_source=None)
        self.assertEqual(triple(a), triple(d))
        self.assertNotEqual(a.excursion_bounds, d.excursion_bounds)

    def test_same_terminal_level_does_not_invent_shift(self):
        row = reading(timed(D), current_setpoint=None)
        self.assertIsNone(row.setpoint_shift)
        self.assertIn("setpoint_shift", row.slot_void_reasons)
        shifted = reading(timed(D), current_setpoint=1.6)
        self.assertTrue(shifted.setpoint_shift)

    def test_signed_negative_recovery(self):
        row = reading(timed(tuple(-x for x in C)))
        self.assertEqual(row.amplitude, -0.1)
        self.assertEqual(row.direction, "TOWARD_SETPOINT")
        self.assertEqual(row.range_state, "MANAGED")


class TestContract(unittest.TestCase):
    def test_six_ladders_and_six_rows(self):
        self.assertEqual(tuple(STAGE_LADDERS), CHANNELS)
        self.assertIn("UNDETERMINED", STAGE_LADDERS["chem_endocrine"].cut_sources[3])
        felt = FeltReading((reading(timed(B)),), K)
        self.assertEqual(tuple(r.channel for r in felt.channels), CHANNELS)
        for row in felt.channels[1:]:
            self.assertEqual(row.range_state, "VOID")
            self.assertEqual(row.void_reason, "NOT_READ")
            self.assertIsNone(row.amplitude)
            self.assertIsNone(row.confidence)
        self.assertEqual(felt.projection, "FELT_NO_DATA")

    def test_projection(self):
        self.assertEqual(FeltReading((), None).projection, "FELT_NO_DATA")
        self.assertEqual(FeltReading((reading(timed(D)),), K).projection, "FELT_TRIGGER")
        good = reading(timed(B))
        all_good = tuple(replace(good, channel=c) for c in CHANNELS)
        self.assertEqual(FeltReading(all_good, K).projection, "FELT_CONTENT")
        with self.assertRaises(ValueError):
            FeltReading((good, good), K)
        with self.assertRaises(ValueError):
            FeltReading((good,), K + 1)

    def test_explicit_unknown_cuts(self):
        row = reading(timed(C), k=None, reference_interval=None,
                      cross_channel_rule=None, overload_duration=None)
        self.assertEqual(row.amplitude, 0.1)
        self.assertEqual(row.direction, "TOWARD_SETPOINT")
        self.assertEqual(row.range_state, "VOID")
        for slot in ("k", "setpoint", "cross_channel_imbalance", "overload", "range_state"):
            self.assertIn(slot, row.slot_void_reasons)
        self.assertIsNone(row.confidence)
        for key in ("k", "tau", "onset_time", "current_setpoint", "cross_channel_rule"):
            with self.subTest(key=key):
                self.assertEqual(reading(timed(C), **{key: None}).range_state, "VOID")

    def test_cross_channel_rule_has_context(self):
        def rule(channel, observations):
            assert channel in observations
            return True if "chem_endocrine" in observations else None
        data = {"chem_endocrine": timed(D)}
        self.assertEqual(reading(timed(B), observations=data,
                                 cross_channel_rule=rule).range_state, "ALLOSTATIC_STATE")
        self.assertEqual(reading(timed(B), cross_channel_rule=rule).range_state, "VOID")

    def test_overload_requires_duration_and_wear(self):
        row = reading(timed(D), overload_duration=2.0, allostatic_since=0.0,
                      wear_marker=True)
        self.assertEqual(row.range_state, "ALLOSTATIC_OVERLOAD")
        for key in ("allostatic_since", "wear_marker", "overload_duration"):
            args = dict(overload_duration=2.0, allostatic_since=0.0, wear_marker=True)
            args[key] = None
            r = reading(timed(D), **args)
            self.assertEqual(r.range_state, "ALLOSTATIC_STATE")
            self.assertIsNone(r.overload)
            self.assertIn("overload", r.slot_void_reasons)
        self.assertEqual(reading(timed(D), overload_duration=5.0,
                                 allostatic_since=0.0, wear_marker=True).range_state,
                         "ALLOSTATIC_STATE")

    def test_epi_ceiling_and_stage_void(self):
        ceiling = EPI_CONFIDENCE_CEILING["asserted"]
        self.assertEqual(reading(timed(B), epi="asserted", confidence=ceiling).confidence,
                         ceiling)
        with self.assertRaises(ValueError):
            reading(timed(B), epi="asserted", confidence=ceiling + 0.001)
        row = reading(timed(C), stage=None, stage_source=None)
        self.assertIsNone(row.stage)
        self.assertIsNone(row.confidence)
        self.assertEqual(row.void_reason, "NOT_READ")
        self.assertEqual(row.range_state, "MANAGED")
        self.assertEqual(ChannelReading("neuro").range_state, "VOID")

    def test_invalid_and_unread_series(self):
        row = reading((), stage=None)
        self.assertEqual(row.range_state, "VOID")
        for invalid in (((0, 0), (0, 1)), ((0, float("nan")),)):
            with self.assertRaises(ValueError):
                reading(invalid)
        with self.assertRaises(ValueError):
            reading(timed(C), units=None)


class TestOvershoot(unittest.TestCase):
    """Review finding (Claude, 2026-12-08), owner agreed 20:33: a recovery that swings past
    the set-point read ALLOSTATIC_STATE from the last two samples alone."""

    def test_damped_overshoot_reads_managed(self):
        row = reading(timed((2.0, 1.0, -0.5)), stage=2)
        self.assertTrue(row.overshoot)
        self.assertEqual(row.direction, "AWAY_FROM_SETPOINT")
        self.assertEqual(row.range_state, "MANAGED")

    def test_growing_swing_is_not_overshoot(self):
        row = reading(timed((1.0, 0.0, -2.0)), stage=2)
        self.assertFalse(row.overshoot)
        self.assertEqual(row.range_state, "ALLOSTATIC_STATE")

    def test_damped_overshoot_outside_window_is_adverse(self):
        row = reading(timed((2.0, 1.0, -0.5), 5.0), stage=2)
        self.assertTrue(row.overshoot)
        self.assertEqual(row.range_state, "ALLOSTATIC_STATE")

    def test_ringing_down_three_lobes(self):
        row = reading(timed((2.0, -1.0, 0.5, 0.6)), stage=2)
        self.assertTrue(row.overshoot)

    def test_no_crossing_no_overshoot(self):
        self.assertFalse(reading(timed(C)).overshoot)
        self.assertIsNone(reading(timed(C), setpoint=None, reference_interval=None).overshoot)

    def test_e1_unchanged(self):
        triples = [triple(reading(timed(v))) for v in (A, B, C, D)]
        self.assertEqual(triples, [(1, "VOID", "ALLOSTATIC_STATE"), (0, "AT_SETPOINT", "IN_RANGE"),
                                   (2, "TOWARD_SETPOINT", "MANAGED"), (4, "VOID", "ALLOSTATIC_STATE")])


if __name__ == "__main__":
    unittest.main()
