//
// Main menu, opened by the button in the page header.
// Phones show the same buttons elsewhere, see MobilePages.js. The receiver
// page has its own menu, see CommandMenu.js.
//

(function() {
    if (document.getElementById('webrx-page-container')) return;

    var top = document.querySelector('.webrx-top-container');
    var button = document.getElementById('openwebrx-menu-button');
    var menu = document.getElementById('openwebrx-main-menu');

    function toggle(on) {
        top.classList.toggle('menu-open', on);
        button.setAttribute('aria-expanded', on);
    }

    button.addEventListener('click', function() {
        toggle(!top.classList.contains('menu-open'));
    });

    menu.addEventListener('click', function(e) {
        if (e.target.closest('.button')) toggle(false);
    });

    // The waterfall stops its mouse events, so listen before it does
    document.addEventListener('pointerdown', function(e) {
        if (!menu.contains(e.target) && !button.contains(e.target)) toggle(false);
    }, true);

    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && top.classList.contains('menu-open')) {
            toggle(false);
            button.focus();
        }
    });
})();
