document.addEventListener("DOMContentLoaded", function () {
  let slideIndex1 = 1;
  let slideIndex2 = 1;

  showSlides(slideIndex1, 1);
  showSlides(slideIndex2, 2);

  document.querySelector(".prev").addEventListener("click", function () {
    plusSlides(-1, 1);
  });
  document.querySelector(".next").addEventListener("click", function () {
    plusSlides(1, 1);
  });

  document
    .querySelectorAll("#slideshow2 .prev")[0]
    .addEventListener("click", function () {
      plusSlides(-1, 2);
    });
  document
    .querySelectorAll("#slideshow2 .next")[0]
    .addEventListener("click", function () {
      plusSlides(1, 2);
    });

  // Next/previous controls
  function plusSlides(n, slideshow) {
    if (slideshow === 1) {
      slideIndex1 += n;
      showSlides(slideIndex1, 1);
    } else if (slideshow === 2) {
      slideIndex2 += n;
      showSlides(slideIndex2, 2);
    }
  }

  // Thumbnail image controls
  function currentSlide(n, slideshow) {
    if (slideshow === 1) {
      slideIndex1 = n;
      showSlides(slideIndex1, 1);
    } else if (slideshow === 2) {
      slideIndex2 = n;
      showSlides(slideIndex2, 2);
    }
  }

  function showSlides(n, slideshow) {
    let i;
    let slides, dots;

    if (slideshow === 1) {
      slides = document
        .getElementById("slideshow1")
        .getElementsByClassName("mySlides");
      dots = document
        .getElementById("slideshow1")
        .getElementsByClassName("dot");

      // Wrap around the slide index
      if (n > slides.length) {
        slideIndex1 = 1;
      }
      if (n < 1) {
        slideIndex1 = slides.length;
      }

      for (i = 0; i < slides.length; i++) {
        slides[i].style.display = "none"; // Hide all slides
      }
      for (i = 0; i < dots.length; i++) {
        dots[i].className = dots[i].className.replace(" active", ""); // Remove active class
      }

      slides[slideIndex1 - 1].style.display = "block"; // Show current slide
      dots[slideIndex1 - 1].className += " active"; // Set active dot
    } else if (slideshow === 2) {
      slides = document
        .getElementById("slideshow2")
        .getElementsByClassName("mySlides");
      dots = document
        .getElementById("slideshow2")
        .getElementsByClassName("dot");

      // Wrap around the slide index
      if (n > slides.length) {
        slideIndex2 = 1;
      }
      if (n < 1) {
        slideIndex2 = slides.length;
      }

      for (i = 0; i < slides.length; i++) {
        slides[i].style.display = "none"; // Hide all slides
      }
      for (i = 0; i < dots.length; i++) {
        dots[i].className = dots[i].className.replace(" active", ""); // Remove active class
      }

      slides[slideIndex2 - 1].style.display = "block"; // Show current slide
      dots[slideIndex2 - 1].className += " active"; // Set active dot
    }
  }

  // Automatic slideshow
  setInterval(function () {
    plusSlides(1, 1);
  }, 5000); // Change slide every 5 seconds for slideshow 1

  setInterval(function () {
    plusSlides(1, 2); // Change slide every 5 seconds for slideshow 2
  }, 5000);
});
