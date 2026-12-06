function updateStockDirectly(productId) {
  const stockInput = document.getElementById(`stock-${productId}`);
  let newStock = parseInt(stockInput.value);

  // Ensure the new stock value is not negative
  if (newStock < 0) {
    alert("Stock cannot be negative.");
    stockInput.value = 0; // Reset to 0 if negative input
    newStock = 0; // Set newStock to 0 to avoid negative value
  }

  // Send the new stock value to the server
  fetch(`/update-stock/${productId}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ new_stock: newStock }),
  })
    .then((response) => {
      if (response.ok) {
        return response.json();
      } else {
        throw new Error("Failed to update stock");
      }
    })
    .then((data) => {
      if (!data.success) {
        alert("Error: " + data.error);
      } else {
        alert("Stock updated successfully!");
      }
    })
    .catch((error) => {
      console.error("An error occurred: " + error.message);
    });
}

function removeProduct(productId) {
  if (confirm("Are you sure you want to remove this product?")) {
    fetch(`/remove-product/${productId}`, {
      method: "DELETE",
    })
      .then((response) => {
        if (response.ok) {
          alert("Product removed successfully!");
          location.reload(); // Reload the page to see the changes
        } else {
          alert("Failed to remove product. Please try again.");
        }
      })
      .catch((error) => {
        console.error("Error:", error);
        alert("An error occurred. Please try again.");
      });
  }
}

function updateStock(productId, change) {
  const stockInput = document.getElementById(`stock-${productId}`);
  let currentStock = parseInt(stockInput.value);

  // Update the stock based on the button clicked
  if (change === 1) {
    currentStock += 1; // Increase stock by 1
  } else if (change === -1 && currentStock > 0) {
    currentStock -= 1; // Decrease stock by 1, but not below 0
  }

  // Update the stock input field
  stockInput.value = currentStock;

  // Optionally, send an AJAX request to update the stock in the database
  fetch(`/update-stock/${productId}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ new_stock: currentStock }),
  })
    .then((response) => {
      if (response.ok) {
        return response.json();
      } else {
        throw new Error("Failed to update stock");
      }
    })
    .then((data) => {
      if (!data.success) {
        alert("Error: " + data.error);
      }
    })
    .catch((error) => {
      console.error("An error occurred: " + error.message);
    });
}

function openEditModal(id, name, description, price) {
  document.getElementById("edit-product-id").value = id;
  document.getElementById("edit-product-name").value = name;
  document.getElementById("edit-product-description").value = description;
  document.getElementById("edit-product-price").value = price;
  document.getElementById("edit-modal").style.display = "block";
}

document.getElementById("close-modal").onclick = function () {
  document.getElementById("edit-modal").style.display = "none";
};

document.getElementById("save-changes").onclick = function () {
  const id = document.getElementById("edit-product-id").value;
  const name = document.getElementById("edit-product-name").value;
  const description = document.getElementById("edit-product-description").value;
  const price = document.getElementById("edit-product-price").value;

  // Send updated data to the server
  fetch(`/update-product/${id}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ name, description, price }),
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        alert("Product updated successfully!");
        location.reload(); // Reload to see changes
      } else {
        alert("Failed to update product: " + data.error);
      }
    })
    .catch((error) => {
      console.error("Error:", error);
      alert("An error occurred while updating the product.");
    });

  document.getElementById("edit-modal").style.display = "none"; // Close modal after saving
};
