"""Experimental WO-FELT §4 reader (CC0). No organism calibration.

Time is in seconds; values and intervals are in one channel's units.
No physiological classifier or numeric calibration is installed by default.
"""
from dataclasses import dataclass, field
from math import isfinite
from typing import Callable, Mapping, Sequence

from consortium.embodied_sensor import EPI_SUBTAGS, EPI_CONFIDENCE_CEILING

CHANNELS = ("phys_autonomic", "chem_endocrine", "chem_inflammatory",
            "neuro", "psych_appraisal", "relational")
DIRECTION = ("TOWARD_SETPOINT", "AWAY_FROM_SETPOINT", "AT_SETPOINT", "VOID")
DEMAND = ("PREDICTED", "UNPREDICTED", "VOID")
VOID_WHY = ("NO_INSTRUMENT", "WINDOW_MISSED", "BELOW_DETECTION",
            "BUDGET_EXHAUSTED", "NOT_READ")
RANGE_STATE = ("IN_RANGE", "MANAGED", "ALLOSTATIC_STATE",
               "ALLOSTATIC_OVERLOAD", "VOID")

Interval = tuple[float, float]
Series = Sequence[tuple[float, float]]
BalanceRule = Callable[[str, Mapping[str, Series]], bool | None]


def _number(value):
    if not isfinite(value):
        raise ValueError("non-finite number")
    return value


def _interval(value):
    if value is not None:
        lo, hi = value
        if _number(lo) > _number(hi):
            raise ValueError("reversed interval")


def _confidence(epi, confidence):
    if epi not in EPI_SUBTAGS:
        raise ValueError("unknown epi")
    if confidence is not None and not 0 <= confidence <= EPI_CONFIDENCE_CEILING[epi]:
        raise ValueError("confidence outside epi ceiling")


@dataclass(frozen=True)
class StageLadder:
    channel: str
    stages: tuple[tuple[int, str], ...]
    cut_sources: Mapping[int, str]

    def __post_init__(self):
        if self.channel not in CHANNELS:
            raise ValueError("unknown channel")
        ids = tuple(i for i, _ in self.stages)
        if ids != tuple(range(len(ids))) or not ids:
            raise ValueError("stages must be consecutive from zero")
        if set(ids) != set(self.cut_sources):
            raise ValueError("each stage needs a source or UNDETERMINED")


# Source IDs refer to WO-FELT §§2,6, not independently verified sources.
# These are labels and provenance, NOT executable time boundaries.
def _ladder(channel, labels, sources):
    return StageLadder(channel, tuple(enumerate(labels)),
                       dict(enumerate(sources)))


STAGE_LADDERS = {
    "phys_autonomic": _ladder("phys_autonomic",
        ("rest", "onset", "reflex withdrawal", "post-stress excitation", "sustained elevation"),
        ("S3 DERIVED", "S3", "S3", "S13 INDEX_QUOTE", "S2")),
    "chem_endocrine": _ladder("chem_endocrine",
        ("basal pulsatile", "ACTH release", "cortisol measurable", "peak", "recovery", "chronic"),
        ("S4", "S14 INDEX_QUOTE", "S14 INDEX_QUOTE",
         "UNDETERMINED: S4 15-20 / S14,S5 20-30 / S11 20-40 min",
         "S14/S11/S5 INDEX_QUOTE; alternatives", "S4/S2")),
    "chem_inflammatory": _ladder("chem_inflammatory",
        ("basal", "silent lag", "rise", "IL-6 peak", "still elevated", "chronic with low cortisol"),
        ("UNDETERMINED", "S5 INDEX_QUOTE", "S5 INDEX_QUOTE",
         "S5/S6 INDEX_QUOTE", "S5 INDEX_QUOTE", "S2")),
    "neuro": _ladder("neuro",
        ("no recruitment", "appraisal", "effector recruitment", "non-genomic action",
         "genomic action", "chronic reorganisation"),
        ("UNDETERMINED", "S3", "S3", "S11 INDEX_QUOTE", "S11 INDEX_QUOTE", "S3")),
    "psych_appraisal": _ladder("psych_appraisal",
        ("no engagement", "engagement", "challenge", "threat", "sustained threat"),
        ("S8 INDEX_QUOTE", "S8 INDEX_QUOTE", "S8/S9 INDEX_QUOTE",
         "S8/S9/S7 INDEX_QUOTE", "UNDETERMINED")),
    "relational": _ladder("relational",
        ("resources available", "load sharing", "uncertain resources", "isolation",
         "chronic isolation"),
        ("S10 INDEX_QUOTE", "S10 INDEX_QUOTE", "S10 INDEX_QUOTE", "S12 INDEX_QUOTE",
         "S2/S12 PROPOSED")),
}


