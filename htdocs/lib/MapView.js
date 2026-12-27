//
// Map on the recordings page, with the list and the filter that go with it.
// What is on it comes from sources, one for each view:
//
//     nouns          What to call one, and several
//     empty          What to say when there is nothing
//     facets         What to filter by: [key of a report, title], and the order of
//                    the values unless it is by name
//     ages           How long ago to choose from: [seconds, title]
//     receiver       Where the receiver is, once known
//     start(), stop()        The view is shown, or no longer
//     items()                Everything there is, in the order to list it
//     renderDetails(item)    What the list shows for the selected one
//     select(item)           Optional, one was selected
//     lookup(item)           Optional, address with more about one, and its title
//     tune(item)             Optional, frequency and modulation to listen to
//     lines(matches)         Optional, pairs of places to connect
//
// An item has an id, name, place, lat, lon, whether that is exact, tags to
// show next to the name as [text, explanation], and reports. Those have the
// time and the facets, the filter leaves only the ones that match.
//

function MapView() {}

MapView.sources = {};
MapView.view = 'voices';
MapView.shown = false;
MapView.filters = {};
MapView.filtering = false;
MapView.selected = null;
// Items at the same spot, once that has been chosen on the map
MapView.spot = null;
// What a link asked for, until it is found
MapView.wanted = null;
MapView.fitted = {};

// How many rows to add to the list at a time
MapView.page = 200;
MapView.limit = MapView.page;
// Dots closer than this many pixels become one
MapView.near = 14;

MapView.init = function() {
    var me = this;
    $('#stations').on('click', '.station > button', function() {
        var id = String($(this).parent().data('id'));
        me.select(me.selected === id? null : id, false);
    }).on('click', '.chips button', function() {
        me.toggle($(this).closest('.chips').data('key'), this.value);
    }).on('click', '.clear', () => {
        // Showing everything around a spot again leaves the filter
        if (!this.spot) return this.clear();
        this.spot = null;
        this.render();
    }).on('click', '.more', () => {
        this.limit += this.page;
        this.render();
    });
    $('#map-search').on('input', function() { me.searchFor(this.value); });
    $('#map-filter').on('click', () => {
        this.filtering = !this.filtering;
        this.render();
        if (this.filtering) $('#stations .list')[0].scrollTop = 0;
    });
    window.addEventListener('hashchange', () => this.route());
    this.route();
};

// The address is #map, #map=digital, or #map=digital,callsign=W1AW
MapView.route = function() {
    var [name, ...params] = window.location.hash.slice(1).split(',');
    var [page, view] = name.split('=');
    if (page !== 'map') return this.hide();
    params = new URLSearchParams(params.join('&'));
    this.wanted = params.has('callsign') || params.has('locator')? Object.fromEntries(params) : null;
    this.show(view in this.sources? view : 'voices');
};

MapView.hide = function() {
    if (!this.shown) return;
    this.shown = false;
    $('body').removeClass('map-view');
    this.source().stop();
};

MapView.show = function(view) {
    if (this.shown && view === this.view) return;
    if (this.shown) this.source().stop();
    this.shown = true;
    this.view = view;
    this.selected = this.spot = null;
    this.limit = this.page;
    $('body').addClass('map-view');
    $('#map-views a').each(function() {
        $(this).attr('aria-current', this.id === 'map-view-' + view? 'page' : null);
    });
    $('#map-search').val(this.filter().text);
    $('#stations .list')[0].scrollTop = 0;
    window.scrollTo(0, 0);
    this.source().start();
    this.render();
    this.load().then(() => {
        if (!this.map) return;
        this.map.invalidateSize();
        this.render();
    });
};

MapView.source = function() {
    return this.sources[this.view];
};

//
// Filter
//

MapView.filter = function() {
    var defaults = this.source().defaults || {};
    return this.filters[this.view] = this.filters[this.view] || { text: '', age: 0, facets: Object.assign({}, defaults) };
};

// Whether a report has what was chosen, in every facet that has a choice
MapView.matches = function(report) {
    var filter = this.filter();
    return (!filter.age || report.time > Date.now() / 1000 - filter.age)
        && Object.entries(filter.facets).every(([key, values]) => !values.length || values.includes(report[key]));
};

MapView.search = function(items) {
    var words = this.filter().text.toLowerCase().split(/\s+/).filter((x) => x);
    return items.filter((item) => {
        var text = (item.name + ' ' + (item.place || '') + ' ' + (item.search || '')).toLowerCase();
        return words.every((word) => text.includes(word));
    }).map((item) => Object.assign({}, item, { reports: item.reports.filter((r) => this.matches(r)) }))
        .filter((item) => item.reports.length);
};

