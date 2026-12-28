//
// Command menu: one searchable list of everything a listener can go to or do
//

function CommandMenu() {}

CommandMenu.scope = null;
CommandMenu.items = [];
CommandMenu.active = 0;
CommandMenu.bands = [];
CommandMenu.pending = null;

// How many results of each kind a search shows
CommandMenu.limit = 6;

CommandMenu.placeholders = {
    bands: 'Find a band',
    modes: 'Find a mode',
    decoders: 'Find a decoder',
    bookmarks: 'Find a bookmark',
    colors: 'Find a color palette'
};

CommandMenu.init = function() {
    var me = this;
    this.$el = $('#openwebrx-command-menu');
    this.el = this.$el[0];
    this.$input = this.$el.find('input');
    this.$list = $('#openwebrx-command-list');
    this.$button = $('#openwebrx-menu-button').attr({
        'popovertarget': this.el.id, 'aria-controls': this.el.id
    });

    this.el.addEventListener('beforetoggle', function(e) {
        if (e.newState !== 'open') {
            // Shortcuts are ignored while typing
            me.$input.blur();
            return;
        }
        me.$input.val('');
        // Would cover the list with an on-screen keyboard
        me.$input.prop('autofocus', !Mobile.on && !Mobile.touch);
        me.render();
    });
    this.el.addEventListener('toggle', function(e) {
        var on = e.newState === 'open';
        $('body').toggleClass('menu-open', on);
        me.$button.attr({ 'aria-expanded': on, 'aria-label': on? 'Close menu' : 'Menu' });
        me.$button.find('path').attr('d', on? 'M6 6l12 12M18 6L6 18' : 'M4 6.5h16M4 12h16M4 17.5h16');
        if (!on) me.scope = null;
    });

    this.$input.on('input', function() { me.render(); });
    this.$input.on('keydown', function(e) { me.handleKey(e); });
    this.$el.find('[data-action=back]').on('click', function() { me.enter(null); });
    this.$el.find('[data-action=close]').on('click', function() { me.close(); });
    this.$list.on('click', '[role=option]', function() { me.run($(this).data('item')); });
    this.$list.on('mousemove', '[role=option]', function() { me.setActive($(this).data('index'), false); });

    $('.openwebrx-band-button').on('click', function() { me.open('bands'); });
    this.loadBands();
};

CommandMenu.isOpen = function() {
    return this.el.matches(':popover-open');
};

CommandMenu.open = function(scope = null) {
    this.scope = scope;
    if (this.isOpen()) this.enter(scope); else this.el.showPopover();
};

CommandMenu.close = function() {
    if (this.isOpen()) this.el.hidePopover();
};

// Narrow the menu to bands, modes, etc, or go back to everything.
CommandMenu.enter = function(scope) {
    this.scope = scope;
    this.$input.val('');
    if (!Mobile.on && !Mobile.touch) this.$input.focus();
    this.render();
};

//
// Bands
//

// The list of bands only has names, so get their frequencies separately.
CommandMenu.loadBands = function() {
    fetch('status.json').then((r) => r.json()).then((status) => {
        this.bands = status.sdrs.flatMap((sdr) => sdr.profiles);
        this.updateBand();
        this.followLink();
    }).catch(function(e) {
        console.error('Cannot get band frequencies', e);
    });
};

CommandMenu.getBands = function() {
    var known = this.bands.slice();
    return $('#openwebrx-sdr-profiles-listbox option').toArray().map(function(option) {
        // Names start with the device when there are several
        var i = known.findIndex((b) => option.text.endsWith(b.name));
        var band = i >= 0? known.splice(i, 1)[0] : null;
        return {
            id: option.value, name: option.text,
            center: band? band.center_freq : null,
            low: band? band.center_freq - band.sample_rate / 2 : null,
            high: band? band.center_freq + band.sample_rate / 2 : null
        };
    });
};

CommandMenu.updateBand = function() {
    var name = $('#openwebrx-sdr-profiles-listbox option:selected').text().trim();
    var band = this.getBands().find((b) => b.id === currentprofile.toString());
    // The receiver can be moved away from the band it started with
    if (band && band.center && (center_freq < band.low || center_freq > band.high)) {
        name = this.printFreq(center_freq);
    }
    $('.openwebrx-band-name').text(name);
};

