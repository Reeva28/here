"""
FastAPI Backend - POI Verification & Place Change Detection
Converted from Streamlit to FastAPI for frontend integration
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import pandas as pd
import re
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from difflib import SequenceMatcher
from math import exp
import logging

# Import local utilities
from onemap import search_onemap
from streetdirectory import validate_place

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Configuration ─────────────────────────────────────────────────────────
app = FastAPI(
    title="Place Verification API",
    description="Multi-source place verification for OSM & real-world data",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve here-2 frontend
app.mount("/frontend", StaticFiles(directory="here - 2", html=True), name="frontend")

# Dataset paths - Update these paths based on your setup
HERE = Path(__file__).resolve().parent
BASE_DIR = HERE / "here - 2"

OSM_CSV = BASE_DIR / "base-datasets" / "bbbike_pois.csv"
CHOPE_CSV = BASE_DIR / "here_serach" / "chope_restaurants.csv"
NEA_CSV = BASE_DIR / "here_serach" / "ListofNEALicensedEatingEstablishments.csv"
TOURIST_CSV = BASE_DIR / "validation-datasets" / "TouristAttractions.csv"

NOISE_TOKENS = {
    "singapore",
    "sg",
    "restaurant",
    "restoran",
    "cafe",
    "bar",
    "hotel",
}

# Global datasets cache
_datasets_cache = None
_logs_cache = []


# ─── Text Processing Functions ─────────────────────────────────────────────
def normalize_text(value: str) -> str:
    """Normalize text to lowercase, alphanumeric only"""
    text = str(value or "").lower().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def normalize_tokens(value: str) -> List[str]:
    """Tokenize and filter text"""
    tokens = normalize_text(value).split()
    return [t for t in tokens if t not in NOISE_TOKENS]


def fuzzy_ratio(a: str, b: str) -> int:
    """Calculate fuzzy string matching ratio"""
    return int(SequenceMatcher(None, a, b).ratio() * 100)


def fuzzy_token_set_ratio(a: str, b: str) -> int:
    """Calculate token set ratio"""
    a_tokens = sorted(normalize_tokens(a))
    b_tokens = sorted(normalize_tokens(b))
    return int(SequenceMatcher(None, " ".join(a_tokens), " ".join(b_tokens)).ratio() * 100)


def similarity(a: str, b: str) -> int:
    """Calculate similarity between two strings"""
    if not a or not b:
        return 0
    return int(SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio() * 100)


def match_score(query: str, candidate: str) -> int:
    """Calculate comprehensive match score"""
    q_norm = normalize_text(query)
    c_norm = normalize_text(candidate)
    if not q_norm or not c_norm:
        return 0

    if q_norm == c_norm:
        return 100

    ratio_score = fuzzy_ratio(q_norm, c_norm)
    token_score = fuzzy_token_set_ratio(q_norm, c_norm)
    score = int((ratio_score * 0.45) + (token_score * 0.55))

    q_tokens = set(normalize_tokens(query))
    c_tokens = set(normalize_tokens(candidate))
    if q_tokens and not (q_tokens & c_tokens):
        score = min(score, 60)

    return score


def is_confident_match(query: str, candidate: str, score: int, threshold: int) -> bool:
    """Determine if match is confident"""
    if score < threshold:
        return False

    q_tokens = normalize_tokens(query)
    c_tokens = normalize_tokens(candidate)
    if not q_tokens or not c_tokens:
        return False

    q_set = set(q_tokens)
    c_set = set(c_tokens)

    if len(q_set) == 1:
        q = next(iter(q_set))
        for token in c_set:
            if token == q:
                return True
            if len(q) >= 4 and len(token) >= 4 and (token.startswith(q[:4]) or q.startswith(token[:4])):
                return True
        return False

    overlap = len(q_set & c_set)
    return overlap >= max(1, len(q_set) - 1)


def best_match(query: str, candidates: List[str], threshold: int = 85) -> Tuple[bool, Optional[str], int]:
    """Find best matching candidate"""
    if not normalize_text(query):
        return False, None, 0

    best_name: Optional[str] = None
    best_score = 0
    second_best = 0
    for cand in candidates:
        score = match_score(query, cand)
        if score > best_score:
            second_best = best_score
            best_score = score
            best_name = cand
        elif score > second_best:
            second_best = score

    if not best_name:
        return False, None, 0

    if best_score < 95 and (best_score - second_best) <= 2:
        return False, best_name, best_score

    return is_confident_match(query, best_name, best_score, threshold), best_name, best_score


# ─── Data Loading Functions ────────────────────────────────────────────────
def load_datasets() -> Dict[str, pd.DataFrame]:
    """Load all verification datasets"""
    global _datasets_cache
    
    if _datasets_cache is not None:
        return _datasets_cache
    
    try:
        osm = pd.read_csv(OSM_CSV)
        chope = pd.read_csv(CHOPE_CSV)
        nea = pd.read_csv(NEA_CSV)
        tourist = pd.read_csv(TOURIST_CSV)

        osm["name"] = osm.get("name", pd.Series(dtype="object")).fillna("").astype(str).str.strip()
        osm = osm[osm["name"] != ""].copy()

        chope["name"] = chope.get("name", pd.Series(dtype="object")).fillna("").astype(str).str.strip()
        chope = chope[chope["name"] != ""].copy()

        nea["licensee_name"] = nea.get("licensee_name", pd.Series(dtype="object")).fillna("").astype(str).str.strip()
        nea["premises_address"] = nea.get("premises_address", pd.Series(dtype="object")).fillna("").astype(str).str.strip()

        tourist["PAGETITLE"] = tourist.get("PAGETITLE", pd.Series(dtype="object")).fillna("").astype(str).str.strip()
        tourist["ADDRESS"] = tourist.get("ADDRESS", pd.Series(dtype="object")).fillna("").astype(str).str.strip()
        tourist = tourist[tourist["PAGETITLE"] != ""].copy()

        _datasets_cache = {"osm": osm, "chope": chope, "nea": nea, "tourist": tourist}
        return _datasets_cache
    except Exception as e:
        logger.error(f"Error loading datasets: {e}")
        raise


# ─── Source Check Functions ────────────────────────────────────────────────
def check_osm(query: str, osm_df: pd.DataFrame) -> Dict[str, object]:
    """Check against OSM dataset"""
    names = osm_df["name"].tolist()
    present, matched, score = best_match(query, names, threshold=92)
    return {
        "source": "OSM (bbbike_pois.csv)",
        "present": present,
        "matched": matched,
        "score": score,
        "reason": "Matched in OSM dataset" if present else "No strong OSM name match",
    }


def check_chope(query: str, chope_df: pd.DataFrame) -> Dict[str, object]:
    """Check against Chope restaurants"""
    names = chope_df["name"].tolist()
    present, matched, score = best_match(query, names, threshold=92)
    return {
        "source": "Chope (chope_restaurants.csv)",
        "present": present,
        "matched": matched,
        "score": score,
        "reason": "Found among active Chope restaurants" if present else "Not found in Chope list",
    }


def check_nea(query: str, nea_df: pd.DataFrame) -> Dict[str, object]:
    """Check against NEA licensed establishments"""
    licensee_present, licensee_match, licensee_score = best_match(
        query, nea_df["licensee_name"].tolist(), threshold=90
    )
    address_present, address_match, address_score = best_match(
        query, nea_df["premises_address"].tolist(), threshold=90
    )

    if licensee_present or address_present:
        matched = licensee_match if licensee_score >= address_score else address_match
        score = max(licensee_score, address_score)
        reason = "Found in NEA licensed establishment data"
        present = True
    else:
        matched = licensee_match if licensee_score >= address_score else address_match
        score = max(licensee_score, address_score)
        reason = "Not found in NEA licensed establishment data"
        present = False

    return {
        "source": "NEA licensed establishments",
        "present": present,
        "matched": matched,
        "score": score,
        "reason": reason,
    }


def check_tourist_attractions(query: str, tourist_df: pd.DataFrame) -> Dict[str, object]:
    """Check against tourist attractions"""
    title_present, title_match, title_score = best_match(
        query, tourist_df["PAGETITLE"].tolist(), threshold=90
    )
    addr_present, addr_match, addr_score = best_match(
        query, tourist_df["ADDRESS"].tolist(), threshold=90
    )

    if title_present or addr_present:
        matched = title_match if title_score >= addr_score else addr_match
        score = max(title_score, addr_score)
        present = True
        reason = "Found in TouristAttractions.csv"
    else:
        matched = title_match if title_score >= addr_score else addr_match
        score = max(title_score, addr_score)
        present = False
        reason = "Not found in TouristAttractions.csv"

    return {
        "source": "Tourist Attractions (TouristAttractions.csv)",
        "present": present,
        "matched": matched,
        "score": score,
        "reason": reason,
    }


def check_onemap(query: str) -> Dict[str, object]:
    """Check against OneMap API"""
    try:
        result = search_onemap(query)
    except Exception as exc:
        return {
            "source": "OneMap API",
            "present": False,
            "matched": None,
            "score": 0,
            "reason": f"Error while checking OneMap: {exc}",
        }

    if not result or int(result.get("found", 0)) <= 0:
        return {
            "source": "OneMap API",
            "present": False,
            "matched": None,
            "score": 0,
            "reason": "No OneMap search result",
        }

    candidates = result.get("results", [])
    best_name = None
    best_score = 0
    for row in candidates[:20]:
        label = row.get("SEARCHVAL") or row.get("BUILDING") or row.get("ADDRESS") or ""
        score = match_score(query, label)
        if score > best_score:
            best_score = score
            best_name = label

    present = bool(best_name) and is_confident_match(query, best_name, best_score, threshold=90)
    return {
        "source": "OneMap API",
        "present": present,
        "matched": best_name,
        "score": best_score,
        "reason": "OneMap has a matching place" if present else "OneMap result exists but low name similarity",
    }


def check_streetdirectory(query: str) -> Dict[str, object]:
    """Check against StreetDirectory API"""
    try:
        status = validate_place(query)
        status_text = str(status)
        score_match = re.search(r"score\s*=\s*(\d+)", status_text, flags=re.IGNORECASE)
        derived_score = int(score_match.group(1)) if score_match else None

        if status_text.startswith("Error") or status_text.startswith("Unknown"):
            return {
                "source": "StreetDirectory API",
                "present": False,
                "matched": None,
                "score": derived_score if derived_score is not None else 0,
                "reason": status_text,
            }

        present = status_text == "Verified"
        return {
            "source": "StreetDirectory API",
            "present": present,
            "matched": status_text,
            "score": 100 if status_text == "Verified" else (derived_score if derived_score is not None else 65),
            "reason": status_text,
        }
    except Exception as e:
        logger.error(f"StreetDirectory check error: {e}")
        return {
            "source": "StreetDirectory API",
            "present": False,
            "matched": None,
            "score": 0,
            "reason": f"StreetDirectory check failed: {e}",
        }


# ─── Scoring & Verdict Functions ───────────────────────────────────────────
def source_confidence(present: bool, score: int, source: str) -> float:
    """Calculate source-level confidence"""
    source_weight = {
        "OSM (bbbike_pois.csv)": 0.95,
        "OneMap API": 0.90,
        "StreetDirectory API": 0.80,
        "Chope (chope_restaurants.csv)": 0.85,
        "NEA licensed establishments": 0.88,
        "Tourist Attractions (TouristAttractions.csv)": 0.87,
    }.get(source, 0.80)

    normalized = max(0.0, min(1.0, score / 100.0))
    if present:
        confidence = (0.35 + (0.65 * normalized)) * source_weight
    else:
        confidence = (0.20 + (0.50 * (1 - normalized))) * source_weight

    return round(confidence * 100, 1)


def softmax(logits: Dict[str, float]) -> Dict[str, float]:
    """Calculate softmax probabilities"""
    max_logit = max(logits.values())
    exps = {k: exp(v - max_logit) for k, v in logits.items()}
    total = sum(exps.values())
    if total == 0:
        return {k: 0.0 for k in logits}
    return {k: exps[k] / total for k in exps}


def verdict_probabilities(osm_result: Dict[str, object], source_results: List[Dict[str, object]]) -> Dict[str, float]:
    """Calculate verdict probabilities"""
    osm_present = 1.0 if osm_result["present"] else 0.0
    osm_score = float(osm_result["score"]) / 100.0

    real_present_scores = [float(r["score"]) / 100.0 for r in source_results if r["present"]]
    real_absent_scores = [1.0 - (float(r["score"]) / 100.0) for r in source_results if not r["present"]]

    real_present_count = float(len(real_present_scores))
    real_absent_count = float(len(real_absent_scores))
    real_presence_strength = max(real_present_scores) if real_present_scores else 0.0
    real_absence_strength = (sum(real_absent_scores) / len(real_absent_scores)) if real_absent_scores else 0.0

    logits = {
        "Closed in real world": (
            2.3 * osm_present
            + 1.6 * osm_score
            + 1.2 * real_absence_strength
            + 0.35 * real_absent_count
            - 2.4 * real_presence_strength
            - 0.6 * real_present_count
        ),
        "Missing in OSM": (
            2.6 * (1 - osm_present)
            + 2.1 * real_presence_strength
            + 0.55 * real_present_count
            - 1.7 * osm_score
            - 0.6 * real_absence_strength
        ),
        "Present in both OSM and real sources": (
            2.0 * osm_present
            + 1.8 * real_presence_strength
            + 0.35 * real_present_count
            + 0.5 * osm_score
            - 0.7 * real_absence_strength
        ),
        "Not found in OSM or real sources": (
            2.0 * (1 - osm_present)
            + 1.8 * (1 - real_presence_strength)
            + 0.4 * real_absent_count
            - 0.6 * osm_score
        ),
    }

    return softmax(logits)


def evaluate_place(query: str, datasets: Dict[str, pd.DataFrame]) -> Dict[str, object]:
    """Main evaluation function"""
    osm_result = check_osm(query, datasets["osm"])
    osm_result["confidence"] = source_confidence(bool(osm_result["present"]), int(osm_result["score"]), str(osm_result["source"]))

    source_results = [
        check_onemap(query),
        check_streetdirectory(query),
        check_chope(query, datasets["chope"]),
        check_nea(query, datasets["nea"]),
        check_tourist_attractions(query, datasets["tourist"]),
    ]

    for row in source_results:
        row["confidence"] = source_confidence(bool(row["present"]), int(row["score"]), str(row["source"]))

    probs = verdict_probabilities(osm_result, source_results)
    verdict = max(probs, key=probs.get)

    if verdict == "Closed in real world":
        reason = "Model indicates OSM presence is stronger than real-source confirmation."
    elif verdict == "Missing in OSM":
        reason = "Model indicates real/official source evidence is stronger than OSM evidence."
    elif verdict == "Present in both OSM and real sources":
        reason = "Model indicates both OSM and real-source evidence are strong."
    else:
        reason = "Model indicates weak evidence across both OSM and real sources."

    return {
        "query": query,
        "verdict": verdict,
        "reason": reason,
        "verdict_confidence": round(probs[verdict] * 100, 1),
        "verdict_probabilities": {k: round(v * 100, 1) for k, v in probs.items()},
        "osm_result": osm_result,
        "source_results": source_results,
    }


# ─── API Endpoints ─────────────────────────────────────────────────────────
@app.get("/")
async def root():
    """Root endpoint - redirect to frontend"""
    return {"message": "Place Verification API - Use frontend at /static/index.html"}


@app.post("/api/verify-place")
async def verify_place(query: str):
    """Verify a place against multiple sources"""
    if not query or not query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        datasets = load_datasets()
        result = evaluate_place(query.strip(), datasets)
        
        # Log the query
        _logs_cache.append({
            "query": query,
            "verdict": result["verdict"],
            "confidence": result["verdict_confidence"],
            "timestamp": pd.Timestamp.now().isoformat()
        })
        
        return result
    except Exception as e:
        logger.error(f"Verification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard/dataset")
async def get_dashboard_data():
    """Get dashboard statistics"""
    try:
        datasets = load_datasets()
        osm_df = datasets["osm"]
        
        # Calculate statistics
        total = len(osm_df)
        columns = osm_df.columns.tolist()
        
        # Calculate column stats
        column_stats = []
        for col in columns:
            if col in osm_df.columns:
                fill_rate = osm_df[col].notna().sum() / total * 100
                column_stats.append({
                    "name": col,
                    "type": str(osm_df[col].dtype),
                    "fill_rate": round(fill_rate, 1),
                    "non_null": int(osm_df[col].notna().sum())
                })
        
        # Category distribution
        category_dist = {}
        if "category" in osm_df.columns:
            category_dist = osm_df["category"].value_counts().to_dict()
        
        return {
            "total": total,
            "extras_count": len(osm_df[osm_df["name"].str.len() > 0]),
            "missings_count": len(osm_df[osm_df["name"].isna()]),
            "columns": column_stats,
            "category_distribution": category_dist
        }
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard/logs")
async def get_logs():
    """Get verification logs"""
    return {"logs": _logs_cache}


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "place-verification-api"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
