function generateSchema(design) {
  return {
    ui: {
      pages: design.pages
    },
    database: {
      tables: design.entities
    },
    auth: {
      roles: design.roles
    }
  };
}

module.exports = { generateSchema };