def calculate(data, category):
    result = {"arrears": list(data["arrears_pct"]), "loss": data["loss_usd"][1] - data["loss_usd"][0]}
    if category == "breakdown":
        result["groups"] = [data[k][1] - data[k][0] for k in ("older_cohorts", "other")]
    return result
