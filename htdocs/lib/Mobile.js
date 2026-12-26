//
// Phone layout for the receiver page
//
// On small screens the signal tag is docked along the bottom, and the main
// menu fills the screen. Styles are in css/mobile.css and only apply while
// <body> has the "mobile" class.
//

function Mobile() {}

Mobile.on = false;
Mobile.query = window.matchMedia('(max-width: 640px), (max-height: 480px)');

// Tablets and unfolded phones have room for the desktop layout, but are used
// with fingers and have no keyboard until something is typed.
Mobile.touch = false;
Mobile.touchQuery = window.matchMedia('(pointer: coarse)');

Mobile.init = function() {
    this.query.addEventListener('change', () => this.apply());
    this.touchQuery.addEventListener('change', () => this.apply());
    this.apply();

    // Keep the output panel above the tag, whatever its height
    new ResizeObserver(function(entries) {
        document.body.style.setProperty('--dock', entries[0].target.offsetHeight + 'px');
    }).observe($('#openwebrx-panel-receiver')[0]);

    // On-screen keyboards cover the page without making it smaller
    var view = window.visualViewport;
    var measure = function() {
        var covered = Math.max(0, window.innerHeight - view.height - view.offsetTop);
        document.body.style.setProperty('--keyboard', covered + 'px');
    };
    view.addEventListener('resize', measure);
    view.addEventListener('scroll', measure);
};

Mobile.apply = function() {
    this.on = this.query.matches;
    this.touch = this.touchQuery.matches;
    $('body').toggleClass('mobile', this.on).toggleClass('touch', this.touch);

    // Volume has its own place on the desktop, and a popover on phones
    $('#openwebrx-volume').appendTo(this.on? '#openwebrx-popover-volume' : '.openwebrx-waterfall-container');
    // Status fits at the bottom of the menu there
    $('#openwebrx-panel-status').appendTo(this.on? '#openwebrx-command-menu' : '#openwebrx-status');
    $('.webrx-actual-freq input').attr('inputmode', 'decimal');

    if (this.on) $('#openwebrx-panel-receiver').css({ left: '', right: '' }).removeClass('flipped resting');

    // Waterfall and scale depend on the page width
    if (waterfall_setup_done) openwebrx_resize();
};
