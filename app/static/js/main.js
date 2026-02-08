document.addEventListener("DOMContentLoaded", function () {
    let lastScrollTop = 0;
    const navbar = document.querySelector('.navbar');
    const threshold = 10; // Mínimo de píxeles para activar la acción

    window.addEventListener("scroll", function () {
        let currentScroll = window.pageYOffset || document.documentElement.scrollTop;

        // Evitar comportamientos extraños en el rebote superior (iOS)
        if (currentScroll < 0) return;

        // Si estamos muy cerca del topo (arriba), mostrar siempre
        if (currentScroll < 50) {
            navbar.classList.remove("navbar-hidden");
            lastScrollTop = currentScroll;
            return;
        }

        if (Math.abs(lastScrollTop - currentScroll) <= threshold) return;

        if (currentScroll > lastScrollTop) {
            // SCROLL HACIA ABAJO -> Ocultar
            navbar.classList.add("navbar-hidden");
        } else {
            // SCROLL HACIA ARRIBA -> Mostrar
            navbar.classList.remove("navbar-hidden");
        }
        
        lastScrollTop = currentScroll;
    });
});