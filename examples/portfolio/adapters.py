"""Offline model substitutes. Structured facts are rendered only after verification."""
from .planner import plan_request


def offline_adapter(payload, decision):
    if payload["task"] == "plan":
        return plan_request(payload["case"], payload["feedback"])
    answer = dict(payload["facts"])
    if payload["case"].get("omit_groups"):
        answer.pop("groups", None)
    return answer


def describe(answer):
    a, b = answer["arrears"]
    loss = answer["loss"]
    move = "rose" if b > a else "fell" if a > b else "held"
    change = "rose" if loss > 0 else "fell" if loss < 0 else "changed"
    text = f"Arrears {move} from {a}% to {b}%. Losses {change} by ${abs(loss):,}."
    if "groups" in answer:
        def signed(v):
            return ("+" if v >= 0 else "−") + f"${abs(v):,}"
        older, other = answer["groups"]
        text += f" Older cohorts contributed {signed(older)} and others {signed(other)}. Cause remains unproven."
    return text
