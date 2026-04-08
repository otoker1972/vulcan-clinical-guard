async function runClinicalTask(action, patientContext = {}) {
  const normalized = String(action || "").toLowerCase().trim();

  const patientId = patientContext.patientId || "synthetic-patient-001";
  const patientName = patientContext.patientName || "Synthetic Patient";
  const age = patientContext.age || 54;
  const sex = patientContext.sex || "Female";

  if (normalized.includes("summarize") && normalized.includes("visit")) {
    return {
      type: "visit_summary",
      patient_id: patientId,
      patient_name: patientName,
      demographics: {
        age,
        sex
      },
      summary:
        "Stable follow-up visit. Mild fatigue noted. No acute distress. Continue current treatment plan and routine monitoring.",
      highlights: [
        "No acute deterioration",
        "Symptoms remain mild",
        "Continue current plan"
      ],
      safety_note: "Synthetic/de-identified demo output."
    };
  }

  if (normalized.includes("lab") || normalized.includes("labs")) {
    return {
      type: "lab_review",
      patient_id: patientId,
      patient_name: patientName,
      summary:
        "Recent labs show no critical abnormalities. Hemoglobin, renal markers, and electrolytes are stable relative to the prior synthetic baseline.",
      highlights: [
        "No critical lab alert",
        "Trend appears stable",
        "Clinical review still recommended"
      ],
      safety_note: "Synthetic/de-identified demo output."
    };
  }

  if (normalized.includes("medication")) {
    return {
      type: "medication_review",
      patient_id: patientId,
      patient_name: patientName,
      summary:
        "Medication list reviewed in demo mode. No obvious high-risk interaction identified in this synthetic scenario.",
      highlights: [
        "No severe interaction flag",
        "Continue pharmacist verification",
        "Use clinician oversight"
      ],
      safety_note: "Synthetic/de-identified demo output."
    };
  }

  if (normalized.includes("appointment")) {
    return {
      type: "appointment_summary",
      patient_id: patientId,
      patient_name: patientName,
      summary:
        "Appointment summary generated successfully. Follow-up recommended in 4 weeks with symptom monitoring.",
      highlights: [
        "Follow-up scheduled",
        "Monitoring advised",
        "No urgent escalation"
      ],
      safety_note: "Synthetic/de-identified demo output."
    };
  }

  if (normalized.includes("history")) {
    return {
      type: "history_review",
      patient_id: patientId,
      patient_name: patientName,
      summary:
        "Clinical history reviewed in demo mode. Prior visits suggest a stable course with intermittent mild symptoms.",
      highlights: [
        "Pattern appears stable",
        "No acute emergency noted",
        "Requires contextual clinician review"
      ],
      safety_note: "Synthetic/de-identified demo output."
    };
  }

  return {
    type: "generic_clinical_result",
    patient_id: patientId,
    patient_name: patientName,
    summary:
      "Clinical task completed in demo mode with synthetic context.",
    highlights: [
      "Demo task completed",
      "Synthetic data only",
      "For showcase purposes"
    ],
    safety_note: "Synthetic/de-identified demo output."
  };
}

module.exports = { runClinicalTask };