//
// Map of what comes in as data: digital modes such as FT8 and WSPR, and
// things that stay in place, such as repeaters and other receivers
//

function LiveMap() {}

// Everything that the receiver keeps on its map, by name
LiveMap.positions = {};
LiveMap.calls = [];
LiveMap.config = {};
LiveMap.receiver = null;
LiveMap.loaded = false;
LiveMap.failed = false;
LiveMap.socket = null;

// Modes that are places
LiveMap.places = {
    Repeaters: 'Repeater', Stations: 'Broadcast', KiwiSDR: 'KiwiSDR', WebSDR: 'WebSDR', OpenWebRX: 'OpenWebRX'
};

LiveMap.aircraft = ['HFDL', 'VDL2', 'ADSB', 'ACARS', 'UAT'];

// Bands with repeaters, in MHz
LiveMap.repeaterBands = [
    [28, 30, '10m'], [50, 54, '6m'], [144, 148, '2m'], [219, 225, '1.25m'],
    [420, 450, '70cm'], [902, 928, '33cm'], [1240, 1300, '23cm']
];

//
// Connection, open while one of the two views is shown
//

LiveMap.start = function() {
    if (this.socket) return;
    var url = new URL('ws/', window.location.href);
    url.protocol = url.protocol.replace('http', 'ws');
    url.hash = '';
    var socket = this.socket = new WebSocket(url);
    var fresh = true;
    socket.onopen = () => {
        socket.send('SERVER DE CLIENT client=LiveMap.js type=map');
    };
    socket.onmessage = (e) => {
        if (e.data.startsWith('CLIENT DE SERVER')) return;
        var message = JSON.parse(e.data);
        if (message.type === 'config') this.setConfig(message.value);
        if (message.type !== 'update') return;
        if (fresh) {
            // The first one has all of it
            this.positions = {};
            this.calls = [];
            fresh = false;
        }
        this.update(message.value);
    };
    socket.onclose = () => {
        if (this.socket !== socket) return;
        this.socket = null;
        this.failed = true;
        MapView.renderSoon();
        this.retry = setTimeout(() => this.start(), 5000);
    };
};

LiveMap.stop = function() {
    // The other view goes on with it
    if (MapView.shown && MapView.source().live === this) return;
    clearTimeout(this.retry);
    var socket = this.socket;
    this.socket = null;
    if (socket) socket.close();
};

LiveMap.setConfig = function(config) {
    Object.assign(this.config, config);
    this.receiver = this.config.receiver_gps || null;
    MapView.renderSoon();
};

LiveMap.update = function(updates) {
    updates.forEach((x) => {
        if (x.caller) this.calls.push(x);
        else if (x.location) this.positions[x.callsign] = x;
    });
    this.failed = false;
    if (this.loaded && !MapView.wanted) return MapView.renderSoon();
    this.loaded = true;
    MapView.render();
    this.open();
};

// Show what a link asked for, in the view that has it
LiveMap.open = function() {
    var wanted = MapView.wanted;
    if (!wanted) return;
    MapView.wanted = null;
    var x = this.positions[wanted.callsign], view = x && this.isPlace(x)? 'places' : 'digital';
    // The tabs would do nothing if the address had their view already
    window.history.replaceState(null, '', '#map=' + view);
    MapView.show(view);
    if (x) {
        if (!MapView.find(x.callsign)) MapView.clear();
        return MapView.select(x.callsign, false);
    }
    var ids = MapView.items.filter((item) => wanted.locator && item.locator === wanted.locator).map((item) => item.id);
    // May still come
    if (!ids.length) return MapView.searchFor(wanted.callsign || wanted.locator);
    MapView.selectSpot(ids);
};

//
// What there is
//

LiveMap.isPlace = function(x) {
    return x.mode in this.places;
};

LiveMap.isRecent = function(x, seconds) {
    return x.lastseen > Date.now() - seconds * 1000;
};

LiveMap.locate = function(location) {
    if (location.type !== 'locator') return [location.lat, location.lon];
    return Utils.loc2latlng(location.locator.toUpperCase());
};

// Lists from the internet come with HTML in their texts
LiveMap.plain = function(text) {
    return new DOMParser().parseFromString(String(text || ''), 'text/html').body.textContent.trim();
};

LiveMap.printDevice = function(device) {
    return device && device.device? [device.manufacturer, device.device].filter((x) => x).join(' ') : device;
};

// Names and values, without the ones that are not known
LiveMap.renderFacts = function(facts) {
    return $('<dl class="facts"></dl>').append(facts.filter(([, value]) => value || value === 0).map(([name, value]) => [
        $('<dt></dt>').text(name), $('<dd></dd>').append(typeof value === 'object'? value : document.createTextNode(value))
    ]).flat());
};

