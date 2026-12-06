function handleSellerAction(form, action, message) {
  if (confirm(message)) {
    // Extract seller ID from the form ID
    const sellerId = form
      .getAttribute("id")
      .replace("approve-form-", "")
      .replace("reject-form-", "");
    const sellerCard = document.getElementById("seller-card-" + sellerId);

    // Perform the fetch request
    fetch(form.action, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ sellerId: sellerId, action: action }),
    })
      .then((response) => {
        if (response.ok) {
          return response.json();
        } else {
          throw new Error("Failed to process seller action");
        }
      })
      .then((data) => {
        // Check the response status
        if (data.status === "approved" || data.status === "rejected") {
          // Remove seller card from DOM
          if (sellerCard) {
            sellerCard.remove(); // Remove the seller card
            console.log("Seller card removed:", sellerCard); // Log for debugging
          } else {
            console.error("Seller card not found:", sellerId); // Log error if card not found
          }

          // Display flash message
          let flashMessage = document.createElement("div");
          flashMessage.classList.add("flash", data.status);
          flashMessage.textContent = message;

          document.querySelector(".flash-messages").appendChild(flashMessage);

          setTimeout(() => {
            flashMessage.remove(); // Remove the flash message after a few seconds
          }, 3000);
        } else if (data.status === "error") {
          // Handle errors appropriately
          alert(data.message);
        }
      })
      .catch((error) => {
        console.error("Error processing seller action:", error);
        alert("An error occurred while processing the request.");
      });
  }
}
