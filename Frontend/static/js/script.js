// ===================================
// RECIPE HUB - NAVIGATION MENU
// ===================================

const menuToggle = document.getElementById("menuToggle");
const navbarlinks = document.getElementById("navbarLinks");

if (menuToggle && navbarlinks) {

    menuToggle.addEventListener("click", function () {

        navbarlinks.classList.toggle("active");

        const isExpanded =navbarlinks.classList.contains("active");

        menuToggle.setAttribute("aria-expanded", isExpanded);

        menuToggle.textContent = isExpanded ? "x" : "☰";
    });
}