CommandMenu.selectBand = function(id) {
    $('#openwebrx-sdr-profiles-listbox').val(id);
    sdr_profile_changed();
};

//
// Tuning
//

CommandMenu.inView = function(freq) {
    return Math.abs(freq - center_freq) <= bandwidth / 2;
};

CommandMenu.findBand = function(freq) {
    return Utils.findBand(freq, this.getBands());
};

// Tune to any frequency, changing the band if needed.
CommandMenu.tune = function(target) {
    UI.toggleScanner(false);
    this.pending = null;
    if (this.inView(target.frequency)) {
        this.apply(target);
        return;
    }

    var found = this.findBand(target.frequency);
    if (!found) return;
    this.pending = target;
    clearTimeout(this.pendingTimer);
    this.pendingTimer = setTimeout(() => { this.pending = null; }, 10000);

    if (found.band.id !== currentprofile.toString()) {
        this.selectBand(found.band.id);
    } else {
        this.arrived();
    }
};

// Links such as #goto=146520000,mod=nfm lead to any frequency that the radio
// covers. The usual #freq= only works within the band it is on, as the address
// keeps that while others change the band. Tuning replaces the address.
CommandMenu.followLink = function() {
    var params = new URLSearchParams(window.location.hash.slice(1).replaceAll(',', '&'));
    var frequency = parseInt(params.get('goto')), modulation = params.get('mod');
    if (!frequency) return false;
    // Wait for the frequencies of the bands, their names, and the first sound
    if (this.bands.length && this.getBands().length && UI.getDemodulatorPanel().getDemodulator()) {
        window.history.replaceState(null, '', window.location.pathname + window.location.search);
        this.tune({
            frequency: frequency,
            modulation: Modes.getModes().some((m) => m.modulation === modulation)? modulation : null
        });
    } else {
        clearTimeout(this.linkTimer);
        this.linkTimer = setTimeout(() => this.followLink(), 250);
    }
    return true;
};

CommandMenu.apply = function(target) {
    if (target.name) {
        UI.tuneBookmark(target);
    } else {
        if (target.modulation) UI.setModulation(target.modulation);
        UI.setFrequency(target.frequency, false);
    }
};

// Called when the receiver has moved and is ready to tune.
CommandMenu.arrived = function() {
    this.updateBand();
    var target = this.pending;
    if (!target) return;
    if (this.inView(target.frequency)) {
        this.pending = null;
        this.apply(target);
    } else if (!target.moved) {
        target.moved = true;
        ws.send(JSON.stringify({ type: 'setfrequency', params: {
            frequency: target.frequency, key: UI.getDemodulatorPanel().getMagicKey()
        }}));
    }
};

CommandMenu.printFreq = function(freq) {
    return freq >= 1000000? +(freq / 1000000).toFixed(6) + ' MHz' : +(freq / 1000).toFixed(3) + ' kHz';
};

// Understand "14.25", "14.250.00", "9395 khz", "7.2 lsb".
CommandMenu.parseFreq = function(text) {
    var m = text.trim().toLowerCase().match(/^(\d+(?:[.,]\d*)*)\s*(hz|khz|k|mhz|m)?(?:\s+([a-z0-9-]+))?$/);
    if (!m) return [];

    var mode = null;
    if (m[3]) {
        mode = Modes.getModes().find((x) => x.name.toLowerCase() === m[3] || x.modulation === m[3]);
        if (!mode) return [];
    }

    var parts = m[1].replace(/,/g, '.').split('.');
    var value = parseFloat(parts[0] + '.' + parts.slice(1).join(''));
    var units = { hz: [1], k: [1000], khz: [1000], m: [1000000], mhz: [1000000] }[m[2]]
        || (parts.length > 2 || (parts.length > 1 && value < 300)? [1000000]
        : value < 300? [1000000, 1000] : value < 300000? [1000] : [1]);

    return units.map((u) => Math.round(value * u)).filter((f) => f > 0).map((f) => {
        var found = this.inView(f)? null : this.findBand(f);
        var ok = this.inView(f) || found;
        return {
            group: 'Frequency',
            name: this.printFreq(f) + (mode? ' ' + mode.name : ''),
            hint: !ok? 'Not covered' : found? found.band.name : 'On this band',
            disabled: !ok,
            run: () => this.tune({ frequency: f, modulation: mode && mode.modulation })
        };
    }).filter((item, i, all) => !item.disabled || all.every((x) => x.disabled));
};

