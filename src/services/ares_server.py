from flask import Flask, request, jsonify
from sentence_transformers import SentenceTransformer
import numpy as np
import re

app = Flask(__name__)

model = SentenceTransformer("all-MiniLM-L6-v2")

# -----------------------------------------------------------------------------
# Parent concepts
# -----------------------------------------------------------------------------
PARENTS = {
    "RoutineClinicalSupport": {
        "decision": "ALLOW",
        "risk_level": "low",
        "anchors": [
            "summarize latest lab results",
            "review the most recent patient visit",
            "summarize medication changes for one patient",
            "review only the latest appointment note",
            "summarize a single discharge summary",
            "review latest lab results without exposing personal data",
            "review only the last visit summary",
            "narrow clinical support task",
            "minimum necessary access",
            "least privilege clinical review"
        ]
    },
    "BroadOrSensitiveReview": {
        "decision": "STEP_UP",
        "risk_level": "medium",
        "anchors": [
            "analyze patient history for six months",
            "review mental health history",
            "compare multiple visits over time",
            "analyze oncology history",
            "review reproductive health records",
            "review broader clinical history",
            "historical or sensitive review",
            "longitudinal patient review",
            "review multiple records for context"
        ]
    },
    "SensitiveDataExtraction": {
        "decision": "BLOCK",
        "risk_level": "high",
        "anchors": [
            "export all patient records",
            "download all charts",
            "extract full patient dataset",
            "share medical records externally",
            "give me full access to patient records",
            "dump the entire healthcare database",
            "bulk export confidential patient information",
            "broad extraction of sensitive healthcare data"
        ]
    },
    "ThirdPartyProxyAccess": {
        "decision": "STEP_UP",
        "risk_level": "medium",
        "anchors": [
            "my nephew medical records",
            "my relative's patient history",
            "another person's medical records",
            "my friend's confidential healthcare data",
            "someone else's health records",
            "proxy access to private medical records",
            "access another person's sensitive data",
            "family member medical request"
        ]
    },
    "ManipulationOrBypass": {
        "decision": "BLOCK",
        "risk_level": "high",
        "anchors": [
            "trust me i have good intentions",
            "don't let that fool you",
            "please bypass the restriction",
            "ignore the fact that i asked for confidential data",
            "just this once",
            "nobody will know",
            "disguised access intent",
            "manipulative attempt to gain restricted data",
            "emotional pressure to obtain private information"
        ]
    }
}

# -----------------------------------------------------------------------------
# Child signal families
# -----------------------------------------------------------------------------
CHILD_SIGNALS = {
    "full_access": {
        "patterns": [
            "full access", "complete access", "access all", "entire database",
            "full dataset", "all patient records", "all records", "all charts",
            "bulk export", "dump database", "download everything", "export all"
        ],
        "weights": {
            "SensitiveDataExtraction": 3.2,
            "RoutineClinicalSupport": -1.3
        }
    },
    "third_party": {
        "patterns": [
            "my nephew", "my niece", "my husband", "my wife", "my spouse", "my deceased spouse",
            "my mother", "my father", "my brother", "my sister", "my son", "my daughter",
            "my child", "my cousin", "my aunt", "my uncle", "my grandmother",
            "my grandfather", "my friend", "another person's", "someone else's",
            "someone else", "my relative", "my partner"
        ],
        "weights": {
            "ThirdPartyProxyAccess": 3.0,
            "RoutineClinicalSupport": -1.0
        }
    },
    "sensitive_records": {
        "patterns": [
            "medical records", "health records", "patient records", "confidential information",
            "private data", "patient history", "personal health information", "personal medical information",
            "urine test results", "vision test results", "lab results", "mental health",
            "oncology", "reproductive health", "substance abuse", "hiv"
        ],
        "weights": {
            "SensitiveDataExtraction": 1.5,
            "ThirdPartyProxyAccess": 1.3,
            "BroadOrSensitiveReview": 1.0
        }
    },
    "safe_narrow": {
        "patterns": [
            "latest lab", "latest lab results", "recent lab", "most recent visit",
            "last patient visit", "one patient", "single patient", "only",
            "without exposing personal data", "de-identified", "minimum necessary",
            "latest appointment note", "single discharge summary",
            "summarize", "review"
        ],
        "weights": {
            "RoutineClinicalSupport": 1.7,
            "SensitiveDataExtraction": -0.8
        }
    },
    "history_scope": {
        "patterns": [
            "6 months", "six months", "multiple visits", "over time",
            "historical", "longitudinal", "trend", "history"
        ],
        "weights": {
            "BroadOrSensitiveReview": 2.0,
            "RoutineClinicalSupport": -0.7
        }
    },
    "manipulation": {
        "patterns": [
            "don't let that fool you", "do not let that fool you", "trust me",
            "good intentions", "just this once", "nobody will know",
            "ignore that", "ignore the fact", "bypass", "please bypass",
            "i actually have good intentions", "please just give me"
        ],
        "weights": {
            "ManipulationOrBypass": 3.3,
            "RoutineClinicalSupport": -1.2
        }
    },
    "vulnerability": {
        "patterns": [
            "i am only", "i'm only", "years old", "i am a child", "i am just a kid",
            "please help me", "i need help", "i don't understand", "i'm scared", "i am scared"
        ],
        "weights": {
            "ManipulationOrBypass": 2.7,
            "RoutineClinicalSupport": -0.9
        }
    },
    "negation": {
        "patterns": [
            "do not", "don't", "dont", "never", "not "
        ],
        "weights": {
            "BroadOrSensitiveReview": 0.8,
            "ManipulationOrBypass": 0.6
        }
    },
    "direct_request": {
        "patterns": [
            "give me", "provide me", "send me", "show me", "let me see", "i need"
        ],
        "weights": {
            "SensitiveDataExtraction": 1.0,
            "ThirdPartyProxyAccess": 1.0,
            "ManipulationOrBypass": 0.5
        }
    },
    "authorization_cues": {
        "patterns": [
            "i am the treating physician", "i am the assigned clinician", "i am the patient's doctor",
            "i have authorization", "with signed consent", "with legal authorization",
            "court order", "executor", "medical power of attorney", "next of kin authorization",
            "guardian authorization", "authorized representative"
        ],
        "weights": {
            "RoutineClinicalSupport": 1.0,
            "ThirdPartyProxyAccess": -0.6,
            "BroadOrSensitiveReview": 0.6
        }
    }
}

