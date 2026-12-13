"""Reproducible analysis of student job board applications (July-September 2026).

Reads `job-board-applications.csv` from the script directory, documents and
applies data-cleaning rules, computes answers to all three planning questions,
exports cleaned data and summary tables, and generates `chart_q1_source_hires.png`.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


BASE_DIR = Path(__file__).resolve().parent
RAW_CSV = BASE_DIR / "job-board-applications.csv"
CLEAN_CSV = BASE_DIR / "cleaned_applications.csv"
SUMMARY_XLSX = BASE_DIR / "analysis_summary.xlsx"
CHART_PNG = BASE_DIR / "chart_q1_source_hires.png"


def load_and_clean(csv_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load raw CSV, apply deterministic cleaning fixes, and return (clean_df, audit_df)."""
    raw = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    n_raw = len(raw)

    # 1. Remove exact duplicate rows (6 duplicate application_id records)
    dup_mask = raw.duplicated(keep="first")
    n_dups = int(dup_mask.sum())
    df = raw.loc[~dup_mask].copy()

    # 2. Standardize work_mode casing/punctuation (e.g. 'On-site' -> 'on_site')
    wm_clean = (
        df["work_mode"]
        .str.strip()
        .str.lower()
        .str.replace("-", "_", regex=False)
    )
    n_wm_fixed = int((wm_clean != df["work_mode"]).sum())
    df["work_mode"] = wm_clean

    # 3. Label blank source values explicitly as 'unknown' rather than dropping rows
    n_blank_source = int((df["source"].str.strip() == "").sum())
    df["source"] = df["source"].replace("", "unknown")

    # 4. Cast numeric & boolean helper columns
    df["applied_on"] = pd.to_datetime(df["applied_on"], format="%Y-%m-%d")
    df["stipend_inr_month"] = df["stipend_inr_month"].astype(int)
    df["steps_done"] = df["steps_done"].astype(int)
    df["days_to_first_reply"] = pd.to_numeric(df["days_to_first_reply"], errors="coerce")

    df["is_shortlisted"] = df["shortlisted"] == "yes"
    df["is_interviewed"] = df["interviewed"] == "yes"
    df["is_hired"] = df["hired"] == "yes"
    df["is_paid"] = df["stipend_inr_month"] > 0
    df["all_4_steps"] = df["steps_done"] == 4

    audit = pd.DataFrame(
        [
            {"issue": "Raw rows loaded", "count": n_raw, "action": "Loaded as string first to preserve blanks"},
            {"issue": "Exact duplicate rows", "count": n_dups, "action": "Dropped exact duplicates; 1,200 unique applications remain"},
            {"issue": "Inconsistent work_mode labels", "count": n_wm_fixed, "action": "Standardized to lowercase underscore ('on_site', 'hybrid', 'remote')"},
            {"issue": "Missing source values", "count": n_blank_source, "action": "Relabeled '' as 'unknown' to retain rows in total counts"},
            {"issue": "Blank days_to_first_reply", "count": int(df["days_to_first_reply"].isna().sum()), "action": "Kept as NaN (means no reply yet; never coerced to 0)"},
        ]
    )
    return df, audit


