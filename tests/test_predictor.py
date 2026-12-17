

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ml_engine.services.predictor import analyze_complaint


def main():
    complaint = (
        "আমাদের এলাকায় দীর্ঘদিন ধরে রাস্তার বাতি নষ্ট। "
        "রাতে চলাচল করতে অনেক সমস্যা হচ্ছে।"
    )

    print("\nTesting Nagorik Samadhan AI ML Engine...\n")

    result = analyze_complaint(complaint)

    print("Category:", result["predicted_category"])
    print("Suggested severity:", result["suggested_severity"])
    print("Department:", result["recommended_department"])
    print("Potential duplicate:", result["potential_duplicate"])
    print("Duplicate status:", result["duplicate_status"])
    print("Similar complaints:", result["similar_complaint_count"])

    print("\nML prediction test completed!")


if __name__ == "__main__":
    main()
