//
// Recordings page: conversations that the receiver has recorded
//

// Palette.js colors the receiver page too, this is what it looks for there
var waterfall_setup_done = false;
var bandplan = null;
var UI = { wfTheme: '' };

function Recordings() {}

Recordings.refreshInterval = 10000;
// How often to ask who is talking, which decides if there is anything new
Recordings.watchInterval = 2000;
// Phones may never answer a request from before they went to sleep, and a few
// of those would keep all others waiting
Recordings.patience = 8000;
Recordings.speeds = [1, 1.25, 1.5, 2];

Recordings.list = [];
Recordings.active = [];
Recordings.tunable = [];
Recordings.total = 0;
// Bands the receiver can switch to
Recordings.bands = [];
Recordings.more = false;
Recordings.band = '';
Recordings.current = null;
Recordings.failed = false;
Recordings.transcribing = false;
Recordings.query = '';
// Which list to show, air traffic has its own
Recordings.section = '';
// Recording with its transcript open, and the transcripts read so far
Recordings.open = null;
// What to play one after another, if not what the list shows
Recordings.queue = null;
Recordings.transcripts = {};

Recordings.icons = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.5 4.8v14.4L19 12z" /></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h3.4v14H7zM13.6 5H17v14h-3.4z" /></svg>'
};

