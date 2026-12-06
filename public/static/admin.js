document.addEventListener("DOMContentLoaded", function () {
  // Get today's date
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, "0"); // Months are zero-based
  const day = String(today.getDate()).padStart(2, "0");

  // Format the date as YYYY-MM-DD
  const formattedDate = `${year}-${month}-${day}`;

  // Set the value of the date input to today's date
  document.getElementById("date-input").value = formattedDate;
});
