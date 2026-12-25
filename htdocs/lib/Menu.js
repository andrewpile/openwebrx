//
// Main menu, opened by the button in the page header.
// Phones show the same buttons elsewhere, see Mobile.js and MobilePages.js.
//

(function() {
    var top = document.querySelector('.webrx-top-container');
    var button = document.getElementById('openwebrx-menu-button');
    var menu = document.getElementById('openwebrx-main-menu');

    // Show which panels are on
    function markPanels() {
        menu.querySelectorAll('[data-toggle-panel]').forEach(function(item) {
            var panel = document.getElementById(item.dataset.togglePanel);
            item.classList.toggle('on', !!panel && panel_displayed(panel));
        });
    }

    function toggle(on) {
        if (on && window.panel_displayed) markPanels();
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
