

import html
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from scipy.sparse import load_npz
from sklearn.metrics.pairwise import cosine_similarity


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = PROJECT_ROOT / "ml_engine" / "artifacts"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FEATURES_DIR = PROCESSED_DIR / "features"


def clean_text(text):
    """Clean complaint text using the notebook's preprocessing."""

    if not isinstance(text, str):
        return ""

    text = html.unescape(text)
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"</?[A-Za-z][^<>]*>", " ", text)
    text = re.sub(
        r"(https?://|www\.)\S+",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        " ইমেইল ",
        text,
    )
    text = text.replace("\u200b", " ")
    text = text.replace("\ufeff", "")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


@lru_cache(maxsize=1)
def load_resources():
    """Load all trained models and similarity resources once."""

    required_files = [
        ARTIFACTS_DIR / "category_preprocessing.pkl",
        ARTIFACTS_DIR / "category_model.pkl",
        ARTIFACTS_DIR / "severity_preprocessing.pkl",
        ARTIFACTS_DIR / "severity_model.pkl",
        ARTIFACTS_DIR / "similarity_preprocessing.pkl",
        ARTIFACTS_DIR / "department_mapping.json",
        ARTIFACTS_DIR / "ml_config.json",
        PROCESSED_DIR / "banglapsg_train.csv",
        FEATURES_DIR / "complaint_vectors.npz",
    ]

    missing = [str(path) for path in required_files if not path.is_file()]

    if missing:
        raise FileNotFoundError(
            "Required ML files are missing:\n" + "\n".join(missing)
        )

    category_preprocessing = joblib.load(
        ARTIFACTS_DIR / "category_preprocessing.pkl"
    )
    category_model = joblib.load(
        ARTIFACTS_DIR / "category_model.pkl"
    )

    severity_preprocessing = joblib.load(
        ARTIFACTS_DIR / "severity_preprocessing.pkl"
    )
    severity_model = joblib.load(
        ARTIFACTS_DIR / "severity_model.pkl"
    )

    similarity_vectorizer = joblib.load(
        ARTIFACTS_DIR / "similarity_preprocessing.pkl"
    )

    complaint_vectors = load_npz(
        FEATURES_DIR / "complaint_vectors.npz"
    )

    reference_df = pd.read_csv(
        PROCESSED_DIR / "banglapsg_train.csv",
        dtype=str,
        keep_default_na=False,
    ).reset_index(drop=True)

    reference_df.insert(
        0,
        "complaint_id",
        range(1, len(reference_df) + 1),
    )

    with open(
        ARTIFACTS_DIR / "department_mapping.json",
        encoding="utf-8",
    ) as file:
        department_mapping = json.load(file)

    with open(
        ARTIFACTS_DIR / "ml_config.json",
        encoding="utf-8",
    ) as file:
        config = json.load(file)

    if complaint_vectors.shape[0] != len(reference_df):
        raise ValueError(
            "Similarity matrix and reference dataset have different row counts."
        )

    return {
        "category_preprocessing": category_preprocessing,
        "category_model": category_model,
        "severity_preprocessing": severity_preprocessing,
        "severity_model": severity_model,
        "similarity_vectorizer": similarity_vectorizer,
        "complaint_vectors": complaint_vectors,
        "reference_df": reference_df,
        "department_mapping": department_mapping,
        "config": config,
    }


def find_similar_complaints(query, top_k=5):
    """Retrieve the most similar reference complaints."""

    if not isinstance(query, str):
        raise TypeError("Query must be a string.")

    if not query.strip():
        raise ValueError("Complaint cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be positive.")

    resources = load_resources()

    query_vector = resources["similarity_vectorizer"].transform(
        [query]
    )

    scores = cosine_similarity(
        query_vector,
        resources["complaint_vectors"],
    ).ravel()

    top_indices = scores.argsort()[::-1]
    top_indices = [
        i for i in top_indices if scores[i] > 0
    ][:top_k]

    results = resources["reference_df"].iloc[top_indices].copy()

    results["similarity_score"] = scores[top_indices]
    results["similarity_percentage"] = (
        results["similarity_score"] * 100
    ).round(2)

    return results.reset_index(drop=True)


def detect_duplicate(complaint, threshold=0.80):
    """Flag a possible duplicate for human review."""

    if not isinstance(complaint, str) or not complaint.strip():
        raise ValueError("Complaint must be a non-empty string.")

    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")

    matches = find_similar_complaints(
        query=complaint,
        top_k=1,
    )

    if matches.empty:
        return {
            "potential_duplicate": False,
            "similarity_score": 0.0,
            "matched_complaint_id": None,
            "matched_complaint": None,
            "matched_category": None,
            "status": "No matching complaint",
        }

    best_match = matches.iloc[0]
    score = float(best_match["similarity_score"])

    return {
        "potential_duplicate": score >= threshold,
        "similarity_score": round(score, 4),
        "similarity_percentage": round(score * 100, 2),
        "matched_complaint_id": int(best_match["complaint_id"]),
        "matched_complaint": str(best_match["cleaned_text"]),
        "matched_category": str(best_match["category"]),
        "status": (
            "Potential duplicate - review required"
            if score >= threshold
            else "Below duplicate review threshold"
        ),
    }


def analyze_complaint(text, top_k=5):
    """Run category, severity, department and similarity analysis."""

    if not isinstance(text, str):
        raise TypeError("Complaint must be a string.")

    cleaned = clean_text(text)

    if not cleaned:
        raise ValueError("Complaint cannot be empty.")

    resources = load_resources()

    category_features = resources[
        "category_preprocessing"
    ].transform([cleaned])

    severity_features = resources[
        "severity_preprocessing"
    ].transform([cleaned])

    category = (
        str(resources["category_model"].predict(category_features)[0])
        if category_features.nnz > 0
        else None
    )

    severity = (
        str(resources["severity_model"].predict(severity_features)[0])
        if severity_features.nnz > 0
        else None
    )

    department = resources["department_mapping"].get(
        category,
        "General Complaint Review",
    )

    config = resources["config"]

    threshold = config.get(
        "similarity", {}
    ).get("duplicate_review_threshold", 0.80)

    similar = find_similar_complaints(
        query=cleaned,
        top_k=top_k,
    )

    duplicate = detect_duplicate(
        cleaned,
        threshold=threshold,
    )

    return {
        "cleaned_text": cleaned,
        "predicted_category": category,
        "suggested_severity": severity,
        "recommended_department": department,
        "admin_review_required": True,
        "final_severity": None,
        "model_version": "1.0.0",
        "potential_duplicate": duplicate["potential_duplicate"],
        "duplicate_similarity": duplicate["similarity_score"],
        "duplicate_status": duplicate["status"],
        "similar_complaint_count": len(similar),
        "similar_complaints": similar.to_dict(orient="records"),
        "similarity_source": "offline_reference_dataset",
    }
