"""
Analyze Payment & Cancellation Data from Google Sheets

Reads from both DEV and PROD sheets to understand the actual
Payment and Cancellation JSON structures stored in Content_Extraction.
"""

import os
import json
from collections import defaultdict

from src.sheets_manager import SheetsManager


def analyze_payment_cancellation_data():
    """Analyze Payment and Cancellation data from both DEV and PROD sheets."""

    sheets_to_check = [
        ("DEV", "Property_Comparison_Data_DEV"),
        ("PROD", "Property_Comparison_Data"),
    ]

    results: dict[str, dict] = {}

    for env_name, sheet_name in sheets_to_check:
        print("\n" + "=" * 80)
        print(f"ANALYZING {env_name} SHEET: {sheet_name}")
        print("=" * 80 + "\n")

        try:
            # Connect to sheet (will raise if credentials/sheet missing)
            sheets = SheetsManager(spreadsheet_name=sheet_name)

            df = sheets.read_sheet("Content_Extraction")
            if df is None or len(df) == 0:
                print(f"⚠️  No data found in Content_Extraction for {env_name} ({sheet_name})")
                continue

            # Filter for Payment and Cancellation sections
            payment_df = df[df["Section_Name"] == "Payment"].copy()
            cancellation_df = df[df["Section_Name"] == "Cancellation"].copy()

            print(f"Found {len(payment_df)} Payment rows")
            print(f"Found {len(cancellation_df)} Cancellation rows\n")

            if len(payment_df) == 0 and len(cancellation_df) == 0:
                print(f"⚠️  No Payment/Cancellation data in {env_name} sheet")
                continue

            # Analyze Payment data
            payment_samples: dict[str, dict] = {}
            payment_fields: dict[str, set] = defaultdict(set)

            for _, row in payment_df.head(10).iterrows():
                platform = row.get("Platform", "unknown")
                property_id = row.get("Property_ID", "unknown")
                content_json = row.get("Content_JSON", "{}")
                key = f"{property_id}_{platform}"

                try:
                    data = json.loads(content_json) if content_json else {}
                    payment_samples[key] = data
                    for field_name, value in data.items():
                        payment_fields[field_name].add(type(value).__name__)
                except json.JSONDecodeError as e:
                    print(f"⚠️  Error parsing Payment JSON for {key}: {e}")

            # Analyze Cancellation data
            cancellation_samples: dict[str, dict] = {}
            cancellation_fields: dict[str, set] = defaultdict(set)

            for _, row in cancellation_df.head(10).iterrows():
                platform = row.get("Platform", "unknown")
                property_id = row.get("Property_ID", "unknown")
                content_json = row.get("Content_JSON", "{}")
                key = f"{property_id}_{platform}"

                try:
                    data = json.loads(content_json) if content_json else {}
                    cancellation_samples[key] = data
                    for field_name, value in data.items():
                        cancellation_fields[field_name].add(type(value).__name__)
                except json.JSONDecodeError as e:
                    print(f"⚠️  Error parsing Cancellation JSON for {key}: {e}")

            # Store results (convert sets later when serialising)
            results[env_name] = {
                "payment_samples": payment_samples,
                "payment_fields": payment_fields,
                "cancellation_samples": cancellation_samples,
                "cancellation_fields": cancellation_fields,
                "payment_count": int(len(payment_df)),
                "cancellation_count": int(len(cancellation_df)),
            }

            # Console summary
            print(f"\n📊 PAYMENT DATA STRUCTURE ({env_name}):")
            print("-" * 80)
            for field, types in sorted(payment_fields.items()):
                print(f"  • {field}: {', '.join(sorted(t for t in types if t))}")

            print(f"\n📊 CANCELLATION DATA STRUCTURE ({env_name}):")
            print("-" * 80)
            for field, types in sorted(cancellation_fields.items()):
                print(f"  • {field}: {', '.join(sorted(t for t in types if t))}")

            # Print sample snippets
            print(f"\n📋 SAMPLE PAYMENT DATA ({env_name}):")
            print("-" * 80)
            for key, data in list(payment_samples.items())[:3]:
                print(f"\n  {key}:")
                print(f"    {json.dumps(data, indent=2, ensure_ascii=False)[:600]}...")

            print(f"\n📋 SAMPLE CANCELLATION DATA ({env_name}):")
            print("-" * 80)
            for key, data in list(cancellation_samples.items())[:3]:
                print(f"\n  {key}:")
                print(f"    {json.dumps(data, indent=2, ensure_ascii=False)[:600]}...")

        except Exception as e:
            print(f"❌ Error analyzing {env_name} sheet ({sheet_name}): {e}")
            import traceback

            traceback.print_exc()
            continue

    # Compare DEV vs PROD fields if both available
    print("\n" + "=" * 80)
    print("COMPARISON: DEV vs PROD (field-level)")
    print("=" * 80 + "\n")

    if "DEV" in results and "PROD" in results:
        dev_payment_fields = set(results["DEV"]["payment_fields"].keys())
        prod_payment_fields = set(results["PROD"]["payment_fields"].keys())

        print("Payment Fields:")
        print(f"  DEV only : {sorted(dev_payment_fields - prod_payment_fields)}")
        print(f"  PROD only: {sorted(prod_payment_fields - dev_payment_fields)}")
        print(f"  Common   : {sorted(dev_payment_fields & prod_payment_fields)}")

        dev_cancel_fields = set(results["DEV"]["cancellation_fields"].keys())
        prod_cancel_fields = set(results["PROD"]["cancellation_fields"].keys())

        print("\nCancellation Fields:")
        print(f"  DEV only : {sorted(dev_cancel_fields - prod_cancel_fields)}")
        print(f"  PROD only: {sorted(prod_cancel_fields - dev_cancel_fields)}")
        print(f"  Common   : {sorted(dev_cancel_fields & prod_cancel_fields)}")
    else:
        print("⚠️  Could not compare DEV vs PROD (one or both missing).")

    # Serialise results to JSON (convert sets to lists)
    output_file = "policy_data_analysis.json"
    serialisable: dict[str, dict] = {}
    for env, data in results.items():
        serialisable[env] = {
            "payment_samples": data["payment_samples"],
            "payment_fields": {k: sorted(list(v)) for k, v in data["payment_fields"].items()},
            "cancellation_samples": data["cancellation_samples"],
            "cancellation_fields": {k: sorted(list(v)) for k, v in data["cancellation_fields"].items()},
            "payment_count": data["payment_count"],
            "cancellation_count": data["cancellation_count"],
        }

    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(serialisable, f, indent=2, ensure_ascii=False)
        print(f"\n✅ Detailed results saved to: {output_file}")
    except Exception as e:
        print(f"⚠️  Could not write {output_file}: {e}")

    return serialisable


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("PAYMENT & CANCELLATION DATA ANALYSIS")
    print("=" * 80)
    print("\nThis script analyzes actual Payment and Cancellation data")
    print("from both DEV and PROD Google Sheets to understand the")
    print("data structure for AI analysis improvements.\n")

    analyze_payment_cancellation_data()

    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80 + "\n")


