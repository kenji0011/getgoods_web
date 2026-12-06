const themeToggler = document.querySelector(".theme-toggler");

// Load the saved theme preference
if (localStorage.getItem("theme") === "dark") {
  document.body.classList.add("dark-theme-variables");
  themeToggler.querySelector("span:nth-child(1)").classList.remove("active");
  themeToggler.querySelector("span:nth-child(2)").classList.add("active");
}

themeToggler.addEventListener("click", () => {
  document.body.classList.toggle("dark-theme-variables");

  // Toggle active class for the theme toggler
  themeToggler.querySelector("span:nth-child(1)").classList.toggle("active");
  themeToggler.querySelector("span:nth-child(2)").classList.toggle("active");

  // Save the theme preference
  if (document.body.classList.contains("dark-theme-variables")) {
    localStorage.setItem("theme", "dark");
  } else {
    localStorage.setItem("theme", "light");
  }
});
