"""
report_generator.py
===================
Generate clean, formatted reports from CSV or JSON data.

Features:
    - Ingest CSV or JSON data files
    - Compute summary statistics (count, mean, min, max, std dev)
    - Detect and report missing values
    - Export a formatted plain-text or HTML report
    - Timestamped and ready to send to a client

Dependencies:
    pip install pandas

Author: Daxton Dow
GitHub: https://github.com/DaxtonDow9256
"""

import json
import argparse
from pathlib import Path
from datetime import datetime

try:
    import pandas as pd
except ImportError:
    raise ImportError("Missing dependency. Run: pip install pandas")


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def load_data(filepath: str) -> pd.DataFrame:
    """
    Load a CSV or JSON file into a pandas DataFrame.

    Args:
        filepath: Path to a .csv or .json data file.

    Returns:
        A pandas DataFrame.

    Raises:
        ValueError: If the file extension is not supported.
        FileNotFoundError: If the file does not exist.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: '{filepath}'")

    ext = path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(path)
    elif ext == ".json":
        return pd.read_json(path)
    else:
        raise ValueError(f"Unsupported file type '{ext}'. Use .csv or .json.")


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
def analyse(df: pd.DataFrame) -> dict:
    """
    Run a full statistical analysis on a DataFrame.

    Computes:
        - Shape (rows × columns)
        - Column data types
        - Missing value counts per column
        - Summary statistics for numeric columns
        - Value counts for categorical columns (top 5)

    Args:
        df: Input DataFrame.

    Returns:
        A dict containing all analysis results.
    """
    numeric_cols     = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    stats = {}
    for col in numeric_cols:
        stats[col] = {
            "count":   int(df[col].count()),
            "mean":    round(float(df[col].mean()), 4),
            "std":     round(float(df[col].std()), 4),
            "min":     round(float(df[col].min()), 4),
            "max":     round(float(df[col].max()), 4),
            "median":  round(float(df[col].median()), 4),
        }

    top_values = {}
    for col in categorical_cols:
        top_values[col] = df[col].value_counts().head(5).to_dict()

    missing = df.isnull().sum()
    missing_report = {
        col: int(count) for col, count in missing.items() if count > 0
    }

    return {
        "rows":            len(df),
        "columns":         len(df.columns),
        "column_names":    df.columns.tolist(),
        "dtypes":          {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values":  missing_report,
        "numeric_stats":   stats,
        "top_values":      top_values,
    }


# ---------------------------------------------------------------------------
# Report rendering
# ---------------------------------------------------------------------------
def render_text(analysis: dict, title: str = "Data Report") -> str:
    """
    Render analysis results as a plain-text report.

    Args:
        analysis: Output from the analyse() function.
        title:    Report title string.

    Returns:
        A formatted multi-line string.
    """
    ts   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sep  = "=" * 60
    line = "-" * 60

    lines = [
        sep,
        f"  {title.upper()}",
        f"  Generated: {ts}",
        sep,
        "",
        "OVERVIEW",
        line,
        f"  Rows:     {analysis['rows']}",
        f"  Columns:  {analysis['columns']}",
        f"  Fields:   {', '.join(analysis['column_names'])}",
        "",
    ]

    if analysis["missing_values"]:
        lines += ["MISSING VALUES", line]
        for col, count in analysis["missing_values"].items():
            pct = round(count / analysis["rows"] * 100, 1)
            lines.append(f"  {col}: {count} missing ({pct}%)")
        lines.append("")
    else:
        lines += ["MISSING VALUES", line, "  None — dataset is complete.", ""]

    if analysis["numeric_stats"]:
        lines += ["NUMERIC STATISTICS", line]
        for col, stats in analysis["numeric_stats"].items():
            lines.append(f"  {col}:")
            lines.append(f"    Count:  {stats['count']}")
            lines.append(f"    Mean:   {stats['mean']}")
            lines.append(f"    Median: {stats['median']}")
            lines.append(f"    Std:    {stats['std']}")
            lines.append(f"    Min:    {stats['min']}")
            lines.append(f"    Max:    {stats['max']}")
        lines.append("")

    if analysis["top_values"]:
        lines += ["TOP CATEGORICAL VALUES", line]
        for col, counts in analysis["top_values"].items():
            lines.append(f"  {col}:")
            for val, count in counts.items():
                lines.append(f"    {val}: {count}")
        lines.append("")

    lines.append(sep)
    return "\n".join(lines)


def render_html(analysis: dict, title: str = "Data Report") -> str:
    """
    Render analysis results as a styled HTML report.

    Args:
        analysis: Output from the analyse() function.
        title:    Report title string.

    Returns:
        An HTML string ready to save as a .html file.
    """
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def section(heading: str, content: str) -> str:
        return f"""
        <div class="section">
          <h2>{heading}</h2>
          {content}
        </div>"""

    # Overview
    overview = f"""
      <table>
        <tr><td>Rows</td><td>{analysis['rows']}</td></tr>
        <tr><td>Columns</td><td>{analysis['columns']}</td></tr>
        <tr><td>Fields</td><td>{', '.join(analysis['column_names'])}</td></tr>
      </table>"""

    # Missing values
    if analysis["missing_values"]:
        rows = "".join(
            f"<tr><td>{col}</td><td>{count}</td>"
            f"<td>{round(count/analysis['rows']*100,1)}%</td></tr>"
            for col, count in analysis["missing_values"].items()
        )
        missing = f"<table><tr><th>Column</th><th>Missing</th><th>%</th></tr>{rows}</table>"
    else:
        missing = "<p class='ok'>✓ No missing values.</p>"

    # Numeric stats
    num_rows = "".join(
        f"<tr><td>{col}</td><td>{s['count']}</td><td>{s['mean']}</td>"
        f"<td>{s['median']}</td><td>{s['std']}</td>"
        f"<td>{s['min']}</td><td>{s['max']}</td></tr>"
        for col, s in analysis["numeric_stats"].items()
    )
    numeric = (
        f"<table><tr><th>Column</th><th>Count</th><th>Mean</th>"
        f"<th>Median</th><th>Std</th><th>Min</th><th>Max</th></tr>{num_rows}</table>"
        if num_rows else "<p>No numeric columns.</p>"
    )

    # Categorical
    cat_html = ""
    for col, counts in analysis["top_values"].items():
        rows_html = "".join(
            f"<tr><td>{v}</td><td>{c}</td></tr>" for v, c in counts.items()
        )
        cat_html += f"<h3>{col}</h3><table><tr><th>Value</th><th>Count</th></tr>{rows_html}</table>"
    categorical = cat_html if cat_html else "<p>No categorical columns.</p>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{title}</title>
  <style>
    body {{ font-family: 'Segoe UI', sans-serif; max-width: 900px; margin: 40px auto;
           padding: 0 24px; color: #1e293b; background: #f8fafc; }}
    h1 {{ font-size: 2rem; color: #0f172a; margin-bottom: 4px; }}
    .meta {{ color: #64748b; font-size: 0.9rem; margin-bottom: 32px; }}
    .section {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px;
                padding: 24px; margin-bottom: 24px; }}
    h2 {{ font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;
          color: #1e40af; text-transform: uppercase; letter-spacing: 0.05em; }}
    h3 {{ font-size: 0.95rem; font-weight: 600; margin: 16px 0 8px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th {{ background: #f1f5f9; padding: 8px 12px; text-align: left;
          font-weight: 600; border-bottom: 2px solid #e2e8f0; }}
    td {{ padding: 7px 12px; border-bottom: 1px solid #f1f5f9; }}
    tr:last-child td {{ border-bottom: none; }}
    .ok {{ color: #16a34a; font-weight: 500; }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <p class="meta">Generated: {ts} · by Daxton Dow</p>
  {section("Overview", overview)}
  {section("Missing Values", missing)}
  {section("Numeric Statistics", numeric)}
  {section("Top Categorical Values", categorical)}
</body>
</html>"""


# ---------------------------------------------------------------------------
# Save helpers
# ---------------------------------------------------------------------------
def save_report(content: str, output_path: str) -> None:
    """
    Write report content to a file.

    Args:
        content:     The report string (text or HTML).
        output_path: Destination file path.
    """
    path = Path(output_path)
    path.write_text(content, encoding="utf-8")
    print(f"Report saved → {path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Report Generator — analyse data and produce formatted reports."
    )
    parser.add_argument("data_file", help="Path to input .csv or .json file")
    parser.add_argument("--title", default="Data Report", help="Report title")
    parser.add_argument("--format", choices=["text", "html", "both"], default="both",
                        help="Output format (default: both)")
    parser.add_argument("--output", default="report", help="Output filename without extension")

    args = parser.parse_args()

    df       = load_data(args.data_file)
    analysis = analyse(df)

    if args.format in ("text", "both"):
        text = render_text(analysis, title=args.title)
        save_report(text, f"{args.output}.txt")

    if args.format in ("html", "both"):
        html = render_html(analysis, title=args.title)
        save_report(html, f"{args.output}.html")
