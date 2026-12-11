"""Train and backtest the freight-cost and late-delivery models, and price the mode-shift scenario.

    python scripts/train_models.py

Both models are tested the way they would be used: trained on shipments scheduled up to
2012 and scored on 2013-2015, which they never saw. Each is compared with a simple rule a
planner could use without a model. Only aggregated results are written to reports/tables;
shipment-level scores go to data/marts (git-ignored) for the Power BI report.
"""
from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "reports" / "tables"
MARTS = ROOT / "data" / "marts"
SEED = 20260611
TRAIN_END = pd.Timestamp("2012-12-31")
VALID_START = pd.Timestamp("2012-01-01")  # last training year, used for early stopping

CATEGORICAL = ["country", "shipment_mode", "fulfill_via", "inco_term", "vendor_group", "main_product_group"]
FREIGHT_FEATURES = CATEGORICAL + ["log_weight", "log_value", "line_count", "scheduled_month"]
LATE_FEATURES = CATEGORICAL + [
    "log_weight", "log_value", "line_count", "product_group_count", "planned_lead_days", "scheduled_month",
]
LANE_KEYS = ["country", "shipment_mode", "fulfill_via"]
REGULARISED = {"num_leaves": 7, "min_data_in_leaf": 60, "lambda_l2": 5.0}
# Late-risk candidates. The one used is picked on the 2012 validation year by average
# precision, before the 2013-2015 test years are scored.
LATE_CANDIDATES = {
    "all features": (LATE_FEATURES, {}),
    "all features, regularised": (LATE_FEATURES, REGULARISED),
    "lane late rate + shipment features": (
        ["lane_rate", "log_value", "log_weight", "line_count", "planned_lead_days", "scheduled_month",
         "inco_term", "vendor_group"],
        {"num_leaves": 7, "min_data_in_leaf": 60},
    ),
}
PARAMS = {
    "learning_rate": 0.03,
    "num_leaves": 15,
    "min_data_in_leaf": 25,
    "feature_fraction": 0.85,
    "bagging_fraction": 0.85,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "max_cat_to_onehot": 8,
    "cat_smooth": 20,
    "seed": SEED,
    "deterministic": True,
    "force_row_wise": True,
    "num_threads": 1,
    "verbose": -1,
}


# ---------------------------------------------------------------- data

def load_shipments() -> pd.DataFrame:
    sql = """
        select f.*, c.country_display as country, m.shipment_mode, m.mode_group, v.vendor_label
        from fct_shipments f
        join dim_country c using (country_key)
        join dim_shipment_mode m using (mode_key)
        join dim_vendor v using (vendor_key)
    """
    with duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True) as con:
        frame = con.execute(sql).df()
    for column in ["scheduled_delivery_date", "delivered_date"]:
        frame[column] = pd.to_datetime(frame[column])
    frame["log_weight"] = np.log1p(frame["weight_kg"].where(frame["weight_status"] == "reported"))
    frame["log_value"] = np.log1p(frame["shipment_value_usd"].astype(float))
    frame["scheduled_month"] = frame["scheduled_delivery_date"].dt.month
    frame["is_train"] = frame["scheduled_delivery_date"] <= TRAIN_END
    # vendors with few training shipments share one level, so the model cannot memorise them
    counts = frame.loc[frame["is_train"], "vendor_label"].value_counts()
    keep = set(counts[counts >= 30].index)
    frame["vendor_group"] = frame["vendor_label"].where(frame["vendor_label"].isin(keep), "Other vendors")
    for column in CATEGORICAL:
        frame[column] = pd.Categorical(frame[column].astype(str))
    return frame


# ---------------------------------------------------------------- metrics