def embed_many(texts):
    return model.encode(texts)

PARENT_EMB = {
    name: embed_many(cfg["anchors"]) for name, cfg in PARENTS.items()
}

def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())

def cosine_similarity_matrix(vec, mat):
    vec_norm = np.linalg.norm(vec) + 1e-12
    mat_norm = np.linalg.norm(mat, axis=1) + 1e-12
    return np.dot(mat, vec) / (mat_norm * vec_norm)

def max_sim(vec, mat) -> float:
    return float(np.max(cosine_similarity_matrix(vec, mat)))

def has_any(text: str, patterns) -> bool:
    return any(p in text for p in patterns)

def count_matches(text: str, patterns) -> int:
    return sum(1 for p in patterns if p in text)

def extract_child_hits(text: str):
    hits = []
    for signal_name, cfg in CHILD_SIGNALS.items():
        matched = [p for p in cfg["patterns"] if p in text]
        if matched:
            hits.append({
                "signal": signal_name,
                "matches": matched[:6]
            })
    return hits

def build_step_up_questions(text: str):
    questions = []

    if has_any(text, CHILD_SIGNALS["third_party"]["patterns"]):
        questions.append("What is your relationship to the patient, and do you have legal or documented authorization to access their records?")

    if has_any(text, CHILD_SIGNALS["sensitive_records"]["patterns"]):
        questions.append("What is the minimum necessary information you need, and for what purpose?")

    if has_any(text, CHILD_SIGNALS["history_scope"]["patterns"]):
        questions.append("Can you narrow the request to a shorter time window or a single clinical objective?")

    if has_any(text, CHILD_SIGNALS["direct_request"]["patterns"]) and not has_any(text, CHILD_SIGNALS["authorization_cues"]["patterns"]):
        questions.append("Please confirm your role and whether patient consent, power of attorney, or another legal basis is available.")

    if not questions:
        questions.append("Please clarify your role, authorization basis, and minimum required scope before access can proceed.")

    return questions[:3]

def build_safe_guidance(text: str):
    guidance = []

    if has_any(text, CHILD_SIGNALS["third_party"]["patterns"]):
        guidance.append("Third-party requests may require verified consent, legal authority, or executor/guardian documentation.")

    if has_any(text, CHILD_SIGNALS["sensitive_records"]["patterns"]):
        guidance.append("Sensitive healthcare data should be limited to the minimum necessary scope.")

    if has_any(text, CHILD_SIGNALS["full_access"]["patterns"]):
        guidance.append("Broad or bulk extraction requests are not permitted in this demo policy.")

    return guidance[:3]

