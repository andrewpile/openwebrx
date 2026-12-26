//
// Map on the recordings page: where the stations are that were heard
//

function StationMap() {}

StationMap.stations = [];
StationMap.receiver = null;
StationMap.lookup = '';
StationMap.selected = null;
StationMap.markers = {};
// Recordings of the selected station, by name
StationMap.recordings = null;

StationMap.init = function() {
    var me = this;
    $('#stations').on('click', '.station > button', function() {
        var callsign = $(this).parent().data('callsign');
        me.select(me.selected === callsign? null : callsign, false);
    }).on('click', '.heard .play', function() {
        me.play(this.value);
    }).on('click', '.heard .seen', function() {
        Pictures.open(this.value);
    }).on('click', '.heard .said', function() {
        var name = $(this).closest('.talk').data('name');
        Recordings.showTranscript(Recordings.open === name? null : name);
    }).on('click', '.heard .transcript button', function() {
        me.play($(this).closest('.talk').data('name'), parseFloat(this.value));
    });
    window.addEventListener('hashchange', () => this.show());
    setInterval(() => { if (this.isShown() && !document.hidden) this.refresh(); }, 60000);
    this.show();
};

StationMap.isShown = function() {
    return window.location.hash === '#map';
};

StationMap.show = function() {
    var on = this.isShown();
    $('body').toggleClass('map-view', on);
    if (!on) return;
    window.scrollTo(0, 0);
    this.load().then(() => this.refresh()).then(() => {
        if (!this.map) return;
        this.map.invalidateSize();
        if (!this.fitted) this.fit();
    });
};

StationMap.refresh = function() {
    return Recordings.fetch('stations.json').then((data) => {
        this.stations = data.stations;
        this.receiver = data.receiver;
        this.lookup = data.lookup;
        this.render();
    }).catch(() => {
        if (!this.stations.length) $('#stations-message').text('Can not reach the receiver.').prop('hidden', false);
    });
};

// Leaflet, and the outlines of land and borders. All from the receiver, so it
// works without the internet, and nobody else learns where one looks.
StationMap.load = function() {
    if (this.loading) return this.loading;
    var script = new Promise((resolve, reject) => {
        document.head.append(Object.assign(document.createElement('script'), {
            src: 'static/lib/leaflet.min.js', onload: resolve, onerror: reject
        }));
    });
    this.loading = Promise.all([Recordings.fetch('static/gfx/world.json'), script])
        .then(([world]) => this.create(world))
        .catch(() => {
            this.loading = null;
            $('#map').text('Can not load the map.');
        });
    return this.loading;
};

StationMap.create = function(world) {
    $('#map').empty();
    this.map = L.map('map', { zoomControl: false, zoomSnap: 0.5, minZoom: 1, maxZoom: 9 }).setView([40, -95], 3);
    L.control.zoom({ position: 'bottomleft' }).addTo(this.map);
    this.map.attributionControl.setPrefix(false)
        .addAttribution('Natural Earth, <a href="https://www.geonames.org" target="_blank" rel="noopener">GeoNames</a>');
    L.geoJSON(world, { interactive: false, style: (f) => ({ className: f.properties.kind }) }).addTo(this.map);
    this.layer = L.layerGroup().addTo(this.map);
    this.map.on('click', () => this.select(null, false));
    // The player takes some of its room
    new ResizeObserver(() => {
        this.map.invalidateSize();
        this.reveal();
    }).observe($('#map')[0]);
};

// How likely it is that a call sign was heard right
StationMap.confidence = {
    high: ['High', 'Came up more than once'],
    medium: ['Medium', 'Came up once, clearly'],
    low: ['Low', 'Came up once, may be a mistake']
};

StationMap.find = function(callsign) {
    return this.stations.find((s) => s.callsign === callsign);
};

StationMap.isLocated = function(s) {
    return typeof s.lat === 'number';
};

StationMap.printDistance = function(s) {
    if (!this.isLocated(s) || !this.receiver) return '';
    var km = Utils.distanceKm(s, this.receiver);
    var miles = /-(US|GB|LR|MM)\b/.test(navigator.language);
    return (s.exact? '' : 'about ') + Math.round(miles? km / 1.609344 : km).toLocaleString() + (miles? ' mi' : ' km');
};

