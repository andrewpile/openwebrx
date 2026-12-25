//
// Recordings page: conversations that the receiver has recorded
//

// Palette.js colors the receiver page too, this is what it looks for there
var waterfall_setup_done = false;
var bandplan = null;
var UI = { wfTheme: '' };

function Recordings() {}

Recordings.refreshInterval = 10000;
Recordings.speeds = [1, 1.25, 1.5, 2];

Recordings.list = [];
Recordings.active = [];
Recordings.tunable = [];
Recordings.total = 0;
Recordings.more = false;
Recordings.band = '';
Recordings.current = null;
Recordings.failed = false;

Recordings.icons = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.5 4.8v14.4L19 12z" /></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.4v14H7zM13.6 5H17v14h-3.4z" /></svg>'
};

Recordings.init = function() {
    var me = this;
    this.audio = $('audio')[0];

    $('#recordings').on('click', '.recording .play', function() {
        var r = me.find($(this).closest('.recording').data('name'));
        if (r) me.toggle(r);
    });
    $(document).on('click', '.tune', function(e) {
        if (me.tune(this)) e.preventDefault();
    });
    $('#bands').on('click', 'button', function() {
        me.band = this.value;
        me.render();
    });
    $('#more').on('click', () => this.loadOlder());

    $('#play').on('click', () => this.toggle(this.current));
    $('#back').on('click', () => { this.audio.currentTime = Math.max(0, this.audio.currentTime - 10); });
    $('#next').on('click', () => this.playNext());
    $('#speed').on('click', function() {
        var i = me.speeds.indexOf(me.audio.defaultPlaybackRate);
        me.setSpeed(me.speeds[(i + 1) % me.speeds.length]);
    });
    $('#player input').on('input', function() {
        me.audio.currentTime = this.value;
        me.drawPlayer();
    });
    this.setSpeed(LS.has('recordings_speed')? parseFloat(LS.loadStr('recordings_speed')) : 1);

    $(this.audio)
        .on('play pause', () => this.stateChanged())
        .on('timeupdate loadedmetadata seeked', () => this.drawPlayer())
        .on('ended', () => this.playNext())
        .on('error', () => {
            if (!this.current) return;
            this.failed = true;
            this.drawPlayer();
        });

    $(document).on('keydown', function(e) {
        if (e.target.closest('button, a, input') || e.ctrlKey || e.metaKey || e.altKey) return;
        if (e.key === ' ' && me.current) {
            me.toggle(me.current);
            e.preventDefault();
        }
    });
    window.addEventListener('resize', () => this.drawPlayer());
    window.addEventListener('pagehide', () => this.quietReceiver(false));

    this.refresh();
    setInterval(() => { if (!document.hidden) this.refresh(); }, this.refreshInterval);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) this.refresh(); });
};

Recordings.find = function(name) {
    return this.list.find((r) => r.name === name);
};

//
// Data
//

Recordings.refresh = function() {
    return this.fetch('recordings.json').then((data) => {
        var fresh = data.recordings;
        // Keep the older ones that were asked for. What is missing from the
        // newest ones has been deleted.
        var last = data.more && fresh.length? fresh[fresh.length - 1].started : -Infinity;
        var older = this.list.filter((r) => r.started < last);
        if (!older.length) this.more = data.more;
        this.list = fresh.concat(older);
        this.active = data.active;
        this.tunable = data.tunable;
        this.total = data.total;
        this.render();
    }).catch(() => {
        $('#message').text('Can not reach the receiver. Trying again\u2026').prop('hidden', false);
    });
};

Recordings.loadOlder = function() {
    var $more = $('#more').prop('disabled', true);
    this.fetch('recordings.json?before=' + this.list[this.list.length - 1].started).then((data) => {
        this.list = this.list.concat(data.recordings);
        this.more = data.more;
        this.render();
    }).catch(() => {}).then(() => $more.prop('disabled', false));
};

Recordings.fetch = function(url) {
    return fetch(url).then(function(response) {
        if (!response.ok) throw new Error(response.status);
        return response.json();
    });
};

//
// List
//

Recordings.printFreq = function(freq) {
    return (freq / 1000000).toFixed(3) + (freq % 1000? String(freq % 1000).padStart(3, '0').replace(/0+$/, '') : '');
};

Recordings.printLength = function(seconds) {
    var s = Math.round(seconds), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60;
    return (h? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s % 60).padStart(2, '0');
};

