//
// Print a timestamp as time passed since then, such as "5 minutes ago"
//
function fromNow(timestamp) {
    var seconds = (timestamp - Date.now()) / 1000;
    var units = { day: 86400, hour: 3600, minute: 60 };
    var unit = Object.keys(units).find((x) => Math.abs(seconds) >= units[x]);
    if (!unit) return 'a few seconds ago';
    return new Intl.RelativeTimeFormat('en').format(Math.trunc(seconds / units[unit]), unit);
}

//
// Map Manager handles web socket connection and traffic processing
//     Adapters for each map library have to implement:
//     start() that sets the map, may be async
//     receiver, placeReceiver()
//     createMarker(), createLocator(), createCall()
//     panTo(), showInfo(), calling onInfoClosed() when a bubble closes
//

// Reasonable defaults, will be overriden by server
var retention_time = 2 * 60 * 60 * 1000;
var call_retention_time = 15 * 60 * 1000;
var max_calls = 5;

// The map, once the adapter has created it
var map = null;

function MapManager(adapter) {
    var self = this;

    this.adapter = adapter;
    this.adapter.onInfoClosed = function() { self.shown = {}; };

    // Updates are queued here until there is a map
    this.updateQueue = [];

    // What the information bubble shows, a callsign or a locator
    this.shown = {};

    // What to show as soon as it is known
    this.expected = Object.fromEntries(new URLSearchParams(window.location.search));

    // Determine web socket URL
    var protocol = window.location.protocol.match(/https/) ? 'wss' : 'ws';
    var href = (window.location.origin + window.location.pathname).replace(/\/[^\/]*$/,'');
    href = protocol + '://' + href.split('://')[1];
    this.ws_url = href + (href.endsWith('/')? '':'/') + 'ws/';

    // Reset everything for now
    this.reconnect_timeout = false;
    this.config = {};

    // Markers management (features, APRS, AIS, HFDL, etc)
    this.mman = new MarkerManager();

    // Locators management (FT8, FT4, WSPR, etc)
    this.lman = new LocatorManager();

    // Calls management (FT8, etc)
    this.cman = new CallManager();

    // Fade out / remove positions after time
    setInterval(function() {
        self.lman.ageAll();
        self.mman.ageAll();
        self.cman.ageAll();
    }, 15000);

    // When stuff loads...
    $(function() {
        // Create map legend selectors
        self.setupLegendFilters($('.openwebrx-map-legend'));

        // Create clock display
        self.clock = new Clock($('#openwebrx-clock-utc'));

        // Clicking clock display toggles legend box on/off
        $('#openwebrx-clock-utc').css('cursor', 'pointer').on('click', function() {
            self.toggleLegend();
        });

        // Toggle color modes on click
        $('#openwebrx-map-colormode').on('change', function() {
            var colorMode = $(this).val();
            self.lman.setColorMode(colorMode);
            self.cman.setColorMode(colorMode);
            LS.save('mapColorMode', colorMode);
        });

        // Restore saved control settings
        if (LS.has('openwebrx-map-selectors'))
            self.toggleLegend(LS.loadBool('openwebrx-map-selectors'));
        if (LS.has('mapColorMode')) {
            var colorMode = LS.loadStr('mapColorMode');
            self.lman.setColorMode(colorMode);
            self.cman.setColorMode(colorMode);
            $('#openwebrx-map-colormode').val(colorMode);
        }
    });

    // Connect web socket
    this.connect();
}