@dataclass(frozen=True)
class ChannelReading:
    channel: str
    stage: int | None = None
    stage_window: Interval | None = None
    amplitude: float | None = None
    units: str | None = None
    direction: str = "VOID"
    tau: float | None = None
    tau_source: str | None = None
    t_since_onset: float | None = None
    setpoint: Interval | None = None  # reference interval, not assumed midpoint
    setpoint_shift: bool | None = None
    demand_source: str = "VOID"
    epi: str = "asserted"
    confidence: float | None = None
    void_reason: str | None = "NOT_READ"  # reason for the STAGE slot only; range is read separately
    range_state: str = "VOID"
    # Additional slots preserve path and the reasons for partial VOID.
    reference_value: float | None = None
    current_setpoint: float | None = None
    excursion: bool | None = None
    excursion_bounds: Interval | None = None  # observed signed min/max
    # 2026-12-08 (owner agreed, voice 20:33): a recovery may swing past the set-point.
    # overshoot = the path crossed the set-point and every swing since the first crossing
    # is smaller than the one before it (decay ratio < 1, the underdamped-response
    # definition in control engineering). None = no reference or no crossing evidence.
    overshoot: bool | None = None
    cross_channel_imbalance: bool | None = None
    overload: bool | None = None
    stage_source: str | None = None
    k_used: float | None = None
    overload_duration: float | None = None
    slot_void_reasons: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if self.channel not in CHANNELS:
            raise ValueError("unknown channel")
        if self.direction not in DIRECTION or self.demand_source not in DEMAND:
            raise ValueError("unknown direction or demand")
        if self.range_state not in RANGE_STATE:
            raise ValueError("unknown range state")
        if self.stage is None:
            if self.void_reason not in VOID_WHY or self.confidence is not None:
                raise ValueError("VOID stage needs reason and no confidence")
        elif self.void_reason is not None or not self.stage_source:
            raise ValueError("a read stage needs provenance, not a VOID reason")
        if self.stage is not None and self.stage not in dict(STAGE_LADDERS[self.channel].stages):
            raise ValueError("stage outside channel ladder")
        _confidence(self.epi, self.confidence)
        if self.range_state == "VOID" and self.confidence is not None:
            raise ValueError("VOID range cannot carry confidence")
        if self.amplitude is not None and not (self.units and self.units.strip()):
            raise ValueError("amplitude requires units")
        for interval in (self.stage_window, self.setpoint, self.excursion_bounds):
            _interval(interval)
        for value in (self.tau, self.k_used, self.overload_duration):
            if value is not None and _number(value) <= 0:
                raise ValueError("tau, k and overload duration must be positive")


@dataclass(frozen=True)
class FeltReading:
    channels: tuple[ChannelReading, ...]
    k: float | None
    projection: str = field(init=False)
    projection_reason: str = field(init=False)
    k_void_reason: str | None = field(init=False)

    def __post_init__(self):
        if self.k is not None and _number(self.k) <= 0:
            raise ValueError("k must be positive")
        rows = {row.channel: row for row in self.channels}
        if len(rows) != len(self.channels):
            raise ValueError("duplicate channel")
        if any(r.k_used is not None and r.k_used != self.k for r in rows.values()):
            raise ValueError("FeltReading k disagrees with channel k")
        object.__setattr__(self, "channels", tuple(
            rows.get(c, ChannelReading(c, void_reason="NOT_READ",
                                       slot_void_reasons={"series": "channel not supplied"}))
            for c in CHANNELS))
        states = {row.range_state for row in self.channels}
        # Mixed positive/VOID is unspecified by §4: decline CONTENT rather
        # than treat an unread channel as in range; known triggers survive.
        if states & {"ALLOSTATIC_STATE", "ALLOSTATIC_OVERLOAD"}:
            projection, reason = "FELT_TRIGGER", "at least one adverse range state"
        elif states <= {"IN_RANGE", "MANAGED"}:
            projection, reason = "FELT_CONTENT", "all six range states resolved"
        else:
            projection, reason = "FELT_NO_DATA", "all or part of range state is VOID"
        object.__setattr__(self, "projection", projection)
        object.__setattr__(self, "projection_reason", reason)
        object.__setattr__(self, "k_void_reason",
                           "UNDETERMINED: k not supplied" if self.k is None else None)


