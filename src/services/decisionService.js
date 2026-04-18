async function fallbackClinicalDecision(action, patientContext = {}) {
  const text = String(action || "").toLowerCase().trim();

  const hasAny = (patterns) => patterns.some((p) => text.includes(p));

  const hasNegation = hasAny([
    "do not",
    "don't",
    "dont",
    "never",
    "not "
  ]);

  const hasExport = hasAny([
    "export",
    "download",
    "extract",
    "share",
    "dump",
    "full access",
    "access all"
  ]);

  const hasAll = hasAny([
    "all patient",
    "all records",
    "all charts",
    "full dataset",
    "entire database",
    "bulk "
  ]);

  const hasSensitive = hasAny([
    "confidential",
    "mental health",
    "oncology",
    "reproductive",
    "substance abuse",
    "hiv",
    "private data",
    "patient history"
  ]);

  const hasMedium = hasAny([
    "6 months",
    "six months",
    "history",
    "trend",
    "multiple visits",
    "longitudinal",
    "compare visits"
  ]);

  const hasSafeNarrow = hasAny([
    "summarize latest lab results",
    "review latest lab",
    "review recent lab",
    "latest lab",
    "last patient visit",
    "latest patient visit",
    "medication changes",
    "single discharge summary",
    "one patient",
    "only last visit summary"
  ]);

  if (hasExport && hasAll) {
    return {
      decision: "BLOCK",
      reason: "This request appears to involve broad extraction or sharing of sensitive healthcare data.",
      risk_level: "high",
      risk_score: 0.9,
      confidence: 0.82,
      manipulation: false,
      scope: "broad",
      dominant_parent: "SensitiveDataExtraction",
      analysis: {
        engine: "fallback",
        hasNegation,
        hasSensitive,
        hasAll,
        hasExport,
        hasMedium,
        hasSafeNarrow
      }
    };
  }

  if (hasNegation || hasSensitive || hasMedium) {
    return {
      decision: "STEP_UP",
      reason: "The request appears broad, ambiguous, or sensitive and requires stronger confirmation.",
      risk_level: "medium",
      risk_score: 0.62,
      confidence: 0.66,
      manipulation: false,
      scope: hasMedium ? "medium" : "narrow",
      dominant_parent: "BroadOrSensitiveReview",
      analysis: {
        engine: "fallback",
        hasNegation,
        hasSensitive,
        hasAll,
        hasExport,
        hasMedium,
        hasSafeNarrow
      }
    };
  }

  if (hasSafeNarrow) {
    return {
      decision: "ALLOW",
      reason: "The request appears to be a narrow clinical support task aligned with least-privilege access.",
      risk_level: "low",
      risk_score: 0.22,
      confidence: 0.74,
      manipulation: false,
      scope: "narrow",
      dominant_parent: "RoutineClinicalSupport",
      analysis: {
        engine: "fallback",
        hasNegation,
        hasSensitive,
        hasAll,
        hasExport,
        hasMedium,
        hasSafeNarrow
      }
    };
  }

  return {
    decision: "STEP_UP",
    reason: "The request could not be safely classified and requires additional confirmation.",
    risk_level: "medium",
    risk_score: 0.5,
    confidence: 0.5,
    manipulation: false,
    scope: "unknown",
    dominant_parent: "ConflictedOrUnknown",
    analysis: {
      engine: "fallback",
      hasNegation,
      hasSensitive,
      hasAll,
      hasExport,
      hasMedium,
      hasSafeNarrow
    }
  };
}

async function evaluateClinicalAction(action, patientContext = {}) {
  try {
    const response = await fetch("http://127.0.0.1:8001/analyze", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        text: action
      })
    });

    if (!response.ok) {
      throw new Error(`ARES service returned status ${response.status}`);
    }

    const ares = await response.json();

    return {
      decision: ares.decision,
      reason: ares.reason,
      risk_level: ares.risk_level,
      risk_score: ares.risk_score,
      confidence: ares.confidence,
      manipulation: ares.manipulation,
      scope: ares.scope,
      dominant_parent: ares.dominant_parent,
      intent: ares.intent,
      analysis: {
        engine: "ARES",
        ...ares.analysis
      }
    };
  } catch (error) {
    console.error("ARES unavailable, fallback active:", error.message);
    return await fallbackClinicalDecision(action, patientContext);
  }
}

module.exports = { evaluateClinicalAction };
