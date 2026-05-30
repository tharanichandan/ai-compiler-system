function designSystem(intent) {

  let pages = [];
  let entities = [];

  if (intent.appType === "crm") {

    pages = [
      "Login",
      "Dashboard",
      "Contacts"
    ];

    entities = [
      "User",
      "Contact"
    ];

  }

  else if (intent.appType === "ecommerce") {

    pages = [
      "Login",
      "Dashboard",
      "Products",
      "Orders"
    ];

    entities = [
      "User",
      "Product",
      "Order"
    ];

  }

  else if (intent.appType === "food-delivery") {

    pages = [
      "Login",
      "Dashboard",
      "Restaurants",
      "Orders"
    ];

    entities = [
      "User",
      "Restaurant",
      "Order"
    ];

  }

  return {
    pages,
    entities,
    roles: intent.roles
  };
}

module.exports = {
  designSystem
};