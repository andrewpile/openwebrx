//
// Map of the stations that were heard in recordings, or seen in pictures
//

function StationMap() {}

StationMap.nouns = ['station', 'stations'];
StationMap.empty = 'Nobody yet. Stations show up here once their call sign is heard in a recording or seen in a picture.';
StationMap.facets = [['band', 'Band'], ['kind', 'Heard or seen'], ['confidence', 'Confidence', ['High', 'Medium', 'Low']]];
StationMap.ages = [[3600, 'Last hour'], [86400, 'Last day'], [604800, 'Last week']];
StationMap.stations = [];
StationMap.receiver = null;
StationMap.lookup = '';
StationMap.loaded = false;
StationMap.failed = false;
// Recordings of the selected station, by name
StationMap.recordings = null;

// How likely it is that a call sign was heard right
StationMap.confidence = {
    high: ['High', 'Came up more than once'],
    medium: ['Medium', 'Came up once, clearly'],
    low: ['Low', 'Came up once, may be a mistake']
};

StationMap.init = function() {
    var me = this;
    $('#stations').on('click', '.heard .play', function() {
        me.play(this.value);
    }).on('click', '.heard .seen', function() {
        Pictures.open(this.value);
    }).on('click', '.heard .said', function() {
        var name = $(this).closest('.talk').data('name');
        Recordings.showTranscript(Recordings.open === name? null : name);
    }).on('click', '.heard .transcript button', function() {
        me.play($(this).closest('.talk').data('name'), parseFloat(this.value));
    });
};

StationMap.start = function() {
    this.refresh();
    this.timer = setInterval(() => { if (!document.hidden) this.refresh(); }, 60000);
};

StationMap.stop = function() {
    clearInterval(this.timer);
};

StationMap.refresh = function() {
    return Recordings.fetch('stations.json').then((data) => {
        this.stations = data.stations;
        this.receiver = data.receiver;
        this.lookup = data.lookup;
        this.loaded = true;
        this.failed = false;
    }).catch(() => { this.failed = true; }).then(() => MapView.render());
};

StationMap.items = function() {
    return this.stations.map((s) => {
        var [confidence, reason] = this.confidence[s.confidence];
        return {
            id: s.callsign, name: s.callsign, place: s.place, lat: s.lat, lon: s.lon, exact: s.exact,
            tags: [[confidence + ' confidence', reason]],
            reports: s.heard.map((h) => Object.assign({
                time: h.started, confidence: confidence, kind: h.modulation === 'sstv'? 'Picture' : 'Voice'
            }, h))
        };
    });
};

StationMap.select = function(item) {
    this.recordings = null;
    var last = item.reports.find((h) => h.recorded && h.modulation !== 'sstv');
    if (!last) return;
    Promise.all([this.loadRecordings(item.id), Recordings.showTranscript(last.name)])
        .then(() => { if (this.isSelected(item.id)) MapView.reveal(true); });
};

StationMap.isSelected = function(callsign) {
    return MapView.source() === this && MapView.selected === callsign;
};

// When and where a station was heard and what was said, to listen to again
StationMap.renderDetails = function(item) {
    var current = Recordings.current && Recordings.current.name, playing = !Recordings.audio.paused;
    return $('<div class="heard"></div>').append(
        item.reports.slice(0, 20).map((h) => {
            if (h.modulation === 'sstv') return this.renderSeen(h);
            var here = h.name === current, open = h.recorded && h.name === Recordings.open;
            var r = this.recordings && this.recordings[h.name];
            var $play = $('<button type="button" class="play"></button>').val(h.name).prop('disabled', !h.recorded)
                .append(
                    $('<span class="icon"></span>').html(h.recorded? Recordings.icons[here && playing? 'pause' : 'play'] : ''),
                    $('<span></span>').text(MapView.printWhen(h.started)),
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
        $('<p></p>').text(!MapView.isLocated(item)? 'Not on the map, as the place is not known. ' : item.exact? '' :
            'Only the country is known, so this is just the middle of it. '
        ).append($('<a target="_blank" rel="noopener">Look up</a>').attr('href', this.lookup.replace('{}', item.id)))
    );
};

// A picture with the call sign in it
StationMap.renderSeen = function(h) {
    return $('<button type="button" class="seen"></button>').val(h.name).prop('disabled', !h.recorded).append(
        h.recorded? $('<img alt="" loading="lazy" />').attr('src', 'files/' + h.name) : $('<span></span>'),
        $('<span></span>').text(MapView.printWhen(h.started)),
        $('<span class="freq"></span>').append(
            $('<b></b>').text(Recordings.printFreq(h.frequency)),
            $('<small></small>').text(h.recorded? 'Picture' : 'Deleted')
        )
    );
};

StationMap.loadRecordings = function(callsign) {
    return Recordings.fetch('recordings.json?' + new URLSearchParams({ q: callsign })).then((data) => {
        if (!this.isSelected(callsign)) return;
        this.recordings = Object.fromEntries(data.recordings.map((r) => [r.name, r]));
        MapView.render();
    }).catch(() => {});
};

// Starts over or stops, unless there is a time to play from
StationMap.play = function(name, time) {
    var callsign = MapView.selected;
    var go = () => {
        var r = this.recordings && this.recordings[name];
        if (!r || !this.isSelected(callsign)) return;
        // Go on with this station, not with the whole list
        Recordings.queue = MapView.find(callsign).reports.map((h) => this.recordings[h.name]).filter((x) => x);
        if (time === undefined) Recordings.toggle(r);
        else Recordings.playFrom(r, time);
    };
    if (this.recordings && this.recordings[name]) return go();
    this.loadRecordings(callsign).then(go);
};

MapView.sources.voices = StationMap;

$(function() { StationMap.init(); });