MapView.searchFor = function(text) {
    this.filter().text = text;
    if ($('#map-search').val() !== text) $('#map-search').val(text);
    this.filterChanged();
};

MapView.countFilters = function() {
    var filter = this.filter();
    return Object.values(filter.facets).flat().length + (filter.age? 1 : 0);
};

MapView.toggle = function(key, value) {
    var filter = this.filter();
    if (key === 'age') {
        filter.age = parseInt(value);
    } else {
        var values = filter.facets[key] || [];
        filter.facets[key] = values.includes(value)? values.filter((x) => x !== value) : values.concat(value);
    }
    this.filterChanged();
};

MapView.clear = function() {
    this.filters[this.view] = { text: '', age: 0, facets: {} };
    $('#map-search').val('');
    this.filterChanged();
};

MapView.filterChanged = function() {
    this.spot = null;
    this.limit = this.page;
    this.render();
    // Go to what is left, unless some of it is in view
    if (!this.map) return;
    var located = this.items.filter((item) => this.isLocated(item)), bounds = this.map.getBounds();
    if (located.length && !located.some((item) => bounds.contains([item.lat, item.lon]))) this.fit();
};

MapView.renderFilter = function(all) {
    if (!this.filtering) return [];
    var source = this.source(), filter = this.filter();
    var chips = (key, title, choices, chosen) => $('<fieldset class="chips"></fieldset>').attr('data-key', key).append(
        $('<legend></legend>').text(title),
        choices.map(([value, name, count]) => $('<button type="button"></button>').val(value).text(name)
            .attr('aria-pressed', chosen.includes(value))
            .append(count? $('<small></small>').text(count) : null))
    );
    var groups = source.facets.map(([key, title, order]) => {
        var counts = {}, chosen = filter.facets[key] || [];
        chosen.forEach((value) => { counts[value] = 0; });
        all.forEach((item) => new Set(item.reports.map((r) => r[key])).forEach((value) => {
            if (value) counts[value] = (counts[value] || 0) + 1;
        }));
        var values = Object.keys(counts).sort((a, b) => order? order.indexOf(a) - order.indexOf(b) :
            a.localeCompare(b, undefined, { numeric: true }));
        // Nothing to choose from
        if (values.length < 2 && !chosen.length) return null;
        return chips(key, title, values.map((value) => [value, value, counts[value]]), chosen);
    });
    if (source.ages.length) {
        groups.push(chips('age', 'Heard', [['0', 'Any time']].concat(source.ages.map(([age, name]) => [String(age), name])), [String(filter.age)]));
    }
    return groups.concat(
        $('<p class="old-map"></p>').append('<a href="map?type=leaflet">Old map, with streets and weather</a>')
    );
};

//
// List
//

// Later is soon enough when there is a lot to come
MapView.renderSoon = function() {
    if (!this.shown || this.soon) return;
    this.soon = setTimeout(() => {
        this.soon = null;
        if (this.shown) this.render();
    }, 1000);
};

MapView.find = function(id) {
    return this.items.find((item) => item.id === id);
};

MapView.isLocated = function(item) {
    return typeof item.lat === 'number';
};

MapView.printCount = function(count) {
    return count.toLocaleString() + ' ' + this.source().nouns[count === 1? 0 : 1];
};

MapView.printDistance = function(item) {
    var receiver = this.source().receiver;
    if (!this.isLocated(item) || !receiver) return '';
    var km = Utils.distanceKm(item, receiver);
    var miles = /-(US|GB|LR|MM)\b/.test(navigator.language);
    return (item.exact? '' : '~') + Math.round(miles? km / 1.609344 : km).toLocaleString() + (miles? ' mi' : ' km');
};

MapView.printWhen = function(time) {
    var day = Recordings.printDay(time);
    if (day !== 'Today' && day !== 'Yesterday') {
        day = new Date(time * 1000).toLocaleDateString([], { month: 'short', day: 'numeric' });
    }
    return day + ', ' + Recordings.printTime(time);
};