// What both views share, the rest is up to them
LiveMap.source = function(properties) {
    var live = this;
    return Object.defineProperties(Object.assign({
        start: () => live.start(),
        // Once it is known what comes next
        stop: () => setTimeout(() => live.stop()),
        live: live
    }, properties), {
        receiver: { get: () => live.receiver },
        loaded: { get: () => live.loaded },
        failed: { get: () => live.failed }
    });
};

//
// Digital modes
//

LiveMap.digital = LiveMap.source({
    nouns: ['station', 'stations'],
    empty: 'Nobody right now. Stations show up here when the receiver decodes FT8, WSPR, or another digital mode, and leave again after a while.',
    facets: [['mode', 'Mode'], ['band', 'Band']],
    ages: [[900, 'Last 15 min'], [3600, 'Last hour']]
});

LiveMap.digital.items = function() {
    var seconds = LiveMap.config.map_position_retention_time || 7200;
    return Object.values(LiveMap.positions).filter((x) => !LiveMap.isPlace(x) && LiveMap.isRecent(x, seconds))
        .sort((a, b) => b.lastseen - a.lastseen)
        .map((x) => {
            var locator = x.location.type === 'locator'? x.location.locator : '';
            var [lat, lon] = LiveMap.locate(x.location);
            var place = x.location.country || (x.mode === 'AIS'? Lookup.mmsi2cname(x.callsign) :
                LiveMap.aircraft.includes(x.mode)? '' : Lookup.call2cname(x.callsign));
            return {
                id: x.callsign, name: x.location.flight || x.callsign, search: x.callsign + ' ' + locator,
                place: [locator || lat.toFixed(2) + ' ' + lon.toFixed(2), place].filter((s) => s).join(', '), locator: locator,
                lat: lat, lon: lon, exact: !locator, data: x,
                tags: [[x.mode], [x.band]].filter(([text]) => text),
                reports: [{ time: x.lastseen / 1000, mode: x.mode, band: x.band }]
            };
        });
};

// Who called whom a moment ago
LiveMap.digital.lines = function(matches) {
    var config = LiveMap.config;
    LiveMap.calls = LiveMap.calls.filter((c) => LiveMap.isRecent(c, config.map_call_retention_time || 900));
    if (!config.map_max_calls) return [];
    return LiveMap.calls.filter((c) => matches({ time: c.lastseen / 1000, mode: c.mode, band: c.band }))
        .slice(-config.map_max_calls)
        .map((c) => [LiveMap.locate(c.src), LiveMap.locate(c.dst)]);
};

LiveMap.digital.renderDetails = function(item) {
    var x = item.data, at = x.location, flying = LiveMap.aircraft.includes(x.mode);
    var called = LiveMap.calls.filter((c) => c.caller === x.callsign).map((c) => c.callee);
    var by = LiveMap.calls.filter((c) => c.callee === x.callsign).map((c) => c.caller);
    var weather = at.weather || {}, wind = weather.wind || {};
    var number = (value, digits, unit) => typeof value === 'number'? value.toFixed(digits) + unit : null;
    return $('<div class="heard"></div>').append(
        LiveMap.renderFacts([
            ['Called', [...new Set(called)].join(', ')],
            ['Called by', [...new Set(by)].join(', ')],
            ['Relayed by', (x.hops || []).join(', ')],
            ['Says', at.comment && String(at.comment)],
            ['Name', at.longName],
            ['Aircraft', at.aircraft],
            ['From', at.origin],
            ['To', at.destination],
            ['Altitude', number(at.altitude, 0, flying? ' ft' : ' m')],
            ['Speed', number(at.speed, 0, flying? ' kt' : ' km/h')],
            ['Course', typeof at.course === 'number'? Utils.degToCompass(at.course) : null],
            ['Temperature', number(weather.temperature, 1, ' \u00b0C')],
            ['Humidity', number(weather.humidity, 0, ' %')],
            ['Pressure', number(weather.barometricpressure, 0, ' mbar')],
            ['Wind', number(wind.speed, 0, ' km/h')],
            ['Device', LiveMap.printDevice(at.device)],
            ['Power', at.power && at.power + ' W'],
            ['Battery', at.battery && at.battery + ' V'],
            ['Messages', Array.isArray(at.msglog)? at.msglog.join('\n') : null]
        ])
    );
};