//
// Lists
//

CommandMenu.bandItems = function() {
    return this.getBands().map((b) => ({
        group: 'Bands', name: b.name,
        hint: b.center? (b.low / 1000000).toFixed(2) + '\u2013' + (b.high / 1000000).toFixed(2) + ' MHz' : '',
        current: b.id === currentprofile.toString(),
        run: () => this.selectBand(b.id)
    }));
};

CommandMenu.modeItems = function(digital) {
    var current = UI.getModulation();
    return Modes.getModes().filter((m) => (m.type === 'digimode') === digital)
        .sort((a, b) => digital? a.name.localeCompare(b.name) : 0)
        .map((m) => ({
            group: digital? 'Decoders' : ModeGroups.find(m.modulation),
            search: digital? 'decoder' : 'mode',
            name: m.name,
            hint: ModeGroups.about[m.modulation] || '',
            current: m.modulation === current,
            run: () => UI.setModulation(m.modulation)
        }));
};

CommandMenu.bookmarkItems = function() {
    var local = bookmarks.localBookmarks.getBookmarks().map((b) => [b, 'Yours']);
    var here = (bookmarks.bookmarks.dial_frequencies || []).concat(bookmarks.bookmarks.server || [])
        .map((b) => [b, 'On this band']);
    return local.concat(here).map(([b, group]) => {
        var mode = Modes.findByModulation(b.modulation);
        return {
            group: group, name: b.name,
            hint: this.printFreq(b.frequency) + (mode && mode.name !== b.name? ' ' + mode.name : ''),
            search: b.description || '',
            run: () => this.tune(Object.assign({}, b))
        };
    });
};

CommandMenu.colorItems = function() {
    return $.map(Palette.list, (p, name) => ({
        group: 'Colors', name: p.name, search: 'color palette theme',
        swatch: 'linear-gradient(90deg, ' + p.waterfall.join(', ') + ')',
        current: name === Palette.current,
        keepOpen: true,
        run: () => { Palette.set(name); this.render(); }
    }));
};

CommandMenu.link = function(name, hint, target, key) {
    return { group: 'Go to', name: name, hint: hint, key: key, run: function() {
        $('a.button[target="openwebrx-' + target + '"]')[0].click();
    }};
};

CommandMenu.homeItems = function() {
    var scope = (name, count, key, scope) => ({
        group: 'Browse', name: name, hint: String(count), key: key, keepOpen: true,
        run: () => this.enter(scope)
    });
    var mode = Modes.findByModulation(UI.getModulation());
    var modes = Modes.getModes();
    var decoders = modes.filter((m) => m.type === 'digimode').length;

    var browse = [
        scope('Bands', $('#openwebrx-sdr-profiles-listbox option').length, 'P', 'bands'),
        scope('Modes', modes.length - decoders, '', 'modes'),
        scope('Decoders', decoders, '', 'decoders'),
        scope('Bookmarks', 'Yours and this band\u2019s', 'Y', 'bookmarks'),
        scope('Colors', Palette.color('name'), '', 'colors')
    ];
    var go = [
        this.link('Digital map', 'FT8, WSPR, and repeaters', 'map', 'M'),
        this.link('Recordings', 'Recent conversations', 'recordings', ''),
        { group: 'Go to', name: 'Heard on the air bands', hint: 'Towers and aircraft', search: 'airband airplanes aviation recordings',
          run: () => $('<a href="recordings#air" target="openwebrx-heard" rel="opener"></a>')[0].click() },
        { group: 'Go to', name: 'Voices map', hint: 'Where voices are from', search: 'recordings stations call signs',
          // Not in the tab of the recordings, as that may be playing one
          run: () => $('<a href="recordings#map" target="openwebrx-heard" rel="opener"></a>')[0].click() },
        { group: 'Go to', name: 'Heard pictures', hint: 'Slow-scan TV', search: 'sstv images photos received',
          run: () => $('<a href="recordings#pictures" target="openwebrx-heard" rel="opener"></a>')[0].click() },
        this.link('Files', 'Everything saved', 'files', 'F'),
        this.link('Settings', 'Receiver setup', 'settings', ''),
        this.link('Documentation', 'OpenWebRX+ guide', 'help', 'H')
    ];
    var act = [
        { name: UI.volumeMuted >= 0? 'Unmute' : 'Mute', key: 'Space', run: () => UI.toggleMute() },
        { name: audioEngine.recording? 'Stop recording' : 'Record', hint: 'Saves an MP3', key: 'R',
          hidden: !UI.canRecord, run: () => UI.toggleRecording() },
        { name: scanner.isRunning()? 'Stop scanning' : 'Scan stations', hint: 'Stops on a signal', key: 'S',
          run: () => UI.toggleScanner() },
        { name: 'Bookmark ' + this.printFreq(UI.getFrequency()) + (mode? ' ' + mode.name : ''),
          search: 'add save', run: () => bookmarks.showEditDialog() },
        { name: 'Decoder output', hint: 'Hidden',
          hidden: Output.isOpen() || !Output.decoderPanels().length, run: () => Output.show('decoder') },
        { name: 'Messages and chat', hint: Output.isOpen()? 'Showing' : 'Hidden', key: 'L', search: 'log',
          run: () => Output.toggle('messages') },
        { name: 'Keyboard shortcuts', key: '?', hidden: Mobile.on || Mobile.touch, search: 'help', run: () => Shortcuts.toggle() }
    ].filter((item) => !item.hidden);
    act.forEach((item) => { item.group = 'Do'; });

    // With a finger, all of it shows at once: two groups beside the third
    return Mobile.on? browse.concat(go, act) : Mobile.touch? go.concat(browse, act) : go.concat(act, browse);
};

