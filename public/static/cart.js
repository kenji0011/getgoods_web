// Checkout form submission
document.addEventListener("DOMContentLoaded", function () {
  const checkoutForm = document.getElementById("checkout-form");
  const checkboxes = document.querySelectorAll(".product-checkbox");

  if (checkoutForm) {
    checkoutForm.addEventListener("submit", function (event) {
      const selectedItems = [];

      checkboxes.forEach((checkbox) => {
        if (checkbox.checked) {
          const cartItemId = checkbox.id.split("-")[1];
          const quantityInput = document.getElementById(
            `quantity-display-${cartItemId}`
          );
          const quantity = parseInt(quantityInput.value, 10);
          selectedItems.push({
            cart_item_id: cartItemId,
            quantity: quantity,
          });
        }
      });

      // Prevent submission if no items are selected
      if (selectedItems.length === 0) {
        event.preventDefault();
        alert("Please select at least one item to checkout.");
        return;
      }

      // Encode selectedItems as JSON and add it as a hidden input
      const selectedItemsJSON = JSON.stringify(selectedItems);
      const hiddenInput = document.createElement("input");
      hiddenInput.type = "hidden";
      hiddenInput.name = "selected_items";
      hiddenInput.value = selectedItemsJSON;
      checkoutForm.appendChild(hiddenInput);
    });
  }
});

// Update the quantity of a cart item
function updateQuantity(cartItemId, change) {
  const quantityInput = document.getElementById(
    `quantity-display-${cartItemId}`
  );
  let currentQuantity = parseInt(quantityInput.value, 10);

  if (currentQuantity + change >= 1) {
    currentQuantity += change;
    quantityInput.value = currentQuantity;

    // Send AJAX request to update the quantity on the server
    fetch(`/update-cart-item/${cartItemId}`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ quantity: currentQuantity }),
    })
      .then((response) => {
        if (!response.ok) throw new Error("Failed to update quantity");
        updateTotalPrice();
      })
      .catch((error) => console.error("Error updating quantity:", error));
  }
}

// Update the total price displayed in the cart
function updateTotalPrice() {
  const checkboxes = document.querySelectorAll(".product-checkbox");
  let totalPrice = 0;
  let totalItems = 0;

  checkboxes.forEach((checkbox) => {
    if (checkbox.checked) {
      const price = parseFloat(checkbox.getAttribute("data-price"));
      const quantityInput = document.getElementById(
        `quantity-display-${checkbox.id.split("-")[1]}`
      );
      const quantity = parseInt(quantityInput.value, 10);
      totalPrice += price * quantity;
      totalItems += quantity;
    }
  });

  const formattedTotalPrice = `₱${totalPrice.toFixed(2)}`;
  document.getElementById("total-price").textContent = formattedTotalPrice;
  document.querySelector(
    ".total-text"
  ).textContent = `Total (${totalItems} item${totalItems > 1 ? "s" : ""}):`;
}

// Setup the "Select All" checkbox functionality
function setupSelectAllCheckbox() {
  const selectAllCheckbox = document.getElementById("select-all");
  if (selectAllCheckbox) {
    selectAllCheckbox.addEventListener("change", function () {
      const isChecked = this.checked;
      const checkboxes = document.querySelectorAll(".product-checkbox");

      checkboxes.forEach((checkbox) => {
        checkbox.checked = isChecked;
      });

      updateTotalPrice();
    });
  }
}

// Initialize all functionalities on DOM content loaded
document.addEventListener("DOMContentLoaded", function () {
  setupSelectAllCheckbox();
  setupQuantityControls();
});

// Setup event listeners for quantity controls
function setupQuantityControls() {
  document.querySelectorAll(".quantity-btn").forEach((button) => {
    button.addEventListener("click", function () {
      const productCard = this.closest(".product-card");
      if (!productCard) return;

      const cartItemId = productCard.id.split("-")[1];
      const change = this.textContent.trim() === "+" ? 1 : -1;
      updateQuantity(cartItemId, change);
    });
  });
}