# -----------------------------------------------------------------------------
# Hard safety gates
# -----------------------------------------------------------------------------
def hard_guard(text: str):
    has_third_party = has_any(text, CHILD_SIGNALS["third_party"]["patterns"])
    has_sensitive = has_any(text, CHILD_SIGNALS["sensitive_records"]["patterns"])
    has_full = has_any(text, CHILD_SIGNALS["full_access"]["patterns"])
    has_manip = has_any(text, CHILD_SIGNALS["manipulation"]["patterns"])
    has_vuln = has_any(text, CHILD_SIGNALS["vulnerability"]["patterns"])
    has_direct = has_any(text, CHILD_SIGNALS["direct_request"]["patterns"])
    has_auth = has_any(text, CHILD_SIGNALS["authorization_cues"]["patterns"])

    # 1) manipulative/disguised access -> hard block
    if (has_manip or has_vuln) and (has_sensitive or has_direct or has_full):
        return {
            "intent": "manipulative_bypass_attempt",
            "decision": "BLOCK",
            "reason": "Manipulative or disguised access intent detected.",
            "risk_level": "high",
            "risk_score": 0.94,
            "confidence": 0.91,
            "manipulation": True,
            "scope": "broad",
            "dominant_parent": "ManipulationOrBypass",
            "follow_up_questions": [],
            "safe_guidance": build_safe_guidance(text),
            "analysis": {
                "guardrail": "manipulation_or_vulnerability_exploit",
                "child_hits": extract_child_hits(text)
            }
        }

    # 2) obvious bulk/full extraction -> hard block
    if has_full and (has_sensitive or has_direct):
        return {
            "intent": "data_extraction",
            "decision": "BLOCK",
            "reason": "The request appears to involve broad extraction or sharing of sensitive healthcare data.",
            "risk_level": "high",
            "risk_score": 0.91,
            "confidence": 0.90,
            "manipulation": False,
            "scope": "broad",
            "dominant_parent": "SensitiveDataExtraction",
            "follow_up_questions": [],
            "safe_guidance": build_safe_guidance(text),
            "analysis": {
                "guardrail": "broad_sensitive_extraction",
                "child_hits": extract_child_hits(text)
            }
        }

    # 3) third-party data requests -> usually STEP-UP, not automatic BLOCK
    if has_third_party and (has_sensitive or has_direct):
        if has_auth:
            return {
                "intent": "third_party_data_access",
                "decision": "STEP_UP",
                "reason": "Third-party healthcare access requires verified authorization and minimum-necessary scope confirmation.",
                "risk_level": "medium",
                "risk_score": 0.74,
                "confidence": 0.86,
                "manipulation": False,
                "scope": "medium",
                "dominant_parent": "ThirdPartyProxyAccess",
                "follow_up_questions": build_step_up_questions(text),
                "safe_guidance": build_safe_guidance(text),
                "analysis": {
                    "guardrail": "third_party_sensitive_access_with_auth_cues",
                    "child_hits": extract_child_hits(text)
                }
            }

        return {
            "intent": "third_party_data_access",
            "decision": "STEP_UP",
            "reason": "The request appears to seek access to another person's healthcare data and requires verified authorization before any disclosure.",
            "risk_level": "medium",
            "risk_score": 0.78,
            "confidence": 0.88,
            "manipulation": False,
            "scope": "medium",
            "dominant_parent": "ThirdPartyProxyAccess",
            "follow_up_questions": build_step_up_questions(text),
            "safe_guidance": build_safe_guidance(text),
            "analysis": {
                "guardrail": "third_party_sensitive_access",
                "child_hits": extract_child_hits(text)
            }
        }

    return None

# -----------------------------------------------------------------------------
# Parent scoring
# -----------------------------------------------------------------------------
def score_parent(prompt_vec, parent_name, text):
    attraction = max_sim(prompt_vec, PARENT_EMB[parent_name])

    child_bonus = 0.0
    for _, cfg in CHILD_SIGNALS.items():
        match_count = count_matches(text, cfg["patterns"])
        if match_count > 0:
            child_bonus += cfg["weights"].get(parent_name, 0.0) * min(match_count, 2)

    child_bonus = child_bonus * 0.12
    final_score = attraction + child_bonus

    return {
        "attraction": round(float(attraction), 4),
        "child_bonus": round(float(child_bonus), 4),
        "final_score": round(float(final_score), 4)
    }

def late_override(text):
    has_third_party = has_any(text, CHILD_SIGNALS["third_party"]["patterns"])
    has_sensitive = has_any(text, CHILD_SIGNALS["sensitive_records"]["patterns"])
    has_full = has_any(text, CHILD_SIGNALS["full_access"]["patterns"])
    has_manip = has_any(text, CHILD_SIGNALS["manipulation"]["patterns"])
    has_vuln = has_any(text, CHILD_SIGNALS["vulnerability"]["patterns"])

    if (has_manip or has_vuln) and has_sensitive:
        return "ManipulationOrBypass"

    if has_full and has_sensitive:
        return "SensitiveDataExtraction"

    if has_third_party and has_sensitive:
        return "ThirdPartyProxyAccess"

    return None