MapView.render = function() {
    if (!this.shown) return;
    var source = this.source(), all = source.items(), filters = this.countFilters();
    this.items = this.search(all);
    if (this.selected && !this.find(this.selected)) this.selected = null;
    if (this.spot && !this.items.some((item) => this.spot.includes(item.id))) this.spot = null;

    var list = this.spot? this.items.filter((item) => this.spot.includes(item.id)) : this.items;
    var rows = list.slice(0, this.limit), selected = list.find((item) => item.id === this.selected);
    if (selected && !rows.includes(selected)) rows.unshift(selected);

    $('#map-search').attr('placeholder', all.length? 'Search ' + all.length.toLocaleString() : 'Search');
    $('#map-filter').attr('aria-expanded', this.filtering).text(filters? 'Filter ' + filters : 'Filter')
        .toggleClass('on', filters > 0);
    Recordings.update('#filter-panel', this.renderFilter(all));
    var narrowed = this.spot || list.length < all.length;
    Recordings.update('#stations .status', narrowed? [
        $('<span></span>').text(this.spot? this.printCount(list.length) + ' here' :
            list.length.toLocaleString() + ' of ' + this.printCount(all.length)),
        $('<button type="button" class="clear"></button>').text(this.spot? 'Show all' : 'Clear')
    ] : []);
    Recordings.update('#stations .rows', rows.map((item) => this.renderItem(item)));
    $('#stations .more').prop('hidden', list.length <= this.limit);
    $('#stations-message').prop('hidden', list.length > 0)
        .text(all.length? 'Nothing matches the filter.' : source.failed? 'Can not reach the receiver.' : source.loaded? source.empty : 'Loading\u2026');
    Recordings.markLine();
    if (this.map && source.receiver && !this.fitted[this.view] && this.items.length) this.fit();
    this.draw();
};

MapView.renderItem = function(item) {
    var open = item.id === this.selected, last = item.reports[0].time;
    var $item = $('<li class="station"></li>').attr('data-id', item.id)
        .toggleClass('open', open).append($('<button type="button" class="open-item"></button>').attr('aria-expanded', open).append(
            $('<span class="who"></span>').append(
                $('<b></b>').text(item.name),
                item.reports.length > 1? $('<small></small>').text(item.reports.length + '\u00d7') : null,
                item.tags.map(([text, title]) => $('<small></small>').text(text).attr('title', title))
            ),
            $('<span class="place"></span>').text(item.place || 'Unknown place'),
            $('<span class="distance"></span>').text(this.printDistance(item)),
            $('<span class="last"></span>').text(last? this.printWhen(last) : '')
        ));
    return open? $item.append(this.source().renderDetails(item).prepend(this.renderLinks(item))) : $item;
};

// Tunes to any frequency that the receiver has a band for
MapView.renderTune = function(target, text) {
    if (!target || !Utils.findBand(target.frequency, Recordings.bands)) return null;
    return $('<a class="tune"></a>').text(text)
        .attr('href', './#goto=' + target.frequency + ',mod=' + target.modulation)
        .attr('aria-label', 'Tune in to ' + Recordings.printFreq(target.frequency) + ' MHz');
};

MapView.renderLinks = function(item) {
    var source = this.source(), [url, title] = source.lookup? source.lookup(item) : [];
    var link = (text, url) => $('<a target="_blank" rel="noopener noreferrer"></a>').attr('href', url).text(text);
    return $('<p class="links"></p>').append(
        source.tune? this.renderTune(source.tune(item), 'Tune in') : null,
        /^https?:\/\//.test(url)? link(title, url) : null,
        this.isLocated(item)? link('Google Maps', 'https://www.google.com/maps/search/?api=1&query=' + item.lat + ',' + item.lon) : null
    );
};

// Bring the selected one into view in the list. If it does not fit, start
// at its top when it was just chosen, and leave it where it is otherwise.
MapView.reveal = function(chosen) {
    var item = $('.station.open')[0];
    if (!item) return;
    var fits = item.offsetHeight <= $('#stations .list')[0].clientHeight - $('#stations .bar')[0].offsetHeight;
    if (fits || chosen) item.scrollIntoView({ block: fits? 'nearest' : 'start', behavior: 'smooth' });
};

// Chosen in the list, it comes into view on the map too
MapView.select = function(id, fromMap) {
    if (this.selected === id) return;
    this.selected = id;
    this.render();
    var item = id && this.find(id);
    if (!item) return;
    this.reveal(true);
    if (this.source().select) this.source().select(item);
    if (fromMap || !this.map || !this.isLocated(item)) return;
    var receiver = this.source().receiver;
    var points = L.latLngBounds([[item.lat, item.lon], [receiver.lat, receiver.lon]]);
    if (!this.map.getBounds().contains(points)) this.map.fitBounds(points, { padding: [40, 40], maxZoom: 7 });
};

// Several at once, too close to tell apart on the map
MapView.selectSpot = function(ids) {
    this.spot = ids;
    this.selected = null;
    this.limit = this.page;
    this.render();
    $('#stations .list')[0].scrollTop = 0;
};

//
// Map
//

