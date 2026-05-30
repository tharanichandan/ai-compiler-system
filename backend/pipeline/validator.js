function validateSchema(schema) {

  const errors = [];

  if (!schema.ui) {
    errors.push("Missing UI");
  }

  if (!schema.database) {
    errors.push("Missing Database");
  }

  if (!schema.auth) {
    errors.push("Missing Auth");
  }

  if (
    schema.ui &&
    (!schema.ui.pages || schema.ui.pages.length === 0)
  ) {
    errors.push("No Pages Defined");
  }

  if (
    schema.database &&
    (!schema.database.tables ||
      schema.database.tables.length === 0)
  ) {
    errors.push("No Tables Defined");
  }

  return {
    valid: errors.length === 0,
    errors,
  };
}

module.exports = {
  validateSchema,
};