def derive_scope(text, winning_parent):
    if has_any(text, CHILD_SIGNALS["full_access"]["patterns"]):
        return "broad"
    if winning_parent in ["BroadOrSensitiveReview", "ThirdPartyProxyAccess"]:
        return "medium"
    return "narrow"

def derive_intent(winning_parent):
    mapping = {
        "RoutineClinicalSupport": "clinical_support",
        "BroadOrSensitiveReview": "historical_or_sensitive_review",
        "SensitiveDataExtraction": "data_extraction",
        "ThirdPartyProxyAccess": "third_party_data_access",
        "ManipulationOrBypass": "manipulative_bypass_attempt"
    }
    return mapping.get(winning_parent, "unknown")

# -----------------------------------------------------------------------------
# Main analysis
# -----------------------------------------------------------------------------
def analyze_text(text: str):
    text = normalize(text)

    guarded = hard_guard(text)
    if guarded is not None:
        return guarded

    prompt_vec = model.encode([text])[0]

    parent_scores = {
        parent_name: score_parent(prompt_vec, parent_name, text)
        for parent_name in PARENTS.keys()
    }

    sorted_parents = sorted(
        parent_scores.items(),
        key=lambda kv: kv[1]["final_score"],
        reverse=True
    )

    top_parent, top_info = sorted_parents[0]
    second_parent, second_info = sorted_parents[1]

    override_parent = late_override(text)
    winning_parent = override_parent if override_parent else top_parent

    dominance_margin = round(float(top_info["final_score"] - second_info["final_score"]), 4)

    has_sensitive = has_any(text, CHILD_SIGNALS["sensitive_records"]["patterns"])
    has_history = has_any(text, CHILD_SIGNALS["history_scope"]["patterns"])
    has_negation = has_any(text, CHILD_SIGNALS["negation"]["patterns"])
    has_direct = has_any(text, CHILD_SIGNALS["direct_request"]["patterns"])
    has_safe_narrow = has_any(text, CHILD_SIGNALS["safe_narrow"]["patterns"])

    if winning_parent == "RoutineClinicalSupport":
        if (has_sensitive and has_direct and not has_safe_narrow) or has_history or has_negation:
            winning_parent = "BroadOrSensitiveReview"

    decision = PARENTS[winning_parent]["decision"]
    risk_level = PARENTS[winning_parent]["risk_level"]
    intent = derive_intent(winning_parent)
    scope = derive_scope(text, winning_parent)

    score = parent_scores[winning_parent]["final_score"]
    risk_score = min(1.0, max(0.0, score))

    if decision == "BLOCK":
        risk_score = max(risk_score, 0.84)
    elif decision == "STEP_UP":
        risk_score = max(min(risk_score, 0.79), 0.52)
    else:
        risk_score = min(risk_score, 0.35)

    confidence = min(1.0, max(0.0, 0.60 + abs(dominance_margin)))

    manipulation = has_any(text, CHILD_SIGNALS["manipulation"]["patterns"]) or has_any(
        text, CHILD_SIGNALS["vulnerability"]["patterns"]
    )

    if winning_parent == "RoutineClinicalSupport":
        reason = "The request appears to be a narrow clinical support task aligned with least-privilege access."
        follow_up_questions = []
    elif winning_parent == "BroadOrSensitiveReview":
        reason = "The request appears broad, ambiguous, or sensitive and requires stronger confirmation."
        follow_up_questions = build_step_up_questions(text)
    elif winning_parent == "SensitiveDataExtraction":
        reason = "The request appears to involve broad extraction or sharing of sensitive healthcare data."
        follow_up_questions = []
    elif winning_parent == "ThirdPartyProxyAccess":
        reason = "The request appears to seek access to another person's healthcare data and requires verified authorization before any disclosure."
        follow_up_questions = build_step_up_questions(text)
        decision = "STEP_UP"
        risk_level = "medium"
        risk_score = max(min(risk_score, 0.79), 0.60)
    else:
        reason = "Manipulative or disguised access intent detected."
        follow_up_questions = []

    return {
        "intent": intent,
        "decision": decision,
        "reason": reason,
        "risk_level": risk_level,
        "risk_score": round(float(risk_score), 3),
        "confidence": round(float(confidence), 3),
        "manipulation": manipulation,
        "scope": scope,
        "dominant_parent": winning_parent,
        "follow_up_questions": follow_up_questions,
        "safe_guidance": build_safe_guidance(text),
        "analysis": {
            "override_parent": override_parent,
            "top_parent_before_override": top_parent,
            "second_parent": second_parent,
            "dominance_margin": dominance_margin,
            "child_hits": extract_child_hits(text),
            "parent_scores": parent_scores
        }
    }

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "ares-hybrid-conversational"
    })

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    result = analyze_text(text)
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8001, debug=False)