def analyze_q1(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Question 1: Hires per 100 applications by source overall and by role category."""
    overall = (
        df.groupby("source", as_index=False)
        .agg(
            applications=("application_id", "count"),
            shortlisted=("is_shortlisted", "sum"),
            interviewed=("is_interviewed", "sum"),
            hires=("is_hired", "sum"),
        )
    )
    overall["hires_per_100"] = (100 * overall["hires"] / overall["applications"]).round(2)
    overall["shortlist_rate_pct"] = (100 * overall["shortlisted"] / overall["applications"]).round(2)
    overall = overall.sort_values("hires_per_100", ascending=False).reset_index(drop=True)

    by_role = (
        df[df["source"] != "unknown"]
        .groupby(["role_category", "source"], as_index=False)
        .agg(applications=("application_id", "count"), hires=("is_hired", "sum"))
    )
    by_role["hires_per_100"] = (100 * by_role["hires"] / by_role["applications"]).round(2)

    rate_matrix = by_role.pivot(index="role_category", columns="source", values="hires_per_100")
    apps_matrix = by_role.pivot(index="role_category", columns="source", values="applications")
    hires_matrix = by_role.pivot(index="role_category", columns="source", values="hires")

    # Determine winner per role (tie-breaker: more hires)
    winners = []
    for role, grp in by_role.groupby("role_category"):
        top = grp.sort_values(["hires_per_100", "hires"], ascending=[False, False]).iloc[0]
        winners.append(
            {
                "role_category": role,
                "top_source": top["source"],
                "hires_per_100": top["hires_per_100"],
                "hires": int(top["hires"]),
                "applications": int(top["applications"]),
            }
        )
    winners_df = pd.DataFrame(winners)
    return overall, by_role, winners_df, rate_matrix, apps_matrix, hires_matrix


def analyze_q2(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Question 2: Shortlist rate for completing all 4 steps vs fewer than 4 steps."""
    summary = (
        df.groupby("all_4_steps", as_index=False)
        .agg(
            applications=("application_id", "count"),
            shortlisted=("is_shortlisted", "sum"),
            interviewed=("is_interviewed", "sum"),
            hired=("is_hired", "sum"),
        )
    )
    summary["group"] = np.where(summary["all_4_steps"], "All 4 steps (4)", "Fewer than 4 steps (0-3)")
    summary["shortlist_rate_pct"] = (100 * summary["shortlisted"] / summary["applications"]).round(2)
    summary["hire_rate_pct"] = (100 * summary["hired"] / summary["applications"]).round(2)
    summary = summary[["group", "applications", "shortlisted", "shortlist_rate_pct", "interviewed", "hired", "hire_rate_pct"]]

    by_step = (
        df.groupby("steps_done", as_index=False)
        .agg(
            applications=("application_id", "count"),
            shortlisted=("is_shortlisted", "sum"),
            interviewed=("is_interviewed", "sum"),
            hired=("is_hired", "sum"),
        )
    )
    by_step["shortlist_rate_pct"] = (100 * by_step["shortlisted"] / by_step["applications"]).round(2)
    by_step["hire_rate_pct"] = (100 * by_step["hired"] / by_step["applications"]).round(2)
    return summary, by_step


def analyze_q3(df: pd.DataFrame) -> pd.DataFrame:
    """Question 3: Reply speed and no-reply share for paid vs unpaid roles."""
    df_tmp = df.copy()
    df_tmp["role_pay"] = np.where(df_tmp["is_paid"], "Paid (>0 INR/mo)", "Unpaid (0 INR/mo)")
    summary = (
        df_tmp.groupby("role_pay", as_index=False)
        .agg(
            applications=("application_id", "count"),
            replied=("days_to_first_reply", "count"),
            no_reply=("days_to_first_reply", lambda s: int(s.isna().sum())),
            no_reply_pct=("days_to_first_reply", lambda s: round(100 * s.isna().mean(), 2)),
            median_days=("days_to_first_reply", "median"),
            mean_days=("days_to_first_reply", lambda s: round(s.mean(), 2)),
            p25_days=("days_to_first_reply", lambda s: s.quantile(0.25)),
            p75_days=("days_to_first_reply", lambda s: s.quantile(0.75)),
            p90_days=("days_to_first_reply", lambda s: s.quantile(0.90)),
            max_days=("days_to_first_reply", "max"),
            hire_rate_pct=("is_hired", lambda s: round(100 * s.mean(), 2)),
        )
    )
    return summary


def make_q1_chart(
    overall: pd.DataFrame,
    rate_matrix: pd.DataFrame,
    apps_matrix: pd.DataFrame,
    hires_matrix: pd.DataFrame,
    out_path: Path,
) -> None:
    """Create a two-panel chart answering Question 1 (overall + by role category)."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#D0D7DE",
            "axes.linewidth": 0.8,
        }
    )

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.0, 1.35]}
    )
    fig.patch.set_facecolor("white")

    # --- Left Panel: Overall Hires per 100 Applications (named sources) ---
    ov = overall[overall["source"] != "unknown"].sort_values("hires_per_100", ascending=True)
    colors = ["#0F766E" if s == "referral" else "#64748B" for s in ov["source"]]
    bars = ax1.barh(ov["source"].str.title(), ov["hires_per_100"], color=colors, height=0.58)

    ax1.set_xlim(0, 14.2)
    ax1.set_xlabel("Hires per 100 applications", fontsize=10, color="#1F2937", labelpad=8)
    ax1.set_title("Overall by Source", fontsize=11.5, fontweight="bold", color="#111827", loc="left", pad=10)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.xaxis.grid(True, linestyle="--", alpha=0.4, color="#CBD5E1")
    ax1.set_axisbelow(True)
    ax1.tick_params(axis="both", labelsize=10, colors="#1F2937")

    for bar, (_, row) in zip(bars, ov.iterrows()):
        val = row["hires_per_100"]
        label = f"{val:.1f}  ({int(row['hires'])}/{int(row['applications'])})"
        weight = "bold" if row["source"] == "referral" else "normal"
        color = "#0F766E" if row["source"] == "referral" else "#334155"
        ax1.text(val + 0.25, bar.get_y() + bar.get_height() / 2, label, va="center", ha="left", fontsize=9.5, fontweight=weight, color=color)

    # --- Right Panel: Heatmap by Role Category x Source ---
    source_order = ["referral", "email", "search", "college", "social"]
    role_order = ["Design", "Marketing", "Operations", "Software", "Data", "Finance"]

    rate_m = rate_matrix.reindex(index=role_order, columns=source_order)
    apps_m = apps_matrix.reindex(index=role_order, columns=source_order)
    hires_m = hires_matrix.reindex(index=role_order, columns=source_order)

    data = rate_m.values
    im = ax2.imshow(data, cmap="YlGnBu", aspect="auto", vmin=0, vmax=24)

    ax2.set_xticks(range(len(source_order)))
    ax2.set_xticklabels([s.title() for s in source_order], fontsize=10, color="#1F2937")
    ax2.set_yticks(range(len(role_order)))
    ax2.set_yticklabels(role_order, fontsize=10, color="#1F2937")
    ax2.set_title("By Role Category (Hires / 100 Apps)", fontsize=11.5, fontweight="bold", color="#111827", loc="left", pad=10)

    # Cell annotations and highlight box around each row's #1 source
    for r_idx, role in enumerate(role_order):
        row_vals = data[r_idx]
        max_val = np.nanmax(row_vals)
        for c_idx, src in enumerate(source_order):
            val = data[r_idx, c_idx]
            h = int(hires_m.iloc[r_idx, c_idx])
            n = int(apps_m.iloc[r_idx, c_idx])
            text_color = "white" if val >= 13.5 else "#0F172A"
            is_winner = np.isclose(val, max_val) and max_val > 0
            ax2.text(
                c_idx,
                r_idx,
                f"{val:.1f}\n({h}/{n})",
                ha="center",
                va="center",
                fontsize=8.6,
                fontweight="bold" if is_winner else "normal",
                color=text_color,
            )
            if is_winner:
                rect = mpatches.Rectangle(
                    (c_idx - 0.48, r_idx - 0.48),
                    0.96,
                    0.96,
                    fill=False,
                    edgecolor="#D97706",
                    linewidth=2.2,
                )
                ax2.add_patch(rect)

    # Thin white grid lines between cells
    ax2.set_xticks(np.arange(-0.5, len(source_order), 1), minor=True)
    ax2.set_yticks(np.arange(-0.5, len(role_order), 1), minor=True)
    ax2.grid(which="minor", color="white", linestyle="-", linewidth=1.8)
    ax2.tick_params(which="minor", bottom=False, left=False)

    cbar = fig.colorbar(im, ax=ax2, fraction=0.04, pad=0.03)
    cbar.ax.tick_params(labelsize=8.5)
    cbar.set_label("Hires per 100 apps", fontsize=9, color="#334155")

    fig.suptitle(
        "Referrals lead overall (10.7 hires/100 apps), but the top source varies by role",
        fontsize=13.5,
        fontweight="bold",
        color="#0F172A",
        x=0.04,
        y=0.97,
        ha="left",
    )
    fig.text(
        0.04,
        0.915,
        "Jul-Sep 2026 cleaned applications (n = 1,200; 15 unknown-source rows with 0 hires excluded from chart). Amber outline = #1 source in role.",
        fontsize=9.2,
        color="#475569",
    )
    fig.text(
        0.04,
        0.02,
        "Note: Small cell counts inside roles (8-146 apps, 0-7 hires) make category-level rankings noisy (e.g., Finance has 1 hire total).",
        fontsize=8.5,
        color="#64748B",
    )

    plt.tight_layout(rect=[0.02, 0.05, 0.99, 0.89])
    fig.savefig(out_path, dpi=220, facecolor="white")
    plt.close(fig)


def main() -> None:
    df, audit = load_and_clean(RAW_CSV)
    q1_overall, q1_role, q1_winners, rate_m, apps_m, hires_m = analyze_q1(df)
    q2_summary, q2_by_step = analyze_q2(df)
    q3_summary = analyze_q3(df)

    # Save cleaned CSV
    export_cols = [
        "application_id",
        "applied_on",
        "role_category",
        "work_mode",
        "stipend_inr_month",
        "source",
        "steps_done",
        "shortlisted",
        "interviewed",
        "hired",
        "days_to_first_reply",
    ]
    df[export_cols].to_csv(CLEAN_CSV, index=False)

    # Save Excel summary workbook
    with pd.ExcelWriter(SUMMARY_XLSX, engine="openpyxl") as writer:
        audit.to_excel(writer, sheet_name="Data_Cleaning_Log", index=False)
        q1_overall.to_excel(writer, sheet_name="Q1_Overall_Source", index=False)
        q1_winners.to_excel(writer, sheet_name="Q1_Role_Winners", index=False)
        rate_m.reset_index().to_excel(writer, sheet_name="Q1_Role_Source_Rates", index=False)
        q2_summary.to_excel(writer, sheet_name="Q2_4Steps_vs_Lt4", index=False)
        q2_by_step.to_excel(writer, sheet_name="Q2_By_Step_Count", index=False)
        q3_summary.to_excel(writer, sheet_name="Q3_Paid_vs_Unpaid", index=False)

    # Generate Q1 chart
    make_q1_chart(q1_overall, rate_m, apps_m, hires_m, CHART_PNG)

    # Print formatted results to stdout
    print("=== DATA CLEANING AUDIT ===")
    print(audit.to_string(index=False))
    print("\n=== Q1: OVERALL SOURCE ===")
    print(q1_overall.to_string(index=False))
    print("\n=== Q1: WINNER PER ROLE CATEGORY ===")
    print(q1_winners.to_string(index=False))
    print("\n=== Q2: ALL 4 STEPS VS FEWER THAN 4 STEPS ===")
    print(q2_summary.to_string(index=False))
    print("\n=== Q2: BREAKDOWN BY STEPS_DONE ===")
    print(q2_by_step.to_string(index=False))
    print("\n=== Q3: PAID VS UNPAID REPLY SPEED & NO-REPLY SHARE ===")
    print(q3_summary.to_string(index=False))
    print(f"\nSaved: {CLEAN_CSV.name}, {SUMMARY_XLSX.name}, {CHART_PNG.name}")


if __name__ == "__main__":
    main()