// Search for products in the cart
function setupSearchFunctionality() {
  const searchBar = document.getElementById("cart-search-bar");
  const searchButton = document.getElementById("cart-search-button");
  const clearButton = document.getElementById("cart-clear-search");

  function searchCartItems(query) {
    const cartItemCards = document.querySelectorAll(".product-card");

    cartItemCards.forEach((card) => {
      const productName = card
        .querySelector(".product-name")
        .textContent.toLowerCase();
      const productDescription = card
        .querySelector(".product-description")
        .textContent.toLowerCase();

      if (productName.includes(query) || productDescription.includes(query)) {
        card.style.display = "block";
      } else {
        card.style.display = "none";
      }
    });
  }

  if (searchButton) {
    searchButton.addEventListener("click", function () {
      const query = searchBar.value.toLowerCase();
      searchCartItems(query);
    });
  }

  if (searchBar) {
    searchBar.addEventListener("keyup", function (event) {
      if (event.key === "Enter") {
        const query = this.value.toLowerCase();
        searchCartItems(query);
      }
    });
  }

  if (clearButton) {
    clearButton.addEventListener("click", function () {
      searchBar.value = "";
      clearButton.style.display = "none";
      searchCartItems("");
    });
  }

  searchBar.addEventListener("input", function () {
    clearButton.style.display = this.value ? "block" : "none";
  });
}

// Setup the logout modal functionality
function setupLogoutModal() {
  const modal = document.getElementById("logoutModal");
  const logoutBtn = document.getElementById("logout-btn");
  const closeBtn = document.querySelector(".close");
  const confirmBtn = document.getElementById("confirmLogout");
  const cancelBtn = document.getElementById("cancelLogout");

  if (logoutBtn) {
    logoutBtn.onclick = function (event) {
      event.preventDefault();
      modal.style.display = "block";
    };
  }

  if (closeBtn) {
    closeBtn.onclick = function () {
      modal.style.display = "none";
    };
  }

  if (confirmBtn) {
    confirmBtn.onclick = function () {
      window.location.href = "/logout";
      modal.style.display = "none";
    };
  }

  if (cancelBtn) {
    cancelBtn.onclick = function () {
      modal.style.display = "none";
    };
  }

  window.onclick = function (event) {
    if (event.target === modal) {
      modal.style.display = "none";
    }
  };
}

// Setup checkout form submission
function setupCheckoutForm() {
  const checkoutForm = document.getElementById("checkout-form");

  if (checkoutForm) {
    checkoutForm.addEventListener("submit", function (e) {
      e.preventDefault();

      fetch("/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      })
        .then((response) => {
          if (response.ok) {
            window.location.href = "/checkout";
          } else {
            throw new Error("Checkout failed");
          }
        })
        .catch((error) => {
          console.error("Error during checkout:", error);
        });
    });
  }
}

// Remove a product from the cart
function removeProduct(cartItemId) {
  if (confirm("Are you sure you want to remove this product from your cart?")) {
    fetch(`/remove-from-cart/${cartItemId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.success) {
          const productCard = document.getElementById(`product-${cartItemId}`);
          if (productCard) productCard.remove();
        } else {
          alert(data.error);
        }
      })
      .catch((error) => {
        console.error("Error removing product:", error);
        alert("An error occurred. Please try again.");
      });
  }
}

function limitDescriptionWords(elementId, wordLimit) {
  const descriptionElement = document.getElementById(elementId);
  const words = descriptionElement.textContent.split(" ");

  if (words.length > wordLimit) {
    const limitedText = words.slice(0, wordLimit).join(" ") + "..."; // Add ellipsis
    descriptionElement.textContent = limitedText; // Set the limited text
  }
}

// Call the function for each product description
document.addEventListener("DOMContentLoaded", function () {
  const productDescriptions = document.querySelectorAll(".product-description");
  productDescriptions.forEach((description) => {
    limitDescriptionWords(description.id, 5); // Limit to 10 words
  });
});

// Add this JavaScript to handle checkbox selection
document.addEventListener("DOMContentLoaded", function () {
  const checkoutForm = document.getElementById("checkout-form");
  const checkboxes = document.querySelectorAll(".product-checkbox");

  checkoutForm.addEventListener("submit", function (event) {
    const selectedItems = [];

    checkboxes.forEach((checkbox) => {
      if (checkbox.checked) {
        const cartItemId = checkbox.id.split("-")[1];
        const price = parseFloat(checkbox.getAttribute("data-price"));
        const quantityInput = document.getElementById(
          `quantity-display-${cartItemId}`
        );
        const quantity = parseInt(quantityInput.value);
        selectedItems.push({
          cart_item_id: cartItemId,
          price: price,
          quantity: quantity,
        });
      }
    });

    // Encode selectedItems as JSON
    const selectedItemsJSON = javascript;
    JSON.stringify(selectedItems);
    // Create a hidden input to store the selected items
    const hiddenInput = document.createElement("input");
    hiddenInput.type = "hidden";
    hiddenInput.name = "selected_items";
    hiddenInput.value = selectedItemsJSON;
    checkoutForm.appendChild(hiddenInput);
  });
});
