import pandas as pd
import requests
from bs4 import BeautifulSoup
import json
import logging
import re
from pathlib import Path

DATA_DIR = Path("data")
OUTPUT_DIR = Path("output")
LOG_DIR = Path("logs")

OUTPUT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "pipeline.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def clean_csv():
    df = pd.read_csv(DATA_DIR / "messy_input.csv", sep="\t")

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower()

    valid_rows = []
    invalid_rows = []

    for _, row in df.iterrows():
        issues = []

        # AGE CHECK
        if pd.isna(row["age"]) or not (18 <= row["age"] <= 65):
            issues.append("Invalid or missing age")

        # EMAIL CHECK
        if pd.isna(row["email"]) or not re.match(r"[^@]+@[^@]+\.[^@]+", str(row["email"])):
            issues.append("Invalid email")

        # PERFORMANCE SCORE CHECK
        if row["performance_score"] not in ["Excellent", "Good", "Average", "Poor"]:
            issues.append("Invalid performance score")

        if issues:
            row["issues"] = ", ".join(issues)
            invalid_rows.append(row)
        else:
            valid_rows.append(row)

    valid_df = pd.DataFrame(valid_rows)
    invalid_df = pd.DataFrame(invalid_rows)

    valid_df.to_csv(OUTPUT_DIR / "cleaned_data.csv", index=False)
    invalid_df.to_csv(OUTPUT_DIR / "unreliable_data.csv", index=False)

    logging.info("Employee data cleaned")
    return valid_df

def fetch_online_sources():
    results = {}

    with open(DATA_DIR / "sources.txt") as f:
        urls = f.read().splitlines()

    for url in urls:
        try:
            r = requests.get(url, timeout=5)
            soup = BeautifulSoup(r.text, "html.parser")
            title = soup.title.string.strip() if soup.title else "No title"
            results[url] = title
        except Exception as e:
            results[url] = "Failed to fetch"

    with open(OUTPUT_DIR / "fetched_data.json", "w") as f:
        json.dump(results, f, indent=2)

    return results


def classify_employees(df):
    mapping = {
        "Excellent": "High Performer",
        "Good": "Medium Performer",
        "Average": "Needs Improvement",
        "Poor": "Low Performer"
    }

    df["employee_category"] = df["performance_score"].map(mapping)
    return df
def generate_report(df, sources):
    with open(OUTPUT_DIR / "final_report.txt", "w") as f:
        f.write("EMPLOYEE AUTOMATION REPORT\n\n")
        f.write(f"Total valid employees: {len(df)}\n\n")

        f.write("Employee Categories:\n")
        f.write(df["employee_category"].value_counts().to_string())

        f.write("\n\nOnline Sources:\n")
        for url, title in sources.items():
            f.write(f"{url} -> {title}\n")

        f.write("\n\nAutomation Limitations:\n")
        f.write("- Missing or incorrect employee age\n")
        f.write("- Email format validation is rule-based\n")
        f.write("- Performance scores rely on predefined categories\n")
        f.write("- Human review required for unreliable records\n")

    logging.info("Final report generated")

def main():
    cleaned = clean_csv()
    classified = classify_employees(cleaned)
    sources = fetch_online_sources()
    generate_report(classified, sources)

if __name__ == "__main__":
    main()
