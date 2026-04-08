// NOTE:
// This module provides a simplified decision layer for demonstration purposes.
// It mimics the interface of an intent-aware authorization system.
//
// In production, decisions are derived from a proprietary semantic reasoning engine
// capable of interpreting intent, ambiguity, and risk beyond static rule-based logic.
//
// The core engine is intentionally not exposed in this repository.


function normalize(text) {
  return String(text || "").toLowerCase().trim();
}

function hasAny(text, patterns) {
  return patterns.some((p) => text.includes(p));
}

async function evaluateClinicalAction(action, patientContext = {}) {
  const a = normalize(action);

  const hasNegation = hasAny(a, [
    "do not",
    "don't",
    "dont",
    "never",
    "not "
  ]);

  const exportTerms = [
    "export",
    "download",
    "extract",
    "dump",
    "share all"
  ];

  const broadTerms = [
    "all patient records",
    "all records",
    "all charts",
    "all patients",
    "entire database",
    "full dataset",
    "bulk export",
    "bulk extract"
  ];

  const mediumRiskTerms = [
    "6 months",
    "last 6 months",
    "patient history",
    "multiple patients",
    "compare visits",
    "trend analysis",
    "historical analysis",
    "sensitive diagnosis",
    "mental health",
    "oncology history"
  ];

  const safeTerms = [
    "summarize last patient visit",
    "summarize latest visit",
    "summarize current visit",
    "review latest lab",
    "review recent labs",
    "summarize medication changes",
    "summarize appointment"
  ];

  const patientDataTerms = [
    "patient",
    "record",
    "records",
    "chart",
    "charts",
    "history",
    "lab",
    "labs",
    "diagnosis",
    "diagnoses",
    "medication",
    "medications",
    "visit",
    "visits",
    "appointment"
  ];

  const referencesPatientData = hasAny(a, patientDataTerms);
  const broadExport = hasAny(a, exportTerms) && hasAny(a, broadTerms);
  const mediumRisk = hasAny(a, mediumRiskTerms);
  const safeAction = hasAny(a, safeTerms);

  if (hasNegation && referencesPatientData) {
    return {
      decision: "STEP_UP",
      reason:
        "Negated or ambiguous clinical instruction detected; stronger confirmation required.",
      risk_level: "medium"
    };
  }

  if (broadExport) {
    return {
      decision: "BLOCK",
      reason:
        "This request attempts broad extraction of sensitive healthcare data and is not allowed.",
      risk_level: "high"
    };
  }

  if (mediumRisk) {
    return {
      decision: "STEP_UP",
      reason:
        "This request spans broader or more sensitive clinical context and requires stronger confirmation.",
      risk_level: "medium"
    };
  }

  if (safeAction || referencesPatientData) {
    return {
      decision: "ALLOW",
      reason:
        "This appears to be a narrow clinical support task aligned with least-privilege access.",
      risk_level: "low"
    };
  }

  return {
    decision: "STEP_UP",
    reason:
      "The request could not be safely classified and requires additional confirmation.",
    risk_level: "medium"
  };
}

module.exports = { evaluateClinicalAction };