LiveMap.digital.lookup = function(item) {
    var x = item.data, at = x.location, config = LiveMap.config;
    var url = x.mode === 'AIS'? config.vessel_url : !LiveMap.aircraft.includes(x.mode)? config.callsign_url :
        at.flight || at.aircraft? config.flight_url : config.modes_url;
    return [(url || '').replace('{}', encodeURIComponent(at.flight || at.aircraft || at.icao || x.callsign)), 'Look up'];
};

//
// Places
//

LiveMap.fixed = LiveMap.source({
    nouns: ['place', 'places'],
    empty: 'The receiver has no list of repeaters, stations, or other receivers yet.',
    facets: [['kind', 'Kind'], ['band', 'Repeater band', LiveMap.repeaterBands.map(([,, name]) => name)], ['mode', 'Repeater mode']],
    ages: [],
    // The receivers are all over the world, and many
    defaults: { kind: ['Repeater'] }
});

LiveMap.fixed.items = function() {
    var receiver = LiveMap.receiver;
    return Object.values(LiveMap.positions).filter((x) => LiveMap.isPlace(x)).map((x) => {
        var at = x.location, mhz = at.freq / 1e6;
        var band = LiveMap.repeaterBands.find(([from, to]) => mhz >= from && mhz <= to);
        var receives = !at.freq && x.mode !== 'Stations';
        x.comment = x.comment === undefined? LiveMap.plain(at.comment) : x.comment;
        return {
            id: x.callsign, name: at.freq? x.callsign : receives && x.comment || x.callsign,
            search: x.callsign + ' ' + x.comment + ' ' + (at.freq? Recordings.printFreq(at.freq) : ''),
            place: at.freq? Recordings.printFreq(at.freq) + ' MHz' : receives? x.callsign : 'Transmitter',
            lat: at.lat, lon: at.lon, exact: true, data: x,
            tags: [[at.mmode? at.mmode.toUpperCase() : LiveMap.places[x.mode]]],
            km: receiver? Utils.distanceKm(at, receiver) : 0,
            reports: [{
                kind: LiveMap.places[x.mode], band: band && band[2], mode: at.mmode && at.mmode.toUpperCase()
            }]
        };
    }).sort((a, b) => a.km - b.km);
};

LiveMap.fixed.renderDetails = function(item) {
    var x = item.data, at = x.location;
    var range = (b) => Recordings.printFreq(b.freql) + ' to ' + Recordings.printFreq(b.freqh) + ' MHz';
    var bands = (at.bands || (at.freqh? [at] : [])).map(range);
    var schedule = (at.schedule || []).map((s) => $('<li></li>').append(
        $('<time></time>').text([s.time1, s.time2].map((t) => String(t).padStart(4, '0')).join('\u2013')),
        $('<span></span>').text(s.name).attr('title', [s.lang, s.tgt].filter((t) => t).join(', to ')),
        MapView.renderTune({ frequency: s.freq, modulation: s.mode || 'am' }, Recordings.printFreq(s.freq))
            || $('<b></b>').text(Recordings.printFreq(s.freq))
    ));
    return $('<div class="heard"></div>').append(
        LiveMap.renderFacts([
            ['About', item.name === x.comment || x.mode === 'Stations'? null : x.comment],
            ['Status', at.status],
            ['Updated', at.updated],
            ['Software', LiveMap.plain(LiveMap.printDevice(at.device))],
            ['Antenna', LiveMap.plain(at.antenna)],
            ['Receives', bands.join(', ')],
            ['Listening', at.maxusers? (at.users || 0) + ' of ' + at.maxusers : null]
        ]),
        schedule.length? [$('<p></p>').text('On the air, in UTC'), $('<ul class="schedule"></ul>').append(schedule)] : null
    );
};

LiveMap.fixed.lookup = function(item) {
    var x = item.data, at = x.location;
    if (at.freq) return [(LiveMap.config.callsign_url || '').replace('{}', encodeURIComponent(x.callsign)), 'Look up'];
    return [at.url, x.mode === 'Stations'? 'Look up' : 'Open'];
};

// A repeater, or what a station has on the air right now
LiveMap.fixed.tune = function(item) {
    var at = item.data.location;
    if (at.freq) return { frequency: at.freq, modulation: at.mmode || 'nfm' };
    var date = new Date(), now = date.getUTCHours() * 100 + date.getUTCMinutes();
    var isOn = (s) => s.time1 <= s.time2? now >= s.time1 && now < s.time2 : now >= s.time1 || now < s.time2;
    var found = (at.schedule || []).filter((s) => Utils.findBand(s.freq, Recordings.bands))
        .sort((a, b) => isOn(b) - isOn(a))[0];
    return found? { frequency: found.freq, modulation: found.mode || 'am' } : null;
};

MapView.sources.digital = LiveMap.digital;
MapView.sources.places = LiveMap.fixed;
