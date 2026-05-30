const { simulateRuntime } = require("./pipeline/runtimeSimulator");
const express = require("express");
const cors = require("cors");

const { extractIntent } = require("./pipeline/intentExtractor");
const { designSystem } = require("./pipeline/systemDesigner");
const { generateSchema } = require("./pipeline/schemaGenerator");
const { validateSchema } = require("./pipeline/validator");
const { repairSchema } = require("./pipeline/repairEngine");

const app = express();

app.use(cors());
app.use(express.json());

app.get("/", (req, res) => {
  res.json({
    message: "AI Compiler System Running"
  });
});

app.post("/compile", (req, res) => {

  const { prompt } = req.body;

  const intent = extractIntent(prompt);

  const design = designSystem(intent);

  let schema = generateSchema(design);

  const validation = validateSchema(schema);
  const runtime = simulateRuntime(schema);

  if (!validation.valid) {
    schema = repairSchema(schema);
  }

  res.json({
    intent,
    design,
    schema,
    validation,
    runtime,
  });

});

app.listen(5000, () => {
  console.log("Server running on port 5000");
});