Recordings.init = function() {
    var me = this;
    this.audio = $('audio')[0];

    $('#recordings').on('click', '.recording .play', function() {
        var r = me.find($(this).closest('.recording').data('name'));
        me.queue = null;
        if (r) me.toggle(r);
    });
    $('#recordings').on('click', '.said', function() {
        var name = $(this).closest('.recording').data('name');
        me.showTranscript(me.open === name? null : name);
    });
    $('#recordings').on('click', '.transcript button', function() {
        var r = me.find($(this).closest('.recording').data('name'));
        me.queue = null;
        if (r) me.playFrom(r, parseFloat(this.value));
    });
    $('#search').on('input', function() {
        clearTimeout(me.searchTimer);
        me.searchTimer = setTimeout(() => me.search(this.value), 250);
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
        .on('timeupdate loadedmetadata seeked', () => { this.drawPlayer(); this.markLine(); })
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
    // The receiver waits while a recording plays
    SoundTurn.init((mine) => {
        if (mine && this.current) this.start();
        else this.audio.pause();
    });

    window.addEventListener('hashchange', () => this.markView());
    this.markView();

    this.watch();
    this.checkVersion();
    var wake = () => {
        if (document.hidden) return;
        this.watch(true);
        this.checkVersion();
    };
    document.addEventListener('visibilitychange', wake);
    window.addEventListener('online', wake);
    window.addEventListener('pageshow', (e) => { if (e.persisted) wake(); });
};

// Follow who is talking, and get the list when that changes. Also get it now
// and then for what else is new, such as transcripts.
Recordings.watch = function(now) {
    clearTimeout(this.watchTimer);
    var turn = this.turn = {};
    var due = now || !this.refreshed || Date.now() - this.refreshed >= this.refreshInterval;
    var work = document.hidden? Promise.resolve() : due? this.refresh() :
        this.fetch('talking.json').then((talks) => {
            var key = (r) => r.started + '-' + r.frequency;
            var keys = talks.map(key).sort().join();
            var changed = keys !== this.talkKeys;
            this.talkKeys = keys;
            if (changed) return this.refresh();
            this.active.forEach((r) => { r.talking = talks.some((t) => t.talking && key(t) === key(r)); });
            this.renderActive();
        }).catch(() => this.refresh());
    work.then(() => {
        // Another one may have started since
        if (this.turn === turn) this.watchTimer = setTimeout(() => this.watch(), this.watchInterval);
    });
};

// Tabs stay open for days. Start over if the page has changed since, but not
// while something plays.
Recordings.checkVersion = function() {
    this.fetch('status.json').then((status) => {
        if (this.version && status.page !== this.version && this.audio.paused) window.location.reload();
        this.version = this.version || status.page;
        this.bands = status.sdrs.flatMap((sdr) => sdr.profiles).map((p) => ({
            center: p.center_freq, low: p.center_freq - p.sample_rate / 2, high: p.center_freq + p.sample_rate / 2
        }));
        MapView.render();
    }).catch(() => {});
};

Recordings.markView = function() {
    var view = { '#air': 'air', '#map': 'map', '#pictures': 'pictures' }[window.location.hash.split(/[=,]/)[0]] || 'list';
    if (view === 'air') this.setSection('air');
    if (view === 'list') this.setSection('');
    $('nav a').each(function() {
        $(this).attr('aria-current', this.id === 'view-' + view? 'page' : null);
    });
};

Recordings.setSection = function(section) {
    if (section === this.section) return;
    // What plays goes on with the list it is from
    if (this.current && !this.queue) this.queue = this.shown();
    this.section = section;
    this.query = this.band = '';
    this.open = null;
    this.list = [];
    this.active = [];
    this.more = false;
    this.total = 0;
    $('#search').val('').attr('placeholder', section === 'air'? 'Words or airports' : 'Words or call signs');
    this.render();
    $('#message').text('Loading\u2026');
    window.scrollTo(0, 0);
    this.refresh();
};

Recordings.find = function(name) {
    return this.list.find((r) => r.name === name);
};

//
// Data
//

Recordings.search = function(query) {
    query = query.trim();
    if (query === this.query) return;
    this.query = query;
    this.list = [];
    this.more = false;
    this.refresh();
};

Recordings.url = function(before) {
    var params = new URLSearchParams();
    if (this.section) params.set('section', this.section);
    if (before) params.set('before', before);
    if (this.query) params.set('q', this.query);
    return 'recordings.json?' + params;
};

Recordings.refresh = function() {
    var url = this.url();
    return this.fetch(url).then((data) => {
        if (url !== this.url()) return;
        this.transcribing = data.transcribing;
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
        this.refreshed = Date.now();
        this.render();
    }).catch(() => {
        if (url !== this.url()) return;
        $('#message').text('Can not reach the receiver. Trying again\u2026').prop('hidden', false);
    });
};

Recordings.loadOlder = function() {
    var $more = $('#more').prop('disabled', true), url = this.url();
    this.fetch(this.url(this.list[this.list.length - 1].started)).then((data) => {
        if (url !== this.url()) return;
        this.list = this.list.concat(data.recordings);
        this.more = data.more;
        this.render();
    }).catch(() => {}).then(() => $more.prop('disabled', false));
};

Recordings.fetch = function(url) {
    return fetch(url, { signal: AbortSignal.timeout(this.patience) }).then(function(response) {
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

// What to choose from above the list: bands, or towers and such
Recordings.group = function(r) {
    return this.section === 'air'? r.channel || this.printFreq(r.frequency) : r.band;
};

Recordings.shown = function() {
    return this.band? this.list.filter((r) => this.group(r) === this.band) : this.list;
};

Recordings.printName = function(r) {
    return r.channel || this.printFreq(r.frequency) + ' ' + r.modulation.toUpperCase();
};

Recordings.render = function() {
    // Stay with what is being read when something new comes in above it
    var $rows = $('.recording'), $stay = $();
    if ($rows.length && $rows[0].getBoundingClientRect().top < 0) {
        $stay = $rows.filter(function() { return this.getBoundingClientRect().top >= 0; }).first();
    }
    var name = $stay.data('name'), top = $stay.length? $stay[0].getBoundingClientRect().top : 0;

    // Bands, as long as there is a choice
    var bands = [...new Set(this.list.map((r) => this.group(r)))].filter((b) => b);
    if (this.band && !bands.includes(this.band)) this.band = '';
    this.update('#bands', bands.length < 2? [] : [''].concat(bands).map((band) =>
        $('<button type="button" role="radio"></button>').val(band).text(band || 'All')
            .attr('aria-checked', band === this.band)
    ));
    $('#bands').prop('hidden', bands.length < 2);

    this.renderActive();

    var shown = this.shown();
    var days = [], day = null;
    shown.forEach((r) => {
        var name = this.printDay(r.started);
        if (!day || day.name !== name) days.push(day = { name: name, $rows: $('<ul></ul>') });
        day.$rows.append(this.renderRecording(r));
    });
    this.update('#recordings', days.map((d) => $('<section></section>').append($('<h2></h2>').text(d.name), d.$rows)));
    if (name) {
        $stay = $('.recording[data-name="' + name + '"]');
        var moved = $stay.length? $stay[0].getBoundingClientRect().top - top : 0;
        if (moved) window.scrollBy(0, moved);
    }
    this.markCurrent();
    this.markLine();

    $('#search').prop('hidden', !this.transcribing && !this.query);
    $('#more').prop('hidden', !this.more);
    $('#summary').text(this.query? this.total + ' found' :
        this.total? this.total + (this.total === 1? ' conversation' : ' conversations') : '');
    $('#message').prop('hidden', shown.length > 0).text(this.query?
        'Nobody said that, or it was written down differently. Try a part of the word.' : this.active.length?
        'A conversation shows up here once it is over.' : this.section === 'air'?
        'Nothing recorded yet. Air traffic gets recorded while the receiver is on one of the Air bands.' :
        'Nothing recorded yet. Conversations on the band that the receiver is on show up here once they are over.');
};

// Conversations that are going on
Recordings.renderActive = function() {
    this.update('#on-air ul', this.active.map((r) => $('<li></li>').toggleClass('talking', r.talking).append(
        $('<i aria-hidden="true"></i>'),
        this.renderFreq(r),
        $('<span class="since"></span>').text((r.channel? r.channel + (r.talking? ', talking' : ', quiet') : r.talking? 'Talking,' : 'Quiet,') + ' since ' + this.printTime(r.started)),
        this.renderTune(r)
    )));
    $('#on-air').prop('hidden', !this.active.length);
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
        this.renderTune(r) || $('<span class="tune-space"></span>'),
        this.renderSaid(r),
        this.open === r.name? this.renderTranscript(r) : null
    );
};

// Who was heard, and the first words
Recordings.renderSaid = function(r) {
    var who = () => r.channel? $('<b></b>').text(r.channel) : null;
    if (r.snippet === undefined) {
        return this.transcribing || r.channel? $('<span class="said none"></span>').append(
            who(), $('<span></span>').text(this.transcribing? 'Not transcribed yet' : '')
        ) : null;
    }
    if (!r.snippet) return $('<span class="said none"></span>').append(who(), '<span>No clear English</span>');
    if (this.open === r.name) {
        return $('<button type="button" class="said" aria-expanded="true"></button>').append(who(), '<span>Hide transcript</span>');
    }
    var calls = r.channel? [r.channel] : (r.callsigns || []).filter((c) => c.sure).map((c) => c.callsign);
    return $('<button type="button" class="said"></button>')
        .attr('aria-expanded', 'false')
        .append(
            calls.length? $('<b></b>').text(calls.slice(0, 4).join(' ') + (calls.length > 4? ' +' + (calls.length - 4) : '')) : null,
            $('<span></span>').text(r.snippet)
        );
};

Recordings.renderTranscript = function(r) {
    var data = this.transcripts[r.name];
    var $all = $('<div class="transcript"></div>');
    // A name like "Kingston-Ulster +13" leaves out some
    if (/ \+\d+$/.test(r.channel)) $all.append($('<p></p>').text('Shared by ' + r.users));
    if (!data) return $all.append(this.renderLines(r.name));

    var link = (c) => $('<a target="_blank" rel="noopener"></a>')
        .attr('href', data.lookup.replace('{}', c.callsign))
        .append($('<b></b>').text(c.callsign), c.place? ' ' + c.place : '');
    [['Heard', true], ['Maybe', false]].forEach(([title, sure]) => {
        var calls = data.callsigns.filter((c) => c.sure === sure);
        if (calls.length) $all.append($('<p class="calls"></p>').append($('<span></span>').text(title), calls.map(link)));
    });
    return $all.append(this.renderLines(r.name));
};

// What was said, each line with the time to play it from
Recordings.renderLines = function(name) {
    var data = this.transcripts[name];
    if (!data) return $('<p></p>').text(data === null? 'Can not get the transcript.' : 'Loading\u2026');
    return $('<ol></ol>').append(data.transcript.map((s) => $('<li></li>').append(
        $('<button type="button"></button>').val(s.start).append(
            $('<time></time>').text(this.printLength(s.start)),
            $('<span></span>').text(s.text)
        )
    )));
};

Recordings.showTranscript = function(name) {
    this.open = name;
    this.render();
    if (!name || this.transcripts[name]) return Promise.resolve();
    return this.fetch('recordings/' + name + '.json').then((data) => {
        if (data.transcript) this.transcripts[name] = data;
    }).catch(() => { this.transcripts[name] = null; }).then(() => this.render());
};

// Show which line of the transcript is being said
Recordings.markLine = function() {
    var time = this.audio.currentTime + 0.05;
    $('.current .transcript').each(function() {
        var $lines = $(this).find('button');
        var now = $lines.toArray().filter((line) => parseFloat(line.value) <= time).pop();
        $lines.each(function() {
            $(this).toggleClass('now', this === now).attr('aria-current', this === now? 'true' : null);
        });
    });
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
    MapView.render();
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
        $('#playing').text(this.printName(r))
            .append($('<span></span>').text(', ' + this.printTime(r.started)));
        $('#player input').attr('max', r.duration);
        $('body').addClass('has-player');
        this.describe(r);
        this.start();
        if (r.snippet) this.showTranscript(r.name);
    } else if (this.audio.paused) {
        this.start();
    } else {
        this.audio.pause();
    }
    this.drawPlayer();
};

Recordings.playFrom = function(r, time) {
    if (!this.current || this.current.name !== r.name) this.toggle(r);
    else if (this.audio.paused) this.start();
    var seek = () => { this.audio.currentTime = time; };
    if (this.audio.readyState > 0) seek();
    else $(this.audio).one('loadedmetadata', seek);
};

Recordings.start = function() {
    // Rejected when another recording is chosen before this one starts
    this.audio.play().catch(() => this.stateChanged());
};

// Go down the list, the way it is shown
Recordings.playNext = function() {
    var shown = this.queue || this.shown();
    // A search may have taken the current one off the list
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
    if (playing) SoundTurn.take(); else SoundTurn.free();
};

// For the lock screen and the media keys
Recordings.describe = function(r) {
    if (!('mediaSession' in navigator)) return;
    navigator.mediaSession.metadata = new MediaMetadata({
        title: this.printName(r),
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
