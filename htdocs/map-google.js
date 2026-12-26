//
// Google Maps adapter for the MapManager
//

var GoogleMap = {
    // Receiver location marker
    receiver: null,

    // Information bubble window
    infoWindow: null,

    start: async function(receiver_gps, api_key) {
        await $.getScript("https://maps.googleapis.com/maps/api/js?key=" + api_key);
        // Map item classes extend the ones from Google
        await $.getScript('static/lib/GoogleMaps.js');

        // Create a map instance
        map = new google.maps.Map($('.openwebrx-map')[0], {
            zoomControl:       true,
            cameraControl:     false,
            mapTypeControl:    true,
            scaleControl:      true,
            streetViewControl: true,
            rotateControl:     true,
            fullscreenControl: true,
            center : { lat: receiver_gps.lat, lng: receiver_gps.lon },
            zoom   : 5,
        });

        // Load and initialize day-and-night overlay
        $.getScript("static/lib/nite-overlay.js").done(function() {
            nite.init(map);
            setInterval(function() { nite.refresh() }, 10000); // every 10s
        });

        // Move legend into the map
        map.controls[google.maps.ControlPosition.LEFT_BOTTOM].push($(".openwebrx-map-legend")[0]);
    },

    placeReceiver: function(receiver_gps, name, onClick) {
        if (!this.receiver) {
            this.receiver = new google.maps.Marker();
            this.receiver.addListener('click', onClick);
        }

        this.receiver.setOptions({
            map      : map,
            position : { lat: receiver_gps.lat, lng: receiver_gps.lon },
            title    : name
        });
    },

    createMarker: function(kind) {
        switch (kind) {
            case 'aircraft': return new GAircraftMarker();
            case 'aprs':     return new GAprsMarker();
            case 'feature':  return new GFeatureMarker();
            default:         return new GSimpleMarker();
        }
    },

    createLocator: function() {
        return new GLocator();
    },

    createCall: function() {
        return new GCall();
    },

    panTo: function(position) {
        map.panTo(position);
    },

    showInfo: function(item, html) {
        if (!this.infoWindow) {
            this.infoWindow = new google.maps.InfoWindow();
            this.infoWindow.addListener('closeclick', () => this.onInfoClosed());
        }

        this.infoWindow.setContent(html);
        if (item instanceof GLocator) {
            this.infoWindow.setPosition(item.center);
            this.infoWindow.open(map);
        } else {
            this.infoWindow.open(map, item);
        }
    }
};

// Web socket connection management, message processing
var mapManager = new MapManager(GoogleMap);
