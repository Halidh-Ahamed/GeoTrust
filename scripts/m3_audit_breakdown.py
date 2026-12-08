"""Exploratory (post hoc, not pre-registered) breakdown of the single-rater audit: where do the geometric
categories and Halidh's labels disagree? Reads the preserved read-only labels file and the key; writes
outputs/m3/audit/audit_breakdown.md. Descriptive counts only; no new test or verdict."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "outputs" / "m3" / "audit"
G2A = {"correct": "accept", "fragment_or_merge": "edit", "background": "delete"}



def main():
    d = pd.read_csv(A / "audit_key.csv").merge(pd.read_csv(A / "labels_R1_original.csv"), on="crop_id",
                                               validate="one_to_one")
    cols = ["accept", "edit", "delete", "cant_tell"]
    by_region = pd.crosstab([d.region, d.geometric_category], d.action).reindex(columns=cols, fill_value=0)
    h = d[d.region == "hot"]
    by_project = pd.crosstab([h.project, h.geometric_category], h.action).reindex(columns=cols, fill_value=0)
    fm = d[d.geometric_category == "fragment_or_merge"]
    by_fine = pd.crosstab(fm.fine_category, fm.action).reindex(columns=cols, fill_value=0)
    txt = ["# Audit breakdown (exploratory, post hoc, single rater)", "",
           "Rows: geometric category; columns: Halidh's label. Counts of crops.", "",
           "## By dataset", "", "```", by_region.to_string(), "```", "",
           "## HOT by project", "", "```", by_project.to_string(), "```", "",
           "## Fragment-or-merge by sub-type", "", "```", by_fine.to_string(), "```", ""]
    (A / "audit_breakdown.md").write_text("\n".join(txt))
    print("\n".join(txt))


if __name__ == "__main__":
    main()
