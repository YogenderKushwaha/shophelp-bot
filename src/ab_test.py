import math

import numpy as np
import pandas as pd

from db import db, init_db
from seed_synthetic import SYNTHETIC_DB_PATH, generate


def load_conversations(path):
    """One row per conversation, with the fields we need for the test."""
    init_db(path)
    with db(path) as conn:
        msgs = pd.read_sql_query(
            """SELECT m.conv_id, m.turn, m.outcome, m.reason, m.latency_ms, m.feedback,
                      c.variant, c.escalated
               FROM messages m JOIN conversations c ON m.conv_id = c.conv_id""",
            conn,
        ).sort_values(["conv_id", "turn"])

    # Rule-based handoffs never call the AI, so we exclude them from latency.
    is_ai = ~msgs["reason"].isin(["user_requested_human", "frustrated"])
    msgs["ai_latency"] = msgs["latency_ms"].where(is_ai)

    conv = msgs.groupby("conv_id").agg(
        variant=("variant", "first"),
        escalated=("escalated", "max"),
        last_outcome=("outcome", "last"),
        thumbs_down=("feedback", lambda s: bool((s == 0).any())),
        avg_latency=("ai_latency", "mean"),
    ).reset_index()

    conv["contained"] = conv["escalated"] == 0
    conv["resolved"] = (
        conv["contained"]
        & (conv["last_outcome"] == "answered")
        & ~conv["thumbs_down"].astype(bool)
    )
    return conv


def compare_proportions(a, b):
    """Two-proportion z-test. a, b are True/False arrays. Returns B minus A."""
    n1, n2 = len(a), len(b)
    p1, p2 = a.mean(), b.mean()
    diff = p2 - p1

    # 95% confidence interval for the difference
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    lo, hi = diff - 1.96 * se, diff + 1.96 * se

    # p-value: assume "no difference", pool both groups, ask how surprising the gap is
    pooled = (a.sum() + b.sum()) / (n1 + n2)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = diff / se_pooled if se_pooled > 0 else 0.0
    p_value = math.erfc(abs(z) / math.sqrt(2))   # two-sided
    return diff, lo, hi, p_value


def bootstrap_mean_diff(a, b, n_boot=5000, seed=0):
    """95% CI for mean(B) - mean(A): resample each group with replacement, many times."""
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        diffs[i] = rng.choice(b, size=len(b)).mean() - rng.choice(a, size=len(a)).mean()
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return b.mean() - a.mean(), lo, hi


def required_n_per_group(p_base, lift):
    """Conversations needed per group to detect `lift` (80% power, 5% significance)."""
    p2 = p_base + lift
    z_total = 1.96 + 0.84   # z for 5% two-sided significance + z for 80% power
    variance = p_base * (1 - p_base) + p2 * (1 - p2)
    return math.ceil(z_total ** 2 * variance / lift ** 2)


def verdict(p):
    return "SIGNIFICANT" if p < 0.05 else "not significant"


def report_proportion(name, a, b):
    d, lo, hi, p = compare_proportions(a, b)
    print(f"{name:<24} A={a.mean()*100:5.1f}%  B={b.mean()*100:5.1f}%  "
          f"diff={d*100:+5.1f} pts  95% CI [{lo*100:+5.1f}, {hi*100:+5.1f}]  "
          f"p={p:.3f}  {verdict(p)}")


def main():
    if not SYNTHETIC_DB_PATH.exists():
        generate()
    conv = load_conversations(SYNTHETIC_DB_PATH)
    A = conv[conv["variant"] == "A"]
    B = conv[conv["variant"] == "B"]

    print("A/B TEST REPORT  (simulated data)")
    print("Primary metric: resolution rate | Guardrail: AI response time\n")

    # Sanity check: was the split roughly 50/50? (Called a sample ratio check.)
    n_a, n_b = len(A), len(B)
    z = (n_a - (n_a + n_b) / 2) / math.sqrt((n_a + n_b) * 0.25)
    p_split = math.erfc(abs(z) / math.sqrt(2))
    print(f"Group sizes: A={n_a}, B={n_b}  (split check p={p_split:.3f}; "
          f"a very low value would mean assignment was broken)\n")

    report_proportion("Resolution (PRIMARY)", A["resolved"], B["resolved"])
    report_proportion("Containment", A["contained"], B["contained"])

    la = A["avg_latency"].dropna().to_numpy()
    lb = B["avg_latency"].dropna().to_numpy()
    d, lo, hi = bootstrap_mean_diff(la, lb)
    sig = "SIGNIFICANT" if (lo > 0 or hi < 0) else "not significant"
    print(f"{'AI response time':<24} A={la.mean():5.0f} ms  B={lb.mean():5.0f} ms  "
          f"diff={d:+5.0f} ms   95% CI [{lo:+5.0f}, {hi:+5.0f}]  {sig}")

    print("\nHow many conversations per group would we need to detect a lift in resolution?")
    base = A["resolved"].mean()
    for lift in (0.01, 0.02, 0.03, 0.05):
        print(f"  +{lift*100:.0f} point lift from {base*100:.0f}%: "
              f"{required_n_per_group(base, lift):,} per group")
    print(f"\nWe have about {min(n_a, n_b):,} per group.")


if __name__ == "__main__":
    main()