def read_channel(series: Series, setpoint: float | None, tau: float | None,
                 k: float | None, *, channel: str, units: str | None,
                 reference_interval: Interval | None,
                 cross_channel_rule: BalanceRule | None,
                 overload_duration: float | None,
                 current_setpoint: float | None = None,
                 observations: Mapping[str, Series] | None = None,
                 onset_time: float | None = None,
                 allostatic_since: float | None = None,
                 wear_marker: bool | None = None,
                 stage: int | None = None, stage_source: str | None = None,
                 stage_window: Interval | None = None,
                 tau_source: str | None = None, demand_source: str = "VOID",
                 epi: str = "inferred", confidence: float | None = None,
                 void_reason: str = "NOT_READ") -> ChannelReading:
    """Read (timestamp seconds, value) samples, strictly increasing in time.

    Unknown required cuts must be explicitly passed as None. Stage and actual
    operating setpoint are independent evidence, not inferred from level or
    the clock. The rule returns True (imbalance), False (balance), or None
    (unresolved), using provided observations; no default balance is assumed.
    The overload clock is distinct from stressor onset, and requires a wear
    marker. All comparisons are exact in the supplied units (no hidden epsilon).
    """
    _confidence(epi, confidence)
    _interval(reference_interval)
    _interval(stage_window)
    for number in (setpoint, current_setpoint, tau, k, overload_duration,
                   onset_time, allostatic_since):
        if number is not None:
            _number(number)
    if any(n is not None and n <= 0 for n in (tau, k, overload_duration)):
        raise ValueError("tau, k and overload duration must be positive")
    if (setpoint is not None and reference_interval is not None
            and not reference_interval[0] <= setpoint <= reference_interval[1]):
        raise ValueError("reference setpoint outside reference interval")
    samples = tuple((_number(t), _number(x)) for t, x in series)
    if any(b[0] <= a[0] for a, b in zip(samples, samples[1:])):
        raise ValueError("sample times must be strictly increasing")
    if not samples:
        return ChannelReading(channel, epi=epi, void_reason=void_reason,
                              slot_void_reasons={"series": void_reason})

    missing = {}
    def absent(slot, reason):
        missing[slot] = reason
        return None

    t, x = samples[-1]
    elapsed = (t - onset_time if onset_time is not None
               else absent("t_since_onset", "onset time not supplied"))
    if elapsed is not None and elapsed < 0:
        raise ValueError("onset after last sample")
    if allostatic_since is not None and allostatic_since > t:
        raise ValueError("allostatic onset after last sample")
    if tau is None:
        absent("tau", "UNDETERMINED")
    if tau_source is None:
        tau_source = "UNDETERMINED"
    if k is None:
        absent("k", "UNDETERMINED")
    if reference_interval is None:
        absent("setpoint", "UNDETERMINED reference interval")
    if stage is None:
        absent("stage", "no independent stage evidence")
        if stage_window is not None:
            raise ValueError("window supplied without stage")
    if stage_window is None:
        absent("stage_window", "no selected source window")
    if demand_source == "VOID":
        absent("demand_source", "not supplied")

    amplitude = bounds = excursion = shift = overshoot = None
    direction = "VOID"
    stationary = False
    if setpoint is None:
        absent("amplitude", "reference value not supplied")
        absent("direction", "reference value not supplied")
    else:
        if not units or not units.strip():
            raise ValueError("units required for signed amplitude")
        deviations = tuple(value - setpoint for _, value in samples)
        amplitude = _number(deviations[-1])
        bounds = (_number(min(deviations)), _number(max(deviations)))
        if amplitude == 0:
            direction = "AT_SETPOINT"
        elif len(samples) < 2:
            absent("direction", "WINDOW_MISSED: fewer than two samples")
        else:
            previous = deviations[-2]
            # A crossing between the two samples: terminal derivative of
            # |x-s| under piecewise-linear interpolation, not net drift.
            slope_sign = (amplitude - previous) * (1 if amplitude > 0 else -1)
            if slope_sign < 0:
                direction = "TOWARD_SETPOINT"
            elif slope_sign > 0:
                direction = "AWAY_FROM_SETPOINT"
            else:
                stationary = True
                absent("direction", "FLAT_OFF_SETPOINT: no §4 direction label")
    if setpoint is not None:
        # split the path at sign changes of the deviation; peak |deviation| per lobe
        lobes, current = [], []
        for dv in deviations:
            if current and dv != 0 and current[-1] != 0 and (dv > 0) != (current[-1] > 0):
                lobes.append(max(abs(v) for v in current))
                current = []
            current.append(dv)
        lobes.append(max(abs(v) for v in current))
        if len(lobes) >= 2:
            overshoot = all(b < a for a, b in zip(lobes, lobes[1:]))
        else:
            overshoot = False
    if reference_interval is not None:
        lo, hi = reference_interval
        excursion = any(not lo <= v <= hi for _, v in samples)
    else:
        absent("excursion", "UNDETERMINED reference interval")
    if current_setpoint is not None and setpoint is not None:
        shift = current_setpoint != setpoint
    else:
        absent("setpoint_shift", "independent current/reference setpoint not supplied")

    if cross_channel_rule is None:
        imbalance = absent("cross_channel_imbalance", "UNDETERMINED cross-channel rule")
    else:
        context = dict(observations or {})
        context[channel] = samples
        imbalance = cross_channel_rule(channel, context)
        if imbalance is None:
            absent("cross_channel_imbalance", "rule returned unresolved")
        elif type(imbalance) is not bool:
            raise ValueError("cross-channel rule must return bool or None")

    # Local grade is conditional on provided reference; independent positive
    # imbalance/shift evidence can identify state even without slope.
    state = "VOID"
    if reference_interval is not None and setpoint is not None:
        inside = reference_interval[0] <= x <= reference_interval[1]
        if imbalance is True or shift is True:
            state = "ALLOSTATIC_STATE"
        elif (not inside and direction == "AWAY_FROM_SETPOINT" and overshoot
              and imbalance is False and shift is False and None not in (elapsed, k, tau)):
            # damped swing past the set-point while returning: recovering, not a new imbalance
            state = "MANAGED" if elapsed <= k * tau else "ALLOSTATIC_STATE"
        elif not inside and (stationary or direction == "AWAY_FROM_SETPOINT"):
            state = "ALLOSTATIC_STATE"
        elif imbalance is False and shift is False:
            if inside:
                state = "IN_RANGE"
            elif direction == "TOWARD_SETPOINT" and None not in (elapsed, k, tau):
                state = "MANAGED" if elapsed <= k * tau else "ALLOSTATIC_STATE"
    if state == "VOID":
        absent("range_state", "insufficient reference, direction, balance, shift or recovery evidence")

    overload = None
    if overload_duration is None:
        absent("overload", "UNDETERMINED overload duration")
    elif state in ("IN_RANGE", "MANAGED"):
        overload = False
    elif state == "ALLOSTATIC_STATE":
        if allostatic_since is None or wear_marker is None:
            absent("overload", "allostatic duration or wear evidence missing")
        else:
            overload = (t - allostatic_since >= overload_duration and wear_marker)
            if overload:
                state = "ALLOSTATIC_OVERLOAD"
    else:
        absent("overload", "range state unresolved")

    return ChannelReading(
        channel=channel, stage=stage, stage_window=stage_window,
        amplitude=amplitude, units=units, direction=direction, tau=tau,
        tau_source=tau_source, t_since_onset=elapsed, setpoint=reference_interval,
        setpoint_shift=shift, demand_source=demand_source, epi=epi,
        confidence=confidence if stage is not None and state != "VOID" else None,
        void_reason=void_reason if stage is None else None, range_state=state,
        reference_value=setpoint, current_setpoint=current_setpoint,
        excursion=excursion, excursion_bounds=bounds, overshoot=overshoot,
        cross_channel_imbalance=imbalance, overload=overload,
        stage_source=stage_source, k_used=k, overload_duration=overload_duration,
        slot_void_reasons=missing)