Recordings.printTime = function(time) {
    return new Date(time * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
};

Recordings.printDay = function(time) {
    var date = new Date(time * 1000), today = new Date();
    var yesterday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 1);
    if (date.toDateString() === today.toDateString()) return 'Today';
    if (date.toDateString() === yesterday.toDateString()) return 'Yesterday';
    return date.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' });
};

Recordings.isTunable = function(freq) {
    return this.tunable.some((range) => freq >= range[0] && freq <= range[1]);
};

Recordings.shown = function() {
    return this.band? this.list.filter((r) => r.band === this.band) : this.list;
};

Recordings.render = function() {
    // Bands, as long as there is a choice
    var bands = [...new Set(this.list.map((r) => r.band))].filter((b) => b);
    if (this.band && !bands.includes(this.band)) this.band = '';
    this.update('#bands', bands.length < 2? [] : [''].concat(bands).map((band) =>
        $('<button type="button" role="radio"></button>').val(band).text(band || 'All')
            .attr('aria-checked', band === this.band)
    ));
    $('#bands').prop('hidden', bands.length < 2);

    this.update('#on-air ul', this.active.map((r) => $('<li></li>').toggleClass('talking', r.talking).append(
        $('<i aria-hidden="true"></i>'),
        this.renderFreq(r),
        $('<span class="since"></span>').text((r.talking? 'Talking' : 'Quiet') + ', since ' + this.printTime(r.started)),
        this.renderTune(r)
    )));
    $('#on-air').prop('hidden', !this.active.length);

    var shown = this.shown();
    var days = [], day = null;
    shown.forEach((r) => {
        var name = this.printDay(r.started);
        if (!day || day.name !== name) days.push(day = { name: name, $rows: $('<ul></ul>') });
        day.$rows.append(this.renderRecording(r));
    });
    this.update('#recordings', days.map((d) => $('<section></section>').append($('<h2></h2>').text(d.name), d.$rows)));
    this.markCurrent();

    $('#more').prop('hidden', !this.more);
    $('#summary').text(this.total? this.total + (this.total === 1? ' conversation' : ' conversations') : '');
    $('#message').prop('hidden', shown.length > 0).text(this.active.length?
        'A conversation shows up here once it is over.' :
        'Nothing recorded yet. Conversations on the band that the receiver is on show up here once they are over.');
};

// Replace content, unless it is the same. Leaves the focus and the scroll
// position alone that way.
Recordings.update = function(target, $content) {
    var $new = $('<div></div>').append($content);
    var $target = $(target);
    if ($target.data('html') === $new.html()) return;
    $target.data('html', $new.html());

    var focused = document.activeElement;
    var id = $target[0].contains(focused)? $(focused).closest('[data-name]').data('name') : null;
    var index = $target.find('button, a').index(focused);
    $target.empty().append($new.contents());
    if (index >= 0) {
        var $again = id? $target.find('[data-name="' + id + '"] .play') : $target.find('button, a').eq(index);
        if ($again.length) $again[0].focus({ preventScroll: true });
    }
};

Recordings.renderFreq = function(r) {
    return $('<span class="freq"></span>').append(
        $('<b></b>').text(this.printFreq(r.frequency)),
        $('<small></small>').text(r.modulation.toUpperCase())
    );
};

Recordings.renderTune = function(r) {
    if (!this.isTunable(r.frequency)) return null;
    return $('<a class="tune">Tune in</a>')
        .attr('href', './#freq=' + r.frequency + ',mod=' + r.modulation)
        .attr('aria-label', 'Tune in to ' + this.printFreq(r.frequency) + ' MHz');
};

Recordings.renderRecording = function(r) {
    var length = this.printLength(r.duration);
    return $('<li class="recording"></li>').attr('data-name', r.name).append(
        $('<button type="button" class="play"></button>').append(
            $('<span class="icon"></span>').html(this.icons.play),
            this.renderFreq(r),
            $('<span class="when"></span>').text(this.printTime(r.started)),
            $('<span class="outline" aria-hidden="true"></span>').html(this.renderOutline(r.outline)),
            $('<span class="length"></span>').text(length)
        ),
        this.renderTune(r) || $('<span class="tune-space"></span>')
    );
};

Recordings.renderOutline = function(outline) {
    var path = outline.map((v, i) => {
        var h = Math.max(1, v * 0.24);
        return 'M' + (i * 2 + 1) + ' ' + (12 - h / 2).toFixed(1) + 'v' + h.toFixed(1);
    }).join('');
    return '<svg viewBox="0 0 ' + outline.length * 2 + ' 24" preserveAspectRatio="none"><path d="' + path + '" /></svg>';
};

