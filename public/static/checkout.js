// Function to display order items
function displayOrderItems(cartItems) {
  const orderItemsContainer = document.getElementById("order-items");
  orderItemsContainer.innerHTML = ""; // Clear previous items
  let totalPrice = 0;

  cartItems.forEach((item) => {
    const itemTotal = item.price * item.quantity;
    totalPrice += itemTotal;

    const orderItemDiv = document.createElement("div");
    orderItemDiv.classList.add("order-item");
    orderItemDiv.innerHTML = `
            <span>${item.name} (x${item.quantity})</span>
            <span>₱${itemTotal.toFixed(2)}</span>
        `;
    orderItemsContainer.appendChild(orderItemDiv);
  });

  // Update total price
  document.getElementById("total-price").textContent = `₱${totalPrice.toFixed(
    2
  )}`;
}

// Function to fetch cart items from the server
function fetchCartItems() {
  fetch("/api/cart-items") // Update this endpoint based on your backend
    .then((response) => {
      if (!response.ok) {
        throw new Error("Network response was not ok");
      }
      return response.json();
    })
    .then((data) => {
      displayOrderItems(data.cartItems); // Assuming the response has cartItems array
    })
    .catch((error) => {
      console.error("Error fetching cart items:", error);
      alert("Failed to load cart items. Please try again.");
    });
}

// Function to confirm order
function confirmOrder() {
  const address = document.getElementById("address").value;
  const city = document.getElementById("city").value;
  const postalCode = document.getElementById("postal-code").value;

  if (!address || !city || !postalCode) {
    alert("Please fill in all delivery address fields.");
    return;
  }

  // Here you can send the order details to the server
  fetch("/api/confirm-order", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      address,
      city,
      postalCode,
    }),
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error("Network response was not ok");
      }
      return response.json();
    })
    .then((data) => {
      alert("Order confirmed! Thank you for your purchase.");
      // Optionally redirect to another page or reset the form
    })
    .catch((error) => {
      console.error("Error confirming order:", error);
      alert("Failed to confirm order. Please try again.");
    });
}

// Event listener for confirming the order
document
  .getElementById("confirm-order")
  .addEventListener("click", confirmOrder);

// Initial fetch of cart items
fetchCartItems();

$(document).ready(function () {
  $("form").on("submit", function (e) {
    e.preventDefault();

    // Collect selected items into an array
    const selectedItems = [];
    $('input[name="product_checkbox"]:checked').each(function () {
      const productId = $(this).val();
      const quantity = $(this).data("quantity");
      selectedItems.push({ cart_item_id: productId, quantity: quantity });
    });

    // Check if any items were selected
    if (selectedItems.length === 0) {
      alert("Please select at least one product to proceed to checkout.");
      return; // Prevent form submission if no items are selected
    }

    // Convert the selectedItems array to JSON and populate the hidden field
    const selectedItemsJson = JSON.stringify(selectedItems);
    $("#selected-items").val(selectedItemsJson);

    // Submit the form
    this.submit();
  });
});
