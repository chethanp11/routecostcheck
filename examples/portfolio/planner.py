"""An explicit initial assignment lets us inject a missed requirement."""


def plan_request(case, feedback=None):
    if feedback:
        return "breakdown"
    return case.get("first", case["requires"])
