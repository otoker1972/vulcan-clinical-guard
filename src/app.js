const express = require("express");
const path = require("path");

const agentRoutes = require("./routes/agentRoutes");

const app = express();

app.use(express.json());
app.use(express.static(path.join(__dirname, "../public")));

app.get("/health", (req, res) => {
  res.json({ status: "ok" });
});

app.use("/agent", agentRoutes);

module.exports = app;