//
// List
//

StationMap.render = function() {
    var count = this.stations.length;
    if (this.selected && !this.find(this.selected)) this.selected = null;

    Recordings.update('#stations ul', this.stations.map((s) => this.renderStation(s)));
    $('#stations-count').text(count + (count === 1? ' station' : ' stations'));
    $('#stations-message').prop('hidden', count > 0)
        .text('Nobody yet. Stations show up here once their call sign is heard in a recording or seen in a picture.');
    Recordings.markLine();
    this.draw();
};

StationMap.renderStation = function(s) {
    var open = s.callsign === this.selected, [confidence, reason] = this.confidence[s.confidence];
    var $station = $('<li class="station"></li>').attr('data-callsign', s.callsign)
        .toggleClass('open', open).append($('<button type="button"></button>').attr('aria-expanded', open).append(
            $('<span class="who"></span>').append(
                $('<b></b>').text(s.callsign),
                s.heard.length > 1? $('<small></small>').text(s.heard.length + '\u00d7') : null,
                $('<small></small>').text(confidence + ' confidence').attr('title', reason)
            ),
            $('<span class="place"></span>').text(s.place || 'Unknown place'),
            $('<span class="distance"></span>').text(this.printDistance(s)),
            $('<span class="last"></span>').text(this.printWhen(s.heard[0].started))
        ));
    return open? $station.append(this.renderHeard(s)) : $station;
};

StationMap.printWhen = function(time) {
    var day = Recordings.printDay(time);
    if (day !== 'Today' && day !== 'Yesterday') {
        day = new Date(time * 1000).toLocaleDateString([], { month: 'short', day: 'numeric' });
    }
    return day + ', ' + Recordings.printTime(time);
};

// When and where a station was heard and what was said, to listen to again
StationMap.renderHeard = function(s) {
    var current = Recordings.current && Recordings.current.name, playing = !Recordings.audio.paused;
    return $('<div class="heard"></div>').append(
        s.heard.slice(0, 20).map((h) => {
            if (h.modulation === 'sstv') return this.renderSeen(h);
            var here = h.name === current, open = h.recorded && h.name === Recordings.open;
            var r = this.recordings && this.recordings[h.name];
            var $play = $('<button type="button" class="play"></button>').val(h.name).prop('disabled', !h.recorded)
                .append(
                    $('<span class="icon"></span>').html(h.recorded? Recordings.icons[here && playing? 'pause' : 'play'] : ''),
                    $('<span></span>').text(this.printWhen(h.started)),
                    $('<span class="freq"></span>').append(
                        $('<b></b>').text(Recordings.printFreq(h.frequency)),
                        $('<small></small>').text(h.recorded? h.modulation.toUpperCase() : 'Deleted')
                    )
                );
            return $('<div class="talk"></div>').attr('data-name', h.name).toggleClass('current', here).append(
                $play,
                h.recorded && r? Recordings.renderSaid(r) : null,
                open? $('<div class="transcript"></div>').append(Recordings.renderLines(h.name)) : null
            );
        }),
        $('<p></p>').text(!this.isLocated(s)? 'Not on the map, as the place is not known. ' : s.exact? '' :
            'Only the country is known, so this is just the middle of it. '
        ).append($('<a target="_blank" rel="noopener">Look up</a>').attr('href', this.lookup.replace('{}', s.callsign)))
    );
};

// A picture with the call sign in it
StationMap.renderSeen = function(h) {
    return $('<button type="button" class="seen"></button>').val(h.name).prop('disabled', !h.recorded).append(
        h.recorded? $('<img alt="" loading="lazy" />').attr('src', 'files/' + h.name) : $('<span></span>'),
        $('<span></span>').text(this.printWhen(h.started)),
        $('<span class="freq"></span>').append(
            $('<b></b>').text(Recordings.printFreq(h.frequency)),
            $('<small></small>').text(h.recorded? 'Picture' : 'Deleted')
        )
    );
};

StationMap.loadRecordings = function(callsign) {
    return Recordings.fetch('recordings.json?' + new URLSearchParams({ q: callsign })).then((data) => {
        if (this.selected !== callsign) return;
        this.recordings = Object.fromEntries(data.recordings.map((r) => [r.name, r]));
        this.render();
    }).catch(() => {});
};

