const express = require("express");
const { getAgentCard, invokeAgent } = require("../controllers/agentController");

const router = express.Router();

// A2A-style agent metadata
router.get("/card", getAgentCard);

// Main invoke endpoint
router.post("/invoke", invokeAgent);

module.exports = router;