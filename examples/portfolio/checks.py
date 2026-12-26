from .tools import calculate


def reconcile_results(data, category):
    required = ["arrears_pct", "loss_usd"]
    if category == "breakdown":
        required.extend(["older_cohorts", "other"])
    for key in required:
        if key not in data or len(data[key]) != 2 or any(type(v) not in (float, int) for v in data[key]):
            return False
    return category == "summary" or all(
        data["older_cohorts"][i] + data["other"][i] == value for i, value in enumerate(data["loss_usd"])
    )


def check_evidence(answer, category, data):
    if not isinstance(answer, dict) or set(answer) - {"arrears", "loss", "groups"}:
        return "Unsupported claim"
    if any(answer.get(k) != v for k, v in calculate(data, "summary").items()):
        return "Incorrect totals"
    if category == "breakdown" and "groups" not in answer:
        return "Draft lacks cohort attribution"
    if "groups" in answer and (not reconcile_results(data, "breakdown") or
                               answer["groups"] != calculate(data, "breakdown")["groups"]):
        return "Incorrect group movements"
    return None