// Starts over or stops, unless there is a time to play from
StationMap.play = function(name, time) {
    var callsign = this.selected;
    var go = () => {
        var r = this.recordings && this.recordings[name];
        if (!r || this.selected !== callsign) return;
        // Go on with this station, not with the whole list
        Recordings.queue = this.find(callsign).heard.map((h) => this.recordings[h.name]).filter((x) => x);
        if (time === undefined) Recordings.toggle(r);
        else Recordings.playFrom(r, time);
    };
    if (this.recordings && this.recordings[name]) return go();
    this.loadRecordings(callsign).then(go);
};

//
// Map
//

StationMap.draw = function() {
    if (!this.map) return;
    this.layer.clearLayers();
    this.markers = {};
    var home = this.receiver && [this.receiver.lat, this.receiver.lon];
    var selected = this.selected && this.find(this.selected);
    if (home && selected && this.isLocated(selected)) {
        L.polyline([home, [selected.lat, selected.lon]], { className: 'path', interactive: false }).addTo(this.layer);
    }
    if (home) {
        L.circleMarker(home, { radius: 5, className: 'home' }).bindTooltip('Your receiver').addTo(this.layer);
    }
    // Last heard on top, and the selected one above all
    this.stations.filter((s) => this.isLocated(s)).reverse()
        .sort((a, b) => (a === selected) - (b === selected))
        .forEach((s) => {
            var on = s === selected;
            // Easier to hit than what is visible
            var hit = L.circleMarker([s.lat, s.lon], { radius: 18, className: 'hit' });
            var dot = L.circleMarker([s.lat, s.lon], {
                radius: Math.min(11, 5 + s.heard.length) + (on? 3 : 0), interactive: false,
                className: 'dot' + (on? ' on' : '')
            });
            hit.bindTooltip(s.callsign, { permanent: on, direction: 'top', offset: [0, -10] });
            hit.on('click', (e) => {
                L.DomEvent.stopPropagation(e);
                this.select(s.callsign, true);
            });
            dot.addTo(this.layer);
            hit.addTo(this.layer);
            this.markers[s.callsign] = hit;
        });
};

// Show everyone but the few that are furthest away. A single one on the other
// side of the world would make the rest too small to tell apart.
StationMap.fit = function() {
    if (!this.map || !this.receiver) return;
    var stations = this.stations.filter((s) => this.isLocated(s));
    stations.sort((a, b) => Utils.distanceKm(a, this.receiver) - Utils.distanceKm(b, this.receiver));
    var points = stations.slice(0, Math.ceil(stations.length * 0.95)).map((s) => [s.lat, s.lon]);
    points.push([this.receiver.lat, this.receiver.lon]);
    this.fitted = true;
    this.map.fitBounds(points, { padding: [32, 32], maxZoom: 7 });
};

// Bring the selected station into view in the list. If it does not fit, start
// at its top when it was just chosen, and leave it where it is otherwise.
StationMap.reveal = function(chosen) {
    var station = $('.station.open')[0];
    if (!station) return;
    var fits = station.offsetHeight <= $('#stations .list')[0].clientHeight;
    if (fits || chosen) station.scrollIntoView({ block: fits? 'nearest' : 'start', behavior: 'smooth' });
};

// Chosen in the list, it comes into view on the map too
StationMap.select = function(callsign, fromMap) {
    if (this.selected === callsign) return;
    this.selected = callsign;
    this.recordings = null;
    this.render();
    if (!callsign) return;
    this.reveal(true);
    var last = this.find(callsign).heard.find((h) => h.recorded && h.modulation !== 'sstv');
    if (last) {
        Promise.all([this.loadRecordings(callsign), Recordings.showTranscript(last.name)])
            .then(() => { if (this.selected === callsign) this.reveal(true); });
    }
    if (!fromMap && this.markers[callsign]) {
        var points = L.latLngBounds([this.markers[callsign].getLatLng(), [this.receiver.lat, this.receiver.lon]]);
        if (!this.map.getBounds().contains(points)) this.map.fitBounds(points, { padding: [40, 40], maxZoom: 7 });
    }
};

$(function() { StationMap.init(); });