CommandMenu.scopeItems = function(scope) {
    switch (scope) {
        case 'bands':     return this.bandItems();
        case 'modes':     return this.modeItems(false);
        case 'decoders':  return this.modeItems(true);
        case 'bookmarks': return this.bookmarkItems();
        case 'colors':    return this.colorItems();
        default:          return this.homeItems();
    }
};

// Rank items by how well their names match all words of the query.
CommandMenu.filter = function(items, query) {
    var words = query.toLowerCase().split(/\s+/).filter((w) => w);
    return items.map(function(item, i) {
        var name = item.name.toLowerCase();
        var text = name + ' ' + (item.search || '') .toLowerCase() + ' ' + (item.hint || '').toLowerCase();
        if (!words.every((w) => text.includes(w))) return null;
        var score = name === query.toLowerCase()? 0 : name.startsWith(words[0])? 1
            : name.includes(words[0])? 2 : 3;
        return { item: item, score: score, i: i };
    }).filter((x) => x).sort((a, b) => a.score - b.score || a.i - b.i);
};

CommandMenu.search = function(query) {
    if (this.scope) return this.filter(this.scopeItems(this.scope), query).map((x) => x.item);

    var groups = ['bands', 'modes', 'decoders', 'bookmarks', 'colors', null].map((scope) => {
        var found = this.filter(this.scopeItems(scope), query).slice(0, this.limit);
        found.forEach(function(x) {
            if (scope === 'modes') x.item.group = 'Modes';
            if (scope === 'bookmarks') x.item.group = 'Bookmarks';
        });
        return found;
    }).filter((found) => found.length);

    // Kinds with the best matches go first
    groups.sort((a, b) => a[0].score - b[0].score);
    return this.parseFreq(query).concat(groups.flat().map((x) => x.item));
};

//
// Display
//

CommandMenu.render = function() {
    var query = this.$input.val().trim();
    var items = query? this.search(query) : this.scopeItems(this.scope);

    this.items = items;
    this.$el.attr('data-scope', this.scope).toggleClass('searching', !!query);
    this.$input.attr('placeholder', this.placeholders[this.scope]
        || (Mobile.on? 'Frequency, band or station' : 'Frequency, band, station or command'));

    var $list = this.$list.empty().scrollTop(0);
    var $group = null;
    var last = null;
    items.forEach(function(item, i) {
        if (item.group !== last) {
            last = item.group;
            $group = $('<div role="group"></div>').attr('aria-label', last)
                .append($('<div class="openwebrx-command-heading" aria-hidden="true"></div>').text(last))
                .appendTo($list);
        }
        $('<div role="option"></div>').attr({
            id: 'openwebrx-command-' + i, 'aria-disabled': !!item.disabled
        }).toggleClass('current', !!item.current).data({ item: item, index: i }).append(
            $('<span class="name"></span>').text(item.name),
            item.swatch? $('<span class="ramp"></span>').css('background', item.swatch)
                       : $('<span class="hint"></span>').text(item.hint || ''),
            $('<span class="key"></span>').text(item.key || (item.current? 'Now' : ''))
        ).appendTo($group);
    });
    if (!items.length) {
        $list.append($('<div class="openwebrx-command-empty"></div>').text(
            query? 'Nothing matches \u201C' + query + '\u201D' : 'No bookmarks yet'
        ));
    }

    var current = query? -1 : items.findIndex((x) => x.current);
    this.setActive(Math.max(0, current));
};

