//
// Phone layout for the receiver page
//
// On small screens the receiver panel becomes a bar along the bottom, with
// the rest of its controls in a sheet that slides up. Styles are in
// css/mobile.css and only apply while <body> has the "mobile" class, so the
// desktop page is not affected.
//

function Mobile() {}

Mobile.query = window.matchMedia('(max-width: 640px), (max-height: 480px)');
Mobile.longPressDelay = 600;

// Elements that live elsewhere on the page while the phone layout is active.
Mobile.moves = [
    ['#openwebrx-smeter', '#openwebrx-mobile-meter'],
    ['#openwebrx-smeter-db', '#openwebrx-mobile-level'],
    ['.openwebrx-main-buttons', '#openwebrx-mobile-menu']
];

Mobile.init = function() {
    this.$panel = $('#openwebrx-panel-receiver');
    if (!this.$panel.length) return;

    this.build();
    this.initLongPress();
    this.initSwipe();

    // The URL hash follows the current mode
    window.addEventListener('hashchange', this.updateMode);

    this.query.addEventListener('change', () => this.apply());
    this.apply();
};

Mobile.icon = function(name, cls = '') {
    return '<svg class="' + cls + '" viewBox="0 0 80 80">' +
        '<use xlink:href="static/gfx/svg-defs.svg#' + name + '"></use></svg>';
};

// Add the elements only phones show. They stay hidden on the desktop.
Mobile.build = function() {
    var $freq = this.$panel.find('.frequencies-container');
    var $band = $('#openwebrx-sdr-profiles-listbox').parent().addClass('openwebrx-mobile-band');

    var tune = (dir, icon, title) => $(
        '<div class="openwebrx-button openwebrx-mobile-only openwebrx-mobile-tune" title="' + title + '">' +
        this.icon(icon) + '</div>'
    ).on('click', () => tuneBySteps(dir)).on('contextmenu', () => { jumpBySteps(dir); return false; });

    $freq.prepend(tune(-1, 'left', 'Tune down (hold to jump)'));
    $freq.append(tune(1, 'right', 'Tune up (hold to jump)'));
    $freq.find('.frequencies').append('<div id="openwebrx-mobile-level" class="openwebrx-mobile-only"></div>');
    // Typing replaces the old frequency, as there is no easy way to clear it.
    // The input is created after this code runs.
    $freq.on('focusin', 'input', function() {
        if ($('body').hasClass('mobile')) setTimeout(() => this.select(), 0);
    });

    $band.append(
        $('<div id="openwebrx-mobile-mode" class="openwebrx-button openwebrx-mobile-only" title="Mode"></div>')
            .on('click', () => this.toggleSheet()),
        $('<div class="openwebrx-button openwebrx-mute-button openwebrx-mobile-only" title="Mute on/off">' +
            this.icon('speaker', 'unmuted') + this.icon('speaker-muted', 'muted') + '</div>')
            .on('click', () => UI.toggleMute()),
        $('<div id="openwebrx-mobile-more" class="openwebrx-button openwebrx-mobile-only" title="More controls">&#9650;</div>')
            .on('click', () => this.toggleSheet())
    );

    // Everything below the band selector goes into the sheet
    var $sections = $band.nextAll();
    this.$sheet = $('<div id="openwebrx-mobile-sheet"></div>').insertAfter($band).append($sections);
    this.$sheet.append('<div id="openwebrx-mobile-menu" class="openwebrx-mobile-only"></div>');
    this.$panel.prepend('<div id="openwebrx-mobile-meter" class="openwebrx-mobile-only"></div>');

    // Opening a panel from the menu should reveal it
    $('.openwebrx-main-buttons').on('click', '.button', () => this.toggleSheet(false));
};

Mobile.apply = function() {
    var on = this.query.matches;
    if (on === $('body').hasClass('mobile')) return;

    $('body').toggleClass('mobile', on);
    this.toggleSheet(false);

    this.moves.forEach(function(move) {
        var $el = $(move[0]);
        if (on) {
            $el.data('mobile-home', $('<span hidden></span>').insertBefore($el));
            $(move[1]).append($el);
        } else {
            $el.data('mobile-home').replaceWith($el);
        }
    });

    if (on) {
        // Leave the waterfall clear until these are asked for
        $('#openwebrx-panel-status, #openwebrx-panel-log').hide();
        this.updateMode();
        this.watchHeight();
    }

    // Waterfall and scale depend on the page width
    if (waterfall_setup_done) openwebrx_resize();
};

// Keep other panels above the bar, whatever its height.
Mobile.watchHeight = function() {
    if (this.observer) return;
    this.observer = new ResizeObserver(() => {
        document.body.style.setProperty('--mobile-bar', this.$panel.outerHeight() + 'px');
    });
    this.observer.observe(this.$panel[0]);
};

Mobile.toggleSheet = function(on) {
    $('body').toggleClass('mobile-sheet-open', on);
};

Mobile.updateMode = function() {
    var mode = Modes.findByModulation(UI.getModulation());
    $('#openwebrx-mobile-mode').text(mode? mode.name : 'Mode');
    $('.webrx-actual-freq input').attr('inputmode', 'decimal');
};

// Swipe the bar up to open the sheet, and down to close it.
Mobile.initSwipe = function() {
    var start = null;
    this.$panel.on('touchstart', (e) => {
        var touch = e.originalEvent.touches[0];
        var inSheet = $.contains(this.$sheet[0], e.target);
        start = inSheet || !$('body').hasClass('mobile')? null : touch.clientY;
    }).on('touchend', (e) => {
        if (start === null) return;
        var delta = e.originalEvent.changedTouches[0].clientY - start;
        start = null;
        if (Math.abs(delta) > 40) this.toggleSheet(delta < 0);
    });
};

// Some buttons have a second function on the right mouse button. Android
// sends "contextmenu" on a long press, but iOS does not, so do it here.
Mobile.initLongPress = function() {
    var buttons = '.openwebrx-tune-button, .openwebrx-mobile-tune, .openwebrx-squelch-auto, #openwebrx-waterfall-colors-auto';
    var timer = null;
    var fired = false;
    var cancel = function() {
        clearTimeout(timer);
        timer = null;
    };

    $(document).on('touchstart', buttons, function() {
        var el = this;
        fired = false;
        cancel();
        timer = setTimeout(function() {
            fired = true;
            el.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }));
        }, Mobile.longPressDelay);
    }).on('touchmove touchcancel', buttons, cancel).on('touchend', buttons, function(e) {
        cancel();
        // Do not follow the long press with a click
        if (fired) e.preventDefault();
    });

    // The browser has sent its own event, no need for ours
    document.addEventListener('contextmenu', function(e) {
        if (e.isTrusted) cancel();
    }, true);
};

$(function() { Mobile.init(); });
