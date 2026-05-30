function extractIntent(prompt) {

  const lowerPrompt = prompt.toLowerCase();

  let appType = "general";

  if (lowerPrompt.includes("crm")) {
    appType = "crm";
  }
  else if (
    lowerPrompt.includes("ecommerce") ||
    lowerPrompt.includes("e-commerce")
  ) {
    appType = "ecommerce";
  }
  else if (
    lowerPrompt.includes("food")
  ) {
    appType = "food-delivery";
  }

  const features = [];

  if (lowerPrompt.includes("login")) {
    features.push("login");
  }

  if (lowerPrompt.includes("dashboard")) {
    features.push("dashboard");
  }

  if (lowerPrompt.includes("contacts")) {
    features.push("contacts");
  }

  if (lowerPrompt.includes("payment")) {
    features.push("payment");
  }

  const roles = [];

  if (lowerPrompt.includes("admin")) {
    roles.push("admin");
  }

  roles.push("user");

  return {
    rawPrompt: prompt,
    appType,
    features,
    roles,
  };
}

module.exports = {
  extractIntent,
};