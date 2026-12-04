document.addEventListener("DOMContentLoaded", () => {
  const menuToggle = document.getElementById("menuToggle");
  const nav = document.querySelector(".nav-links");
  if (menuToggle && nav) {
    menuToggle.addEventListener("click", () => nav.classList.toggle("open"));
  }

  const start = document.querySelector('input[name="start_date"]');
  const end = document.querySelector('input[name="end_date"]');
  if (start && end) {
    start.addEventListener("change", () => {
      end.min = start.value;
      if (end.value && end.value < start.value) end.value = start.value;
    });
  }

  document.querySelectorAll("[data-destination]").forEach(card => {
    card.addEventListener("click", () => {
      const destination = document.querySelector('input[name="destination"]');
      if (destination) destination.value = card.dataset.destination;
    });
  });

  const form = document.getElementById("tripForm");
  if (form) {
    form.addEventListener("submit", event => {
      const startDate = new Date(form.start_date.value + "T00:00:00");
      const endDate = new Date(form.end_date.value + "T00:00:00");
      if (endDate < startDate) {
        event.preventDefault();
        alert("Return date must be on or after departure date.");
      }
    });
  }
});