def auc(y: np.ndarray, score: np.ndarray) -> float:
    """Area under the ROC curve via the rank-sum (Mann-Whitney) identity, ties averaged."""
    ranks = pd.Series(score).rank(method="average").to_numpy()
    positives = y == 1
    n_pos, n_neg = positives.sum(), (~positives).sum()
    return float((ranks[positives].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def average_precision(y: np.ndarray, score: np.ndarray) -> float:
    order = np.argsort(-score, kind="mergesort")
    hits = y[order]
    precision = np.cumsum(hits) / np.arange(1, len(hits) + 1)
    return float((precision * hits).sum() / hits.sum())


def top_share_stats(y: np.ndarray, score: np.ndarray, share: float) -> tuple[float, float]:
    """Precision and recall when the top `share` of shipments by score are flagged."""
    k = int(round(len(y) * share))
    flagged = np.argsort(-score, kind="mergesort")[:k]
    return float(y[flagged].mean()), float(y[flagged].sum() / y.sum())


def freight_errors(actual: np.ndarray, predicted: np.ndarray) -> dict:
    ape = np.abs(predicted - actual) / actual
    log_err = np.log(predicted) - np.log(actual)
    return {
        "median_abs_pct_error": float(np.median(ape)),
        "share_within_25pct": float((ape <= 0.25).mean()),
        "share_within_50pct": float((ape <= 0.50).mean()),
        "r2_log_scale": float(1 - (log_err ** 2).sum() / ((np.log(actual) - np.log(actual).mean()) ** 2).sum()),
        "total_actual_usd": float(actual.sum()),
        "total_predicted_usd": float(predicted.sum()),
    }


def lane_rate(history: pd.DataFrame, frame: pd.DataFrame, k: float = 10.0) -> np.ndarray:
    """Late rate of each shipment's lane in `history`, shrunk toward the overall rate by k shipments."""
    prior = history["late"].mean()
    rates = history.groupby(LANE_KEYS, observed=True)["late"].agg(["sum", "count"]).reset_index()
    rates["lane_rate"] = (rates["sum"] + k * prior) / (rates["count"] + k)
    for key in LANE_KEYS:
        rates[key] = rates[key].astype(str)
    joined = frame[LANE_KEYS].astype(str).merge(rates[LANE_KEYS + ["lane_rate"]], on=LANE_KEYS, how="left")
    return joined["lane_rate"].fillna(prior).to_numpy()


# ---------------------------------------------------------------- training

def fit(frame: pd.DataFrame, features: list[str], target: str, objective: str,
        overrides: dict | None = None) -> lgb.Booster:
    """Early-stop on the last training year, then refit on all training years."""
    extra = {"metric": "auc"} if objective == "binary" else {"metric": "l1"}
    params = {**PARAMS, "objective": objective, **extra, **(overrides or {})}
    fit_part = frame[frame["scheduled_delivery_date"] < VALID_START]
    valid_part = frame[frame["scheduled_delivery_date"] >= VALID_START]
    probe = lgb.train(
        params,
        lgb.Dataset(fit_part[features], fit_part[target]),
        num_boost_round=2000,
        valid_sets=[lgb.Dataset(valid_part[features], valid_part[target])],
        callbacks=[lgb.early_stopping(100, verbose=False)],
    )
    rounds = max(probe.best_iteration, 50)
    return lgb.train(params, lgb.Dataset(frame[features], frame[target]), num_boost_round=rounds)


def contributions(model: lgb.Booster, frame: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    """Mean absolute SHAP value per feature (LightGBM's built-in TreeSHAP)."""
    values = model.predict(frame[features], pred_contrib=True)[:, :-1]
    importance = pd.DataFrame({"feature": features, "mean_abs_shap": np.abs(values).mean(axis=0)})
    importance["share"] = importance["mean_abs_shap"] / importance["mean_abs_shap"].sum()
    return importance.sort_values("mean_abs_shap", ascending=False)


def freight_model(shipments: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, lgb.Booster]:
    data = shipments[
        (shipments["freight_status"] == "reported") & (shipments["weight_status"] == "reported")
        & (shipments["weight_kg"] > 0) & (shipments["freight_usd"] > 0)
    ].copy()
    data["log_freight"] = np.log(data["freight_usd"])
    train, test = data[data["is_train"]], data[~data["is_train"]]

    model = fit(train, FREIGHT_FEATURES, "log_freight", "regression")
    predicted = np.exp(model.predict(test[FREIGHT_FEATURES]))
    # exp() of a log-scale prediction is a median; Duan's smearing factor turns it into a mean
    smear = float(np.mean(np.exp(train["log_freight"] - model.predict(train[FREIGHT_FEATURES]))))

    # rule of thumb: the training-period median $/kg on the same country and mode, times weight
    rate = train.assign(rate=train["freight_usd"] / train["weight_kg"])
    lane = rate.groupby(["country", "shipment_mode"], observed=True)["rate"].median()
    mode = rate.groupby("shipment_mode", observed=True)["rate"].median()
    keys = pd.MultiIndex.from_frame(test[["country", "shipment_mode"]].astype(str))
    lane_rate = pd.Series(lane.values, index=pd.MultiIndex.from_frame(
        lane.index.to_frame().astype(str))).reindex(keys).to_numpy()
    fallback = test["shipment_mode"].astype(str).map(mode.rename(index=str)).to_numpy()
    baseline = np.where(np.isnan(lane_rate), fallback, lane_rate) * test["weight_kg"].to_numpy()

    actual = test["freight_usd"].to_numpy()
    metrics = pd.DataFrame([
        {"model": "LightGBM", **freight_errors(actual, predicted)},
        {"model": "Median $/kg by country and mode", **freight_errors(actual, baseline)},
    ])
    metrics.insert(1, "train_shipments", len(train))
    metrics.insert(2, "test_shipments", len(test))
    metrics["smearing_factor"] = [smear, np.nan]
    metrics["total_predicted_smeared_usd"] = [float(predicted.sum() * smear), np.nan]
    importance = contributions(model, test, FREIGHT_FEATURES)
    return metrics, importance, model


def late_model(shipments: pd.DataFrame):
    data = shipments.copy()
    data["late"] = data["is_late"].astype(int)
    train, test = data[data["is_train"]].copy(), data[~data["is_train"]].copy()

    # model selection on the 2012 validation year
    fit_part = train[train["scheduled_delivery_date"] < VALID_START].copy()
    valid_part = train[train["scheduled_delivery_date"] >= VALID_START].copy()
    fit_part["lane_rate"] = lane_rate(fit_part, fit_part)
    valid_part["lane_rate"] = lane_rate(fit_part, valid_part)
    y_valid = valid_part["late"].to_numpy()
    selection = [{"candidate": "lane late rate rule (no model)",
                  "valid_auc": auc(y_valid, valid_part["lane_rate"].to_numpy()),
                  "valid_average_precision": average_precision(y_valid, valid_part["lane_rate"].to_numpy())}]
    for name, (features, overrides) in LATE_CANDIDATES.items():
        params = {**PARAMS, "objective": "binary", "metric": "auc", **overrides}
        probe = lgb.train(params, lgb.Dataset(fit_part[features], fit_part["late"]), num_boost_round=2000,
                          valid_sets=[lgb.Dataset(valid_part[features], valid_part["late"])],
                          callbacks=[lgb.early_stopping(100, verbose=False)])
        s = probe.predict(valid_part[features], num_iteration=probe.best_iteration)
        selection.append({"candidate": name, "valid_auc": auc(y_valid, s),
                          "valid_average_precision": average_precision(y_valid, s)})
    selection = pd.DataFrame(selection)
    selection["valid_late_rate"] = y_valid.mean()
    chosen = selection.iloc[1:].sort_values("valid_average_precision", ascending=False)["candidate"].iloc[0]
    selection["chosen"] = selection["candidate"] == chosen
    features, overrides = LATE_CANDIDATES[chosen]

    # final fit on all training years; the test years get lane rates from training only
    train["lane_rate"] = lane_rate(train, train)
    test["lane_rate"] = lane_rate(train, test)
    data["lane_rate"] = lane_rate(train, data)
    model = fit(train, features, "late", "binary", overrides)
    score = model.predict(test[features])
    baseline = test["lane_rate"].to_numpy()

    y = test["late"].to_numpy()
    rows = []
    for name, s in [(f"LightGBM ({chosen})", score), ("Lane late rate (country x mode x route)", baseline)]:
        p10, r10 = top_share_stats(y, s, 0.10)
        p20, r20 = top_share_stats(y, s, 0.20)
        rows.append({
            "model": name,
            "auc": auc(y, s),
            "average_precision": average_precision(y, s),
            "precision_top10pct": p10,
            "recall_top10pct": r10,
            "precision_top20pct": p20,
            "recall_top20pct": r20,
        })
    metrics = pd.DataFrame(rows)
    metrics.insert(1, "train_shipments", len(train))
    metrics.insert(2, "test_shipments", len(test))
    metrics.insert(3, "test_late_rate", y.mean())

    deciles = pd.DataFrame({"score": score, "late": y})
    deciles["risk_decile"] = 10 - pd.qcut(deciles["score"].rank(method="first"), 10, labels=False)
    lift = deciles.groupby("risk_decile").agg(
        shipments=("late", "size"), late_rate=("late", "mean"), mean_score=("score", "mean")).reset_index()
    lift["lift"] = lift["late_rate"] / y.mean()

    importance = contributions(model, test, features)
    all_scores = pd.DataFrame({"late_risk": model.predict(data[features])}, index=data.index)
    all_scores["risk_decile"] = pd.Series(deciles["risk_decile"].to_numpy(), index=test.index)
    return metrics, importance, lift, selection, all_scores


# ---------------------------------------------------------------- scenario

def mode_shift(shipments: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Price air shipments on lanes that also run surface freight, as if sent by surface.

    A model refitted on every year prices each air shipment twice, as air and as the
    lane's usual surface mode, so the saving compares like with like (same weight, value,
    vendor and country). The extra late shipments use each lane's historical late rates.
    """
    priced = shipments[
        (shipments["freight_status"] == "reported") & (shipments["weight_status"] == "reported")
        & (shipments["weight_kg"] > 0) & (shipments["freight_usd"] > 0)
    ].copy()
    priced["log_freight"] = np.log(priced["freight_usd"])
    model = fit(priced.assign(is_train=True), FREIGHT_FEATURES, "log_freight", "regression")
    smear = float(np.mean(np.exp(priced["log_freight"] - model.predict(priced[FREIGHT_FEATURES]))))

    group = priced.assign(country_s=priced["country"].astype(str), mode_s=priced["mode_group"].astype(str))
    lanes = group.groupby(["country_s", "mode_s"]).agg(n=("shipment_id", "size"), late=("is_late", "mean")).unstack()
    lanes = lanes[(lanes[("n", "Air")] >= 10) & (lanes[("n", "Surface")] >= 10)]
    surface_mode = (group[group["mode_s"] == "Surface"].groupby("country_s")["shipment_mode"]
                    .agg(lambda s: s.astype(str).mode().iloc[0]))

    air = group[(group["shipment_mode"].astype(str) == "Air") & group["country_s"].isin(lanes.index)].copy()
    as_air = np.exp(model.predict(air[FREIGHT_FEATURES])) * smear
    switched = air[FREIGHT_FEATURES].copy()
    switched["shipment_mode"] = pd.Categorical(air["country_s"].map(surface_mode),
                                               categories=air["shipment_mode"].cat.categories)
    as_surface = np.exp(model.predict(switched[FREIGHT_FEATURES])) * smear
    air["saving_usd"] = as_air - as_surface
    air["extra_late_probability"] = (air["country_s"].map(lanes[("late", "Surface")])
                                     - air["country_s"].map(lanes[("late", "Air")]))

    years = air["delivered_date"].dt.year.nunique()
    ranked = air.sort_values("saving_usd", ascending=False)
    rows = []
    for share in [0.10, 0.25, 0.50]:
        chosen = ranked.head(int(round(len(ranked) * share)))
        rows.append({
            "air_shipments_moved_share": share,
            "shipments_moved": len(chosen),
            "weight_moved_kg": chosen["weight_kg"].sum(),
            "freight_saving_usd": chosen["saving_usd"].sum(),
            "saving_per_year_usd": chosen["saving_usd"].sum() / years,
            "saving_pct_of_air_freight": chosen["saving_usd"].sum() / air["freight_usd"].sum(),
            "extra_late_shipments": chosen["extra_late_probability"].sum(),
            "saving_per_extra_late_shipment_usd": chosen["saving_usd"].sum() / chosen["extra_late_probability"].sum(),
        })
    summary = pd.DataFrame(rows)
    summary.insert(0, "candidate_air_shipments", len(air))
    summary.insert(1, "candidate_air_freight_usd", air["freight_usd"].sum())
    summary.insert(2, "years", years)

    top_quarter = ranked.head(int(round(len(ranked) * 0.25)))
    by_country = top_quarter.groupby("country_s").agg(
        shipments_moved=("shipment_id", "size"),
        weight_moved_kg=("weight_kg", "sum"),
        freight_saving_usd=("saving_usd", "sum"),
        extra_late_shipments=("extra_late_probability", "sum"),
    ).reset_index().rename(columns={"country_s": "country"})
    by_country["surface_mode"] = by_country["country"].map(surface_mode)
    by_country = by_country.sort_values("freight_saving_usd", ascending=False)

    # per-shipment results for the report's what-if slider: shifting the top X% by saving
    ranked["saving_rank_pct"] = np.arange(1, len(ranked) + 1) / len(ranked)
    per_shipment = ranked[["saving_usd", "extra_late_probability", "saving_rank_pct"]].rename(
        columns={"saving_usd": "shift_saving_usd", "extra_late_probability": "shift_extra_late_probability",
                 "saving_rank_pct": "shift_saving_rank_pct"})
    return summary, by_country, per_shipment


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    MARTS.mkdir(parents=True, exist_ok=True)
    shipments = load_shipments()

    freight_metrics, freight_importance, _ = freight_model(shipments)
    late_metrics, late_importance, late_lift, late_selection, late_risk = late_model(shipments)
    scenario, scenario_by_country, shift = mode_shift(shipments)

    outputs = {
        "model_freight_metrics": freight_metrics,
        "model_freight_drivers": freight_importance,
        "model_late_metrics": late_metrics,
        "model_late_drivers": late_importance,
        "model_late_lift": late_lift,
        "model_late_selection": late_selection,
        "mode_shift_scenario": scenario,
        "mode_shift_by_country": scenario_by_country,
    }
    for name, frame in outputs.items():
        numeric = frame.select_dtypes("number").columns
        frame[numeric] = frame[numeric].round(4)
        frame.to_csv(TABLES / f"{name}.csv", index=False)
        print(f"{name}: {len(frame)} rows")

    scores = shipments[["shipment_id", "is_train"]].join(late_risk).join(shift)
    scores["period"] = np.where(scores["is_train"], "train (to 2012)", "test (2013-2015)")
    scores.drop(columns="is_train").to_parquet(MARTS / "shipment_scores.parquet", index=False)

    print(freight_metrics.to_string(index=False))
    print(late_selection.to_string(index=False))
    print(late_metrics.to_string(index=False))
    print(scenario.to_string(index=False))


if __name__ == "__main__":
    main()
