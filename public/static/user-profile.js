function editAccount() {
  const displayElements = document.querySelectorAll(".display-mode");
  const editElements = document.querySelectorAll(".edit-mode");

  // Hide display elements and show edit elements
  displayElements.forEach((element) => {
    element.style.display = "none";
  });

  editElements.forEach((element) => {
    element.style.display = "block";
  });

  // Hide edit button and show save button
  document.querySelector(".edit-button").style.display = "none";
  document.querySelector(".save-button").style.display = "inline-block";
}

// Image Preview
document
  .getElementById("image-upload")
  .addEventListener("change", function (event) {
    const file = event.target.files[0];
    if (file) {
      if (!["image/jpeg", "image/png"].includes(file.type)) {
        alert("Only JPEG and PNG images are allowed.");
        return;
      }

      if (file.size > 1 * 1024 * 1024) {
        // 1 MB size limit
        alert("File size must be less than 1 MB.");
        return;
      }

      const reader = new FileReader();
      reader.onload = function (e) {
        document.getElementById("profile-picture").src = e.target.result; // Update preview
      };
      reader.readAsDataURL(file);
    }
  });

// Save Changes
function saveChanges(event) {
  event.preventDefault();

  const form = document.getElementById("account-form");
  const formData = new FormData(form);

  fetch("/update-account", {
    method: "POST",
    body: formData,
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        alert("Account details updated successfully!");
        location.reload(); // Reload to fetch updated data
      } else {
        alert(
          `Failed to update details: ${data.message || "Please try again."}`
        );
      }
    })
    .catch((error) => {
      console.error("Error updating account details:", error);
      alert("An error occurred while updating your account. Please try again.");
    });
}

// Function to handle image upload and preview
document
  .getElementById("image-upload")
  .addEventListener("change", function (event) {
    const file = event.target.files[0];
    if (file) {
      if (!["image/jpeg", "image/png"].includes(file.type)) {
        alert("Only JPEG and PNG images are allowed.");
        return;
      }

      if (file.size > 1 * 1024 * 1024) {
        // 1 MB size limit
        alert("File size must be less than 1 MB.");
        return;
      }

      const reader = new FileReader();
      reader.onload = function (e) {
        document.getElementById("profile-picture").src = e.target.result; // Update image preview
        document.querySelector(".save-button").style.display = "inline-block"; // Show save button
      };
      reader.readAsDataURL(file);
    }
  });

// Function to save the profile picture
function saveProfilePicture() {
  const fileInput = document.getElementById("image-upload");
  const file = fileInput.files[0];

  if (!file) {
    alert("Please select an image to upload.");
    return;
  }

  const formData = new FormData();
  formData.append("profile_picture", file);

  fetch("/update-profile-picture", {
    method: "POST",
    body: formData,
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.success) {
        alert("Profile picture updated successfully!");
        location.reload(); // Reload the page to fetch updated data
      } else {
        alert(
          `Failed to update profile picture: ${
            data.message || "Please try again."
          }`
        );
      }
    })
    .catch((error) => {
      console.error("Error updating profile picture:", error);
      alert(
        "An error occurred while updating your profile picture. Please try again."
      );
    });
}
