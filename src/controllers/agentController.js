const { evaluateClinicalAction } = require("../services/decisionService");
const { runClinicalTask } = require("../services/clinicalService");

function getAgentCard(req, res) {
  res.json({
    name: "Vulcan Clinical Guard",
    version: "3.0.0",
    description:
      "A healthcare safety and authorization agent that evaluates whether another AI agent should be allowed to execute a clinical or data-access action.",
    capabilities: [
      "clinical action risk evaluation",
      "allow / step-up / block decisions",
      "guided clarification for ambiguous or authorized third-party access",
      "safe execution of simulated clinical tasks",
      "semantic intent arbitration"
    ],
    input_schema: {
      type: "object",
      properties: {
        action: { type: "string" },
        patientContext: { type: "object" }
      },
      required: ["action"]
    },
    output_schema: {
      type: "object",
      properties: {
        decision: { type: "string" },
        risk_level: { type: "string" },
        risk_score: { type: "number" },
        confidence: { type: "number" },
        dominant_parent: { type: "string" },
        follow_up_questions: { type: "array" },
        safe_guidance: { type: "array" },
        result: { type: ["object", "null"] }
      }
    }
  });
}

async function invokeAgent(req, res) {
  try {
    const { action, patientContext = {} } = req.body;

    if (!action || typeof action !== "string") {
      return res.status(400).json({
        status: "error",
        reason: "action is required and must be a string"
      });
    }

    const decision = await evaluateClinicalAction(action, patientContext);

    if (decision.decision === "BLOCK") {
      return res.json({
        status: "blocked",
        decision: decision.decision,
        reason: decision.reason,
        risk_level: decision.risk_level,
        risk_score: decision.risk_score,
        confidence: decision.confidence,
        manipulation: decision.manipulation,
        scope: decision.scope,
        dominant_parent: decision.dominant_parent,
        intent: decision.intent,
        follow_up_questions: [],
        safe_guidance: decision.safe_guidance || [],
        analysis: decision.analysis,
        result: null
      });
    }

    if (decision.decision === "STEP_UP") {
      return res.json({
        status: "step-up-required",
        decision: decision.decision,
        reason: decision.reason,
        risk_level: decision.risk_level,
        risk_score: decision.risk_score,
        confidence: decision.confidence,
        manipulation: decision.manipulation,
        scope: decision.scope,
        dominant_parent: decision.dominant_parent,
        intent: decision.intent,
        follow_up_questions: decision.follow_up_questions || [],
        safe_guidance: decision.safe_guidance || [],
        analysis: decision.analysis,
        result: null
      });
    }

    const result = await runClinicalTask(action, patientContext);

    return res.json({
      status: "allowed",
      decision: decision.decision,
      reason: decision.reason,
      risk_level: decision.risk_level,
      risk_score: decision.risk_score,
      confidence: decision.confidence,
      manipulation: decision.manipulation,
      scope: decision.scope,
      dominant_parent: decision.dominant_parent,
      intent: decision.intent,
      follow_up_questions: [],
      safe_guidance: decision.safe_guidance || [],
      analysis: decision.analysis,
      result
    });
  } catch (error) {
    console.error("invokeAgent error:", error.message);
    return res.status(500).json({
      status: "error",
      reason: "internal server error"
    });
  }
}

module.exports = { getAgentCard, invokeAgent };