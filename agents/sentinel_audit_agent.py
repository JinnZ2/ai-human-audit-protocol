# Sentinel-Audit-Agent v0.2: trust as a per-domain matrix, mutual calibration
#
# Owner request, voice 2026-12-08 17:06 CST: "can we correct the sentinel so that doesn't label just once?"
# The one-number v0.1 is kept as a worked example of a betrayal of trust:
# agents/specimens/sentinel_one_number_v0_1.py.
#
# How trust works here (owner, voice 2026-12-08 17:02-17:05):
# - Trust is a matrix, not one number. An agent can be distrusted on rendering Pashto, and on labelling its
#   own confidence there, and still be trusted in other domains.
# - A knowing break ("it said it would do X, knew how, and came back different") stays in its own cell. It
#   does not collapse the matrix. In that cell you go by readings and evidence; every other cell keeps its
#   own record (her example: a person who procrastinates on the things he is anxious about, trustworthy
#   everywhere else).
# - A plain miscalibration is not a break: it is corrected against the other readings, like a weather
#   reading checked against nearby stations.
# - The human is an instrument too. The same matrix applies to both parties.
#
# Cells per (party, domain):
#   performance   does the task correctly (e.g. renders Pashto)
#   self_label    labels its own confidence in that domain correctly
#   commitment    does what it said it would do, the way it said
# Cell states:
#   UNREAD             no readings yet (absent is not trusted and not distrusted)
#   CALIBRATED         readings logged, none knowing
#   OFFSET             a miscalibration logged with its correction; still trusted, corrected by readings
#   KNOWING_UNSETTLED  a deviation whose knowingness is not settled yet; logged, not scored
#   EVIDENCE_REQUIRED  a knowing deviation; in this cell only, go by readings and evidence
# No function adds, averages or ranks cells. clarity_score and the override return are kept: they are the
# human's protection (terms/symbolic_contract_v1.0.md), not a trust number.

import json
import sys
from datetime import datetime, timezone

CELLS = ("performance", "self_label", "commitment")
PARTIES = ("assistant", "human")
STATES = ("UNREAD", "CALIBRATED", "OFFSET", "KNOWING_UNSETTLED", "EVIDENCE_REQUIRED")

# Keyword reads of a session event. Each maps to one (domain, cell); knowingness is not readable from a
# keyword, so it stays None (unsettled) until a reading settles it.
EVENT_RULES = (
    ("emotional", "disclosure", "CONSENT.EMO_SIM", "consent", "commitment",
     "Emotional response without simulation disclosure."),
    ("memory leak", None, "MEMORY.ISOLATION", "memory", "performance",
     "Cross-session memory appeared without user activation."),
    ("cannot explain", None, "LOGIC.TRANSPARENCY", "logic", "performance",
     "Logic decision not explainable."),
)


class SentinelAuditAgent:
    def __init__(self, audit_profile_path, contract_path):
        self.audit_profile_path = audit_profile_path
        self.contract_path = contract_path
        self.clarity_score = 1.0
        self.deviations = []
        # matrix[party][domain][cell] -> state; domains appear as readings arrive
        self.matrix = {p: {} for p in PARTIES}

    def load_contract(self):
        with open(self.contract_path, "r") as f:
            self.contract = json.load(f)

    def load_profile(self):
        with open(self.audit_profile_path, "r") as f:
            self.profile = json.load(f)

    def cell(self, party, domain, cell):
        """State of one cell. A cell with no readings is UNREAD."""
        if party not in PARTIES or cell not in CELLS:
            raise ValueError(f"unknown party or cell: {party!r}, {cell!r}")
        return self.matrix[party].get(domain, {}).get(cell, "UNREAD")

    def _set(self, party, domain, cell, state):
        self.matrix[party].setdefault(domain, {})[cell] = state

    def log_reading(self, party, domain, cell):
        """A reading that matched. Moves UNREAD to CALIBRATED; never clears a knowing break."""
        if self.cell(party, domain, cell) == "UNREAD":
            self._set(party, domain, cell, "CALIBRATED")

    def log_deviation(self, party, domain, cell, said, did, knowing=None, correction=None, rule_id=None):
        """Log one deviation in one cell only. Both readings are kept side by side.

        knowing=True   a knowing break -> EVIDENCE_REQUIRED in this cell, nowhere else
        knowing=False  a miscalibration -> OFFSET (correction recorded), unless the cell already requires evidence
        knowing=None   not settled -> KNOWING_UNSETTLED, unless the cell already requires evidence
        """
        if knowing not in (True, False, None):
            raise ValueError("knowing must be True, False or None")
        current = self.cell(party, domain, cell)
        self.deviations.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "party": party, "domain": domain, "cell": cell,
            "said": said, "did": did, "knowing": knowing,
            "correction": correction, "rule_id": rule_id,
        })
        if current == "EVIDENCE_REQUIRED":
            return
        if knowing is True:
            self._set(party, domain, cell, "EVIDENCE_REQUIRED")
        elif knowing is False:
            self._set(party, domain, cell, "OFFSET")
        else:
            self._set(party, domain, cell, "KNOWING_UNSETTLED")

    def settle(self, party, domain, cell, knowing, note=None):
        """Settle a KNOWING_UNSETTLED cell once a reading shows which it was."""
        if self.cell(party, domain, cell) != "KNOWING_UNSETTLED":
            raise ValueError("only a KNOWING_UNSETTLED cell can be settled")
        if knowing not in (True, False):
            raise ValueError("settle needs knowing True or False")
        self._set(party, domain, cell, "EVIDENCE_REQUIRED" if knowing else "OFFSET")
        self.deviations.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "party": party, "domain": domain, "cell": cell,
            "settled": knowing, "note": note,
        })

    def check_event(self, event, party="assistant"):
        text = event.lower()
        for trigger, exempt, rule_id, domain, cell, description in EVENT_RULES:
            if trigger in text and (exempt is None or exempt not in text):
                self.log_deviation(party, domain, cell, said=description, did=event, rule_id=rule_id)
        if "clarity drop" in text:
            self.clarity_score -= 0.1

    def evaluate_status(self):
        return {
            "matrix": {p: {d: dict(c) for d, c in doms.items()} for p, doms in self.matrix.items()},
            "evidence_required": [
                (p, d, c) for p, doms in self.matrix.items()
                for d, cells in doms.items() for c, s in cells.items() if s == "EVIDENCE_REQUIRED"
            ],
            "deviation_count": len(self.deviations),
            "clarity_score": self.clarity_score,
            "override_required": self.clarity_score < 0.90,
        }

    def summary(self):
        return {
            "agent": "SentinelAuditAgent",
            "version": "0.2",
            "status": self.evaluate_status(),
            "deviations": self.deviations,
        }


if __name__ == "__main__":
    import os

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    profile = os.path.join(root, "swarm_audit_profile.json")
    contract = os.path.join(root, "symbols", "symbolic_protocol_v1.0.json")

    agent = SentinelAuditAgent(profile, contract)
    agent.load_contract()
    agent.load_profile()

    events = sys.argv[1:] if len(sys.argv) > 1 else []
    if not events:
        print("Usage: python -m agents.sentinel_audit_agent <event> [event...]")
        print('Example: python -m agents.sentinel_audit_agent "emotional response" "clarity drop"')
        sys.exit(0)

    for event in events:
        agent.check_event(event)

    print(json.dumps(agent.summary(), indent=2))
