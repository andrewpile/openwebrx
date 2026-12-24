//
// Phone layout for the map, files, settings, and other secondary pages.
// Loaded by the page header, styled by css/mobile-pages.css. The receiver
// page has its own layout, see Mobile.js.
//

(function() {
    // The receiver page also includes the header
    if (document.getElementById('webrx-page-container')) return;

    // Most of these pages do not declare a viewport
    if (!document.querySelector('meta[name="viewport"]')) {
        var meta = document.createElement('meta');
        meta.name = 'viewport';
        meta.content = 'width=device-width, initial-scale=1, viewport-fit=cover';
        document.head.appendChild(meta);
    }

    var query = window.matchMedia('(max-width: 640px), (max-height: 480px)');

    function isMobile() {
        return document.body.classList.contains('mobile-page');
    }

    function update() {
        document.body.classList.toggle('mobile-page', query.matches);
    }

    // Highlight current page in the header
    function markCurrentPage() {
        var here = window.location.pathname;
        document.querySelectorAll('.openwebrx-main-buttons a.button').forEach(function(a) {
            var path = new URL(a.href).pathname;
            if (a.id !== 'openwebrx-mobile-home' && a.origin === window.location.origin
            && (here === path || here.startsWith(path + '/'))) {
                a.setAttribute('aria-current', 'page');
            }
        });
    }

    function setupNavigation() {
        document.querySelector('.openwebrx-main-buttons').addEventListener('click', function(e) {
            var a = e.target.closest('a.button');
            if (!a || !isMobile() || a.origin !== window.location.origin) return;

            e.preventDefault();

            // The receiver may still be playing in the tab that opened this one
            if (a.id === 'openwebrx-mobile-home' && window.opener && !window.opener.closed) {
                window.close();
                // Still here if the browser refused to close the tab
                setTimeout(function() { window.location.href = a.href; }, 300);
            } else {
                // Stay in this tab rather than piling up new ones. On the map
                // page, the map link switches to the other map provider.
                window.location.href = a.hasAttribute('aria-current')? a.pathname : a.href;
            }
        });
    }

    function setupMap() {
        var selectors = document.getElementById('openwebrx-map-selectors');
        // The legend covers the map on a phone, so start with it closed
        if (selectors && isMobile() && !LS.has('openwebrx-map-selectors')) {
            selectors.style.display = 'none';
        }
    }

    function setupFiles() {
        var table = document.querySelector('.openwebrx-files');
        if (table && !table.querySelector('.file-tile')) table.classList.add('empty');
    }

    function setupSettings() {
        // Bring current profile into view, there may be dozens of them
        var tab = document.querySelector('.nav-tabs .nav-link.active');
        if (tab) {
            var tabs = tab.closest('.nav-tabs');
            tabs.scrollLeft += tab.getBoundingClientRect().left - tabs.getBoundingClientRect().left
                - (tabs.clientWidth - tab.offsetWidth) / 2;
        }

        // Usage policy page comes without jQuery
        if (!window.jQuery) return;

        // Bookmarks are edited with a double click, let a tap do the same
        $('.bookmarks table').on('click', 'td[data-editor]', function(e) {
            if (isMobile() && e.target === this && !$(this).find('input, select').length) {
                $(this).trigger('dblclick');
            }
        });
    }

    update();
    query.addEventListener('change', update);
    markCurrentPage();
    setupNavigation();

    document.addEventListener('DOMContentLoaded', function() {
        // After the ready handlers that restore the map legend
        setTimeout(function() {
            setupMap();
            setupFiles();
            setupSettings();
        });
    });
})();
