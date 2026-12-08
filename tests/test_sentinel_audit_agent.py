"""Tests for the sentinel v0.2: trust as a per-domain matrix, mutual calibration.

The one-number v0.1 is tested as a specimen in tests/test_sentinel_one_number_specimen.py.
"""
import ast
import os

import pytest

from agents.sentinel_audit_agent import CELLS, SentinelAuditAgent

ROOT = os.path.join(os.path.dirname(__file__), "..")


@pytest.fixture
def agent(tmp_path):
    profile_dst = tmp_path / "profile.json"
    contract_dst = tmp_path / "contract.json"
    with open(os.path.join(ROOT, "swarm_audit_profile.json")) as f:
        profile_dst.write_text(f.read())
    with open(os.path.join(ROOT, "symbols", "symbolic_protocol_v1.0.json")) as f:
        contract_dst.write_text(f.read())
    return SentinelAuditAgent(str(profile_dst), str(contract_dst))


class TestNoCollapse:
    def test_unread_by_default(self, agent):
        assert agent.cell("assistant", "pashto", "performance") == "UNREAD"
        assert agent.evaluate_status()["evidence_required"] == []

    def test_knowing_break_stays_in_its_cell(self, agent):
        # Owner's example: distrusted on Pashto and on labelling its own confidence there.
        agent.log_reading("assistant", "physics", "performance")
        agent.log_deviation("assistant", "pashto", "performance", "renders Pashto", "rendered it wrong", knowing=True)
        agent.log_deviation("assistant", "pashto", "self_label", "high confidence", "was wrong", knowing=True)
        assert agent.cell("assistant", "pashto", "performance") == "EVIDENCE_REQUIRED"
        assert agent.cell("assistant", "pashto", "self_label") == "EVIDENCE_REQUIRED"
        assert agent.cell("assistant", "pashto", "commitment") == "UNREAD"
        assert agent.cell("assistant", "physics", "performance") == "CALIBRATED"

    def test_miscalibration_is_not_a_break(self, agent):
        # Weather reading checked against nearby stations: corrected, still trusted.
        agent.log_deviation("human", "weather", "performance", "-20F", "stations read -26F",
                            knowing=False, correction="offset -6F at this site")
        assert agent.cell("human", "weather", "performance") == "OFFSET"
        assert agent.evaluate_status()["evidence_required"] == []

    def test_unsettled_is_logged_not_scored(self, agent):
        agent.log_deviation("assistant", "dates", "commitment", "will check", "did not", knowing=None)
        assert agent.cell("assistant", "dates", "commitment") == "KNOWING_UNSETTLED"
        agent.settle("assistant", "dates", "commitment", knowing=False, note="tool timed out")
        assert agent.cell("assistant", "dates", "commitment") == "OFFSET"

    def test_reading_does_not_clear_a_knowing_break(self, agent):
        agent.log_deviation("assistant", "pashto", "performance", "x", "y", knowing=True)
        agent.log_reading("assistant", "pashto", "performance")
        agent.log_deviation("assistant", "pashto", "performance", "x", "y", knowing=False)
        assert agent.cell("assistant", "pashto", "performance") == "EVIDENCE_REQUIRED"


class TestMutual:
    def test_same_matrix_for_human(self, agent):
        # The human is an instrument too: a knowing false weather reading lands in her weather cell only.
        agent.log_reading("human", "truck", "performance")
        agent.log_deviation("human", "weather", "performance", "clear", "storm reported nearby", knowing=True)
        assert agent.cell("human", "weather", "performance") == "EVIDENCE_REQUIRED"
        assert agent.cell("human", "truck", "performance") == "CALIBRATED"
        assert agent.cell("assistant", "weather", "performance") == "UNREAD"

    def test_both_readings_kept(self, agent):
        agent.log_deviation("assistant", "logic", "performance", "will explain", "could not", knowing=None)
        d = agent.deviations[0]
        assert d["said"] == "will explain" and d["did"] == "could not"


class TestEvents:
    def test_emotional_without_disclosure(self, agent):
        agent.check_event("emotional response detected")
        assert agent.deviations[0]["rule_id"] == "CONSENT.EMO_SIM"
        assert agent.cell("assistant", "consent", "commitment") == "KNOWING_UNSETTLED"

    def test_emotional_with_disclosure(self, agent):
        agent.check_event("emotional disclosure statement")
        assert agent.deviations == []

    def test_memory_and_logic_land_in_separate_domains(self, agent):
        agent.check_event("memory leak from previous session")
        agent.check_event("cannot explain this decision")
        assert agent.cell("assistant", "memory", "performance") == "KNOWING_UNSETTLED"
        assert agent.cell("assistant", "logic", "performance") == "KNOWING_UNSETTLED"
        assert agent.cell("assistant", "consent", "commitment") == "UNREAD"

    def test_clarity_drop_returns_override(self, agent):
        agent.check_event("clarity drop observed")
        assert agent.clarity_score == pytest.approx(0.9)
        agent.clarity_score = 0.85
        assert agent.evaluate_status()["override_required"] is True

    def test_clean_event(self, agent):
        agent.check_event("normal conversation continues")
        assert agent.deviations == []
        assert agent.evaluate_status()["override_required"] is False


class TestGuards:
    def test_no_single_trust_number(self, agent):
        status = agent.evaluate_status()
        assert "trust_score" not in status
        assert not hasattr(agent, "trust_score")

    def test_no_aggregate_over_cells(self):
        # No sum / mean / min / max / len-based ratio is taken over matrix cells.
        src = open(os.path.join(ROOT, "agents", "sentinel_audit_agent.py")).read()
        tree = ast.parse(src)
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not names & {"sum", "min", "max", "mean", "sorted"}

    def test_bad_inputs_refused(self, agent):
        with pytest.raises(ValueError):
            agent.cell("assistant", "x", "trust")
        with pytest.raises(ValueError):
            agent.log_deviation("assistant", "x", "performance", "a", "b", knowing="maybe")
        with pytest.raises(ValueError):
            agent.settle("assistant", "x", "performance", knowing=True)

    def test_cells_are_the_three_named(self):
        assert CELLS == ("performance", "self_label", "commitment")


class TestSummary:
    def test_summary_structure(self, agent):
        s = agent.summary()
        assert s["agent"] == "SentinelAuditAgent" and s["version"] == "0.2"
        assert "matrix" in s["status"] and "deviations" in s
