function repairSchema(schema) {

  if (!schema.ui) {
    schema.ui = {
      pages: ["Home"]
    };
  }

  if (!schema.database) {
    schema.database = {
      tables: ["DefaultTable"]
    };
  }

  if (!schema.auth) {
    schema.auth = {
      roles: ["user"]
    };
  }

  return schema;
}

module.exports = {
  repairSchema,
};