//
// Process a message received over web socket
//
MapManager.prototype.process = function(e) {
    if (typeof e.data != 'string') {
        console.error('unsupported binary data on websocket; ignoring');
        return
    }

    if (e.data.substr(0, 16) == 'CLIENT DE SERVER') {
        return
    }

    try {
        var json = JSON.parse(e.data);
        switch (json.type) {
            case 'update':
                this.processUpdates(json.value);
                break;

            case 'receiver_details':
                $().ready(function () { // make sure header is loaded
                    $('.webrx-top-container').header().setDetails(json.value);
                });
                break;

            case 'config':
                Object.assign(this.config, json.value);
                if ('receiver_gps' in this.config) {
                    // Save receiver location
                    Utils.setReceiverPos(this.config.receiver_gps);
                    // Passing API key even if this particular map
                    // engine does not need it (Google Maps do)
                    this.initializeMap(
                        this.config.receiver_gps,
                        this.config.google_maps_api_key,
                        this.config.openweathermap_api_key
                    );
                }
                if ('map_position_retention_time' in this.config) {
                    retention_time = this.config.map_position_retention_time * 1000;
                }
                if ('map_call_retention_time' in this.config) {
                    call_retention_time = this.config.map_call_retention_time * 1000;
                }
                if ('map_max_calls' in this.config) {
                    max_calls = this.config.map_max_calls;
                }
                if ('callsign_url' in this.config) {
                    Utils.setCallsignUrl(this.config.callsign_url);
                }
                if ('vessel_url' in this.config) {
                    Utils.setVesselUrl(this.config.vessel_url);
                }
                if ('flight_url' in this.config) {
                    Utils.setFlightUrl(this.config.flight_url);
                }
                if ('modes_url' in this.config) {
                    Utils.setIcaoUrl(this.config.modes_url);
                }
                break;

            default:
                console.warn('received message of unknown type: ' + json.type);
        }
    } catch (e) {
        // Don't lose exception
        console.error(e);
    }
};

//
// Connect web socket
//
MapManager.prototype.connect = function() {
    var ws = new WebSocket(this.ws_url);
    var self = this;

    // When socket opens...
    ws.onopen = function() {
        ws.send("SERVER DE CLIENT client=map.js type=map");
        self.reconnect_timeout = false
    };

    // When socket closes...
    ws.onclose = function() {
        // Clear map
        if (self.adapter.receiver) self.adapter.receiver.setMap();
        self.mman.clear();
        self.lman.clear();
        self.cman.clear();

        if (self.reconnect_timeout) {
            // Max value: roundabout 8 and a half minutes
            self.reconnect_timeout = Math.min(self.reconnect_timeout * 2, 512000);
        } else {
            // Initial value: 1s
            self.reconnect_timeout = 1000;
        }

        // Try reconnecting after timeout
        setTimeout(function() { self.connect(); }, self.reconnect_timeout);
    };

    // When socket receives a message...
    ws.onmessage = function(e) {
        self.process(e);
    }

    // When socket gets an error...
    //ws.onerror = function() {
    //    console.info("websocket error");
    //};

    // http://stackoverflow.com/questions/4812686/closing-websocket-correctly-html5-javascript
    window.onbeforeunload = function() {
        ws.onclose = function () {};
        ws.close();
    };
};

//
// Create map if there is none yet, place receiver on it
//
MapManager.prototype.initializeMap = async function(receiver_gps, api_key, weather_key) {
    try {
        // The page may not have its map element yet
        await $.ready;
        if (!this.started) this.started = this.adapter.start(receiver_gps, api_key, weather_key);
        await this.started;
    } catch (e) {
        console.error('cannot create map', e);
        this.started = null;
        return;
    }

    this.adapter.placeReceiver(this.config.receiver_gps, this.config.receiver_name, () => {
        this.adapter.showInfo(this.adapter.receiver,
            '<h3>' + this.config.receiver_name + '</h3><div>Receiver location</div>'
        );
        this.shown = {};
    });

    // Process any accumulated updates
    var updates = this.updateQueue;
    this.updateQueue = [];
    this.processUpdates(updates);
};

//
// Process position and call updates
//
MapManager.prototype.processUpdates = function(updates) {
    if (!map) {
        this.updateQueue = this.updateQueue.concat(updates);
        return;
    }

    updates.forEach((update) => {
        if ('caller' in update) {
            var call = this.adapter.createCall();
            call.create(update, map);
            this.cman.add(call);
        } else if (update.location.type === 'latlon') {
            this.updateMarker(update);
        } else if (update.location.type === 'locator') {
            this.updateLocator(update);
        }
    });
};

MapManager.prototype.getMarkerKind = function(mode) {
    switch (mode) {
        case 'HFDL': case 'VDL2': case 'ADSB':
        case 'ACARS': case 'UAT':
            return 'aircraft';
        case 'APRS': case 'AIS': case 'HDR': case 'SONDE': case 'Meshtastic':
            return 'aprs';
        case 'KiwiSDR': case 'WebSDR': case 'OpenWebRX':
        case 'Stations': case 'Repeaters':
            return 'feature';
        default:
            return 'simple';
    }
};

MapManager.prototype.updateMarker = function(update) {
    var id = update.callsign;
    var kind = this.getMarkerKind(update.mode);
    var marker = this.mman.find(id);

    // If new item, create a new marker for it
    if (!marker) {
        marker = this.adapter.createMarker(kind);
        marker.kind = kind;
        this.mman.add(id, marker);
        marker.addListener('click', () => this.showMarker(id));
    }

    // Keep track of new marker types as they may change
    this.mman.addType(update.mode);

    // Update marker attributes and age
    marker.update(update);

    // Apply marker options, features have a symbol and color by type
    var symbol = update.location.symbol;
    var color  = update.location.color;
    if (marker.kind === 'feature') {
        symbol = symbol || this.mman.getSymbol(update.mode);
        color  = color || this.mman.getColor(update.mode);
    }
    if (symbol) {
        marker.setMarkerOptions({
            symbol : symbol,
            color  : color,
            course : update.location.course,
            speed  : update.location.speed
        });
    }

    // Assign marker to map
    marker.setMap(this.mman.isEnabled(update.mode)? map : null);

    if (this.expected.callsign === id) {
        delete this.expected.callsign;
        this.adapter.panTo(marker.position);
        this.showMarker(id);
    } else if (this.shown.callsign === id) {
        this.showMarker(id);
    }
};

MapManager.prototype.updateLocator = function(update) {
    var id = update.location.locator;
    var locator = this.lman.find(id);

    // If new item, create a new locator for it
    if (!locator) {
        locator = this.adapter.createLocator();
        this.lman.add(id, locator);
        locator.addListener('click', () => this.showLocator(id));
    }

    // Update locator attributes, center, age
    this.lman.update(id, update, map);

    if (this.expected.locator === id) {
        delete this.expected.locator;
        this.adapter.panTo(locator.center);
        this.showLocator(id);
    } else if (this.shown.locator === id) {
        this.showLocator(id);
    }
};

//
// Show information bubble for a marker
//
MapManager.prototype.showMarker = function(callsign) {
    var marker = this.mman.find(callsign);
    this.adapter.showInfo(marker, marker.getInfoHTML(callsign, this.adapter.receiver));
    this.shown = { callsign: callsign };
};

//
// Show information bubble for a locator
//
MapManager.prototype.showLocator = function(id) {
    var locator = this.lman.find(id);
    // Nothing to tell when hidden by the legend
    if (!locator.getColor()) return;
    this.adapter.showInfo(locator, this.lman.getInfoHTML(id, locator.center, this.adapter.receiver));
    this.shown = { locator: id };
};

//
// Set up legend filter toggles inside given HTML element.
//
MapManager.prototype.setupLegendFilters = function($legend) {
    var self = this;

    var $content = $legend.find('.content');
    $content.on('click', 'li', function() {
        var $el = $(this);
        var $lis = $content.find('li');
        if ($lis.hasClass('disabled') && !$el.hasClass('disabled')) {
            $lis.removeClass('disabled');
            self.lman.setFilter();
            self.cman.setFilter();
        } else {
            $el.removeClass('disabled');
            $lis.filter(function() {
                return this != $el[0]
            }).addClass('disabled');
            self.lman.setFilter($el.data('selector'));
            self.cman.setFilter($el.data('selector'));
        }
    });

    $legend.find('.features').on('click', 'li', function() {
        var $el = $(this);
        var onoff = $el.hasClass('disabled');
        if (onoff) {
            $el.removeClass('disabled');
        } else {
            $el.addClass('disabled');
        }
        self.mman.toggle(map, $el.data('selector'), onoff);
    });
};

//
// Toggle map legend
//
MapManager.prototype.toggleLegend = function(on) {
    var el = document.getElementById('openwebrx-map-selectors');
    if (el) {
        if (typeof(on) === 'undefined') on = el.style.display === 'none';
        el.style.display = on? 'block' : 'none';
        LS.save('openwebrx-map-selectors', on);
    }
};