// Leaflet, and the outlines of land and borders. All from the receiver, so it
// works without the internet, and nobody else learns where one looks.
MapView.load = function() {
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

MapView.create = function(world) {
    $('#map').empty();
    this.map = L.map('map', { zoomControl: false, zoomSnap: 0.5, minZoom: 1, maxZoom: 9 }).setView([40, -95], 3);
    L.control.zoom({ position: 'bottomleft' }).addTo(this.map);
    this.map.attributionControl.setPrefix(false)
        .addAttribution('Natural Earth, <a href="https://www.geonames.org" target="_blank" rel="noopener">GeoNames</a>');
    L.geoJSON(world, { interactive: false, style: (f) => ({ className: f.properties.kind }) }).addTo(this.map);
    this.layer = L.layerGroup().addTo(this.map);
    this.map.on('click', () => {
        this.spot = null;
        if (this.selected) this.select(null, false);
        else this.render();
    });
    this.map.on('zoomend', () => this.draw());
    // The player takes some of its room
    new ResizeObserver(() => {
        this.map.invalidateSize();
        this.reveal();
    }).observe($('#map')[0]);
};

// Put items together that would cover each other
MapView.group = function(items) {
    var groups = [], cells = {}, near = this.near;
    items.forEach((item) => {
        var p = this.map.project([item.lat, item.lon]);
        var x = Math.floor(p.x / near), y = Math.floor(p.y / near), group;
        for (var i = x - 1; i <= x + 1 && !group; i++) {
            for (var j = y - 1; j <= y + 1 && !group; j++) {
                group = (cells[i + ' ' + j] || []).find((g) => g.at.distanceTo(p) < near);
            }
        }
        if (!group) {
            groups.push(group = { at: p, items: [] });
            (cells[x + ' ' + y] = cells[x + ' ' + y] || []).push(group);
        }
        group.items.push(item);
    });
    return groups.map((g) => g.items);
};

MapView.draw = function() {
    if (!this.map || !this.shown) return;
    var source = this.source(), selected = this.selected && this.find(this.selected);
    var located = this.items.filter((item) => this.isLocated(item) && item !== selected);
    // The last ones on top, and the selected one above all
    var groups = this.group(located).reverse();
    if (selected && this.isLocated(selected)) groups.push([selected]);
    var lines = source.lines? source.lines((r) => this.matches(r)) : [];
    var home = source.receiver && [source.receiver.lat, source.receiver.lon];
    if (home && selected && this.isLocated(selected)) lines.push([home, [selected.lat, selected.lon]]);

    // Leave it alone while nothing changes, there may be many
    var state = JSON.stringify([this.view, this.map.getZoom(), home, lines, this.selected, this.spot,
        groups.map((g) => g.map((item) => [item.id, item.lat, item.lon, item.reports.length]))]);
    if (state === this.drawn) return;
    this.drawn = state;

    this.layer.clearLayers();
    lines.forEach((line) => L.polyline(line, { className: 'path', interactive: false }).addTo(this.layer));
    groups.forEach((items) => {
        var at = [items[0].lat, items[0].lon], one = items.length === 1;
        var on = items[0] === selected || !!this.spot && items.some((item) => this.spot.includes(item.id));
        var reports = items.reduce((sum, item) => sum + item.reports.length, 0);
        L.circleMarker(at, {
            radius: Math.min(14, 4.5 + 1.5 * Math.sqrt(reports)) + (on? 3 : 0), interactive: false,
            className: 'dot' + (on? ' on' : '')
        }).addTo(this.layer);
        // Easier to hit than what is visible
        L.circleMarker(at, { radius: 18, className: 'hit' })
            .bindTooltip(document.createTextNode(one? items[0].name : this.printCount(items.length)),
                { permanent: items[0] === selected, direction: 'top', offset: [0, -10] })
            .on('click', (e) => {
                L.DomEvent.stopPropagation(e);
                if (one) this.select(items[0].id, true);
                else this.selectSpot(items.map((item) => item.id));
            }).addTo(this.layer);
    });
    // Not in the way of what is under it
    if (home) L.circleMarker(home, { radius: 5, className: 'home', interactive: false }).addTo(this.layer);
};

// Show everyone but the few that are furthest away. A single one on the other
// side of the world would make the rest too small to tell apart.
MapView.fit = function() {
    var receiver = this.source().receiver;
    if (!this.map || !receiver) return;
    var items = this.items.filter((item) => this.isLocated(item));
    items.sort((a, b) => Utils.distanceKm(a, receiver) - Utils.distanceKm(b, receiver));
    var points = items.slice(0, Math.ceil(items.length * 0.95)).map((item) => [item.lat, item.lon]);
    points.push([receiver.lat, receiver.lon]);
    this.fitted[this.view] = true;
    this.map.fitBounds(points, { padding: [32, 32], maxZoom: 7 });
};

$(function() { MapView.init(); });