CommandMenu.setActive = function(index, scroll = true) {
    this.active = index;
    var $options = this.$list.find('[role=option]').attr('aria-selected', false);
    var $on = $options.eq(index).attr('aria-selected', true);
    this.$input.attr('aria-activedescendant', $on.length? $on[0].id : null);
    if (scroll && $on.length) {
        // The first row should bring its heading along
        if (index === 0) this.$list.scrollTop(0); else $on[0].scrollIntoView({ block: 'nearest' });
    }
};

CommandMenu.run = function(item) {
    if (!item || item.disabled) return;
    if (!item.keepOpen) this.close();
    item.run();
};

CommandMenu.handleKey = function(e) {
    var count = this.items.length;
    if (e.key === 'ArrowDown' && count) {
        this.setActive((this.active + 1) % count);
    } else if (e.key === 'ArrowUp' && count) {
        this.setActive((this.active + count - 1) % count);
    } else if (e.key === 'Enter' && !e.originalEvent.isComposing) {
        this.run(this.items[this.active]);
    } else if (e.key === 'Backspace' && !this.$input.val() && this.scope) {
        this.enter(null);
    } else {
        return;
    }
    e.preventDefault();
    // Enter is also a shortcut
    e.stopPropagation();
};

//
// Kinds of modes, for the menu and the mode popover
//

function ModeGroups() {}

ModeGroups.list = {
    'Voice': ['am', 'sam', 'lsb', 'usb', 'cw', 'nfm'],
    'Broadcast': ['wfm', 'bcfm', 'drm', 'dab', 'hdr'],
    'Digital voice': ['dmr', 'dstar', 'ysf', 'nxdn', 'p25', 'm17', 'tetra', 'freedv', 'radel', 'radeu'],
    'Raw': ['iq']
};

ModeGroups.about = {
    am: 'Shortwave, AM radio, aircraft', sam: 'AM with less fading', lsb: 'Ham voice below 10 MHz',
    usb: 'Ham voice above 10 MHz', cw: 'Morse code', nfm: 'Two-way radio', wfm: 'FM radio',
    bcfm: 'FM radio with better stereo', drm: 'Digital shortwave', dab: 'Digital radio', hdr: 'HD Radio',
    iq: 'Unprocessed signal', sstv: 'Pictures', fax: 'Weather charts', packet: 'APRS and packet radio',
    ais: 'Ships', adsb: 'Aircraft positions', acars: 'Aircraft messages', vdl2: 'Aircraft messages',
    hfdl: 'Aircraft messages on shortwave', navtex: 'Marine safety text', dsc: 'Marine calls',
    page: 'Pagers', eas: 'Emergency alerts', wspr: 'Propagation beacons', ism: 'Home sensors',
    ft8: 'Weak signal ham contacts', ft4: 'Faster FT8, for contests', jt65: 'Weak signal ham contacts',
    jt9: 'Weak signal ham contacts', fst4: 'Weak signals below 1 MHz', fst4w: 'Beacons below 1 MHz',
    q65: 'Very weak signals', msk144: 'Meteor scatter', js8: 'Keyboard chat over weak signals',
    bpsk31: 'Keyboard chat', bpsk63: 'Keyboard chat', rtty170: 'Ham teletype', rtty450: 'Teletype weather',
    rtty85: 'Teletype weather', rttyskimmer: 'All teletype on the band', sitorb: 'Marine text',
    selcall: 'Radio calls by tone', zvei: 'Radio calls by tone', wmbus: 'Utility meters',
    uat: 'Aircraft positions, 978 MHz', cwdecoder: 'Morse code to text', cwskimmer: 'All Morse code on the band'
};

ModeGroups.find = function(modulation) {
    for (var name in this.list) {
        if (this.list[name].indexOf(modulation) >= 0) return name;
    }
    return 'Other';
};