// Show which recording is playing
Recordings.markCurrent = function() {
    var name = this.current && this.current.name;
    var playing = !this.audio.paused;
    $('.recording').each(function() {
        var on = $(this).data('name') === name;
        $(this).toggleClass('current', on);
        $(this).find('.icon').html(Recordings.icons[on && playing? 'pause' : 'play']);
        $(this).find('.play').attr('aria-current', on? 'true' : null);
    });
};

//
// Player
//

Recordings.toggle = function(r) {
    if (this.current !== r && !(this.current && this.current.name === r.name)) {
        this.current = r;
        this.failed = false;
        this.audio.src = 'recordings/' + r.name + '.mp3';
        this.audio.playbackRate = this.audio.defaultPlaybackRate;
        $('#player').prop('hidden', false);
        $('#playing').text(this.printFreq(r.frequency) + ' ' + r.modulation.toUpperCase())
            .append($('<span></span>').text(', ' + this.printTime(r.started)));
        $('#player input').attr('max', r.duration);
        $('body').addClass('has-player');
        this.describe(r);
        this.start();
    } else if (this.audio.paused) {
        this.start();
    } else {
        this.audio.pause();
    }
    this.drawPlayer();
};

Recordings.start = function() {
    // Rejected when another recording is chosen before this one starts
    this.audio.play().catch(() => this.stateChanged());
};

// Go down the list, the way it is shown
Recordings.playNext = function() {
    var shown = this.shown();
    var next = shown[shown.findIndex((r) => r.name === this.current.name) + 1];
    if (next) this.toggle(next);
    else this.audio.pause();
};

Recordings.setSpeed = function(speed) {
    if (!this.speeds.includes(speed)) speed = 1;
    this.audio.defaultPlaybackRate = this.audio.playbackRate = speed;
    $('#speed').text(speed + '\u00d7');
    LS.save('recordings_speed', speed);
};

Recordings.stateChanged = function() {
    var playing = !this.audio.paused;
    $('#play').html(this.icons[playing? 'pause' : 'play']).attr('aria-label', playing? 'Pause' : 'Play');
    this.markCurrent();
    this.quietReceiver(playing);
};

// For the lock screen and the media keys
Recordings.describe = function(r) {
    if (!('mediaSession' in navigator)) return;
    navigator.mediaSession.metadata = new MediaMetadata({
        title: this.printFreq(r.frequency) + ' MHz ' + r.modulation.toUpperCase(),
        artist: this.printDay(r.started) + ', ' + this.printTime(r.started),
        album: r.band
    });
    navigator.mediaSession.setActionHandler('nexttrack', () => this.playNext());
};

Recordings.drawPlayer = function() {
    var r = this.current;
    if (!r) return;

    var time = this.audio.currentTime || 0;
    $('#position').text(this.failed? 'This recording is gone' : this.printLength(time) + ' of ' + this.printLength(r.duration));
    $('#player input').val(time).attr('aria-valuetext', this.printLength(time) + ' of ' + this.printLength(r.duration));

    var canvas = $('#player canvas')[0], scale = window.devicePixelRatio || 1;
    var w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = w * scale;
    canvas.height = h * scale;
    var ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    var step = w / r.outline.length, done = w * time / r.duration;
    r.outline.forEach(function(v, i) {
        var height = Math.max(2, v / 100 * h);
        ctx.fillStyle = Palette.color(i * step < done? 'accent' : 'line');
        ctx.fillRect(i * step, (h - height) / 2, Math.max(1, step - 2), height);
    });
};

//
// Receiver page, if it is what opened this one
//

Recordings.receiver = function() {
    try {
        var w = window.opener;
        return w && !w.closed && w.document.getElementById('webrx-page-container')? w : null;
    } catch (e) {
        return null;
    }
};

// Mute the receiver while a recording plays
Recordings.quietReceiver = function(on) {
    var w = this.receiver();
    if (!w || on === !!this.quieted) return;
    if (on && w.UI.volumeMuted >= 0) return;
    this.quieted = on;
    w.UI.toggleMute(on);
};

// Tune the receiver that is open already
Recordings.tune = function(link) {
    var w = this.receiver();
    if (!w) return false;
    this.audio.pause();
    w.location.hash = link.hash;
    w.focus();
    // Phones do not bring the other tab up, but they return to it
    setTimeout(function() { if (document.hasFocus()) window.close(); }, 300);
    return true;
};

$(function() { Recordings.init(); });
