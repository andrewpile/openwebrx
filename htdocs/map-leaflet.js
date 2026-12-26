var mapSources = [
    {
        name: 'OpenStreetMap',
        url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        options: {
            maxZoom: 19,
            attribution: '© OpenStreetMap'
        },
    },
    {
        name: 'OpenTopoMap',
        url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
        options: {
            maxZoom: 17,
            attribution: 'Map data: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, <a href="http://viewfinderpanoramas.org">SRTM</a> | Map style: &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC-BY-SA</a>)'
        }
    },
    {
        name: 'Esri WorldTopo',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
        config: {
            attribution: 'Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ, TomTom, Intermap, iPC, USGS, FAO, NPS, NRCAN, GeoBase, Kadaster NL, Ordnance Survey, Esri Japan, METI, Esri China (Hong Kong), and the GIS User Community'
        }
    },
    {
        name: 'Esri WorldStreet',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
        options: {
            attribution: 'Tiles &copy; Esri &mdash; Source: Esri, DeLorme, NAVTEQ, USGS, Intermap, iPC, NRCAN, Esri Japan, METI, Esri China (Hong Kong), Esri (Thailand), TomTom, 2012'
        }
    },
    {
        name: 'Esri WorldImagery',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        options: {
            attribution: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community'
        }
    },
    {
        name: 'Esri NatGeoWorld',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/NatGeo_World_Map/MapServer/tile/{z}/{y}/{x}',
        options: {
            attribution: 'Tiles &copy; Esri &mdash; National Geographic, Esri, DeLorme, NAVTEQ, UNEP-WCMC, USGS, NASA, ESA, METI, NRCAN, GEBCO, NOAA, iPC',
            maxZoom: 16
        }
    },
    {
        name: 'Esri WorldGray',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
        options: {
            attribution: 'Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ',
            maxZoom: 16
        }
    },
    {
        name: 'CartoDB Positron',
        url: 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
        options: {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 20
        }
    },
    {
        name: 'CartoDB DarkMatter',
        url: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        options: {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 20
        }
    },
    {
        name: 'CartoDB Voyager',
        url: 'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',
        options: {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 20
        }
    },
    {
        name: 'Stadia Alidade',
        url: 'https://tiles.stadiamaps.com/tiles/alidade_smooth/{z}/{x}/{y}{r}.png',
        config: {
            maxZoom: 20,
            noWrap: true,
            attribution: '&copy; <a href="https://stadiamaps.com/">Stadia Maps</a>, &copy; <a href="https://openmaptiles.org/">OpenMapTiles</a> &copy; <a href="http://openstreetmap.org">OpenStreetMap</a> contributors',
        },
        info: 'In order to use Stadia maps, you must register. Once registered, you can whitelist your domain within your account settings.'
    },
    {
        name: 'Stadia AlidadeDark',
        url: 'https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png',
        config: {
            maxZoom: 20,
            noWrap: true,
            attribution: '&copy; <a href="https://stadiamaps.com/">Stadia Maps</a>, &copy; <a href="https://openmaptiles.org/">OpenMapTiles</a> &copy; <a href="http://openstreetmap.org">OpenStreetMap</a> contributors'
        },
        info: 'In order to use Stadia maps, you must register. Once registered, you can whitelist your domain within your account settings.'
    },
];

var mapExtraLayers = [
    {
        name: 'OpenWeatherMap',
        url: 'https://tile.openweathermap.org/map/{layer}/{z}/{x}/{y}.png?appid={apikey}',
        options: {
            layer: 'clouds_new',
            attribution: 'Map data: &copy; OpenWeatherMap'
        },
        depends: "weather_key"
    },
    {
        name: 'OpenWeatherMap',
        url: 'https://tile.openweathermap.org/map/{layer}/{z}/{x}/{y}.png?appid={apikey}',
        options: {
            layer: 'precipitation_new',
            attribution: 'Map data: &copy; OpenWeatherMap'
        },
        depends: "weather_key"
    },
    {
        name: 'WeatherRadar-USA',
        url: 'http://mesonet.agron.iastate.edu/cache/tile.py/1.0.0/nexrad-n0q-900913/{z}/{x}/{y}.png',
        options: {
            attribution: 'Map data: &copy; Iowa State University'
        },
        depends: "!weather_key"
    },
    {
        name: 'OpenSeaMap',
        url: 'https://tiles.openseamap.org/seamark/{z}/{x}/{y}.png',
        options: {
            attribution: 'Map data: &copy; <a href="http://www.openseamap.org">OpenSeaMap</a> contributors'
        },
    },
    {
        name: 'Maidenhead-QTH',
        createLayer: function () {
            return L.maidenhead({ color: 'rgba(100, 100, 100, 0.6)' });
        }
    },
];

// Layer selector, holding the legend
var layerControl;

//
// Leaflet adapter for the MapManager
//

var LeafletMap = {
    // Receiver location marker
    receiver: null,

    start: async function(receiver_gps, api_key, weather_key) {
        // create map
        map = L.map('openwebrx-map', { zoomControl: false, worldCopyJump: true }).setView([receiver_gps.lat, receiver_gps.lon], 5);

        // add zoom control
        new L.Control.Zoom({ position: 'bottomright' }).addTo(map);

        // add night overlay
        var pane = map.createPane('nite');
        pane.style.zIndex = 201;
        pane.style.pointerEvents = 'none !important';
        pane.style.cursor = 'grab !important';
        var t = L.terminator({ fillOpacity: 0.2, interactive: false, pane });
        t.addTo(map);
        setInterval(function () { t.setTime(); }, 60000); // refresh every 60 secs
        map.addEventListener('zoomstart movestart popupopen', function (e) { t.setTime(); }); // refresh on zoom and move

        // create layerControl and add more maps
        // used to open or collapse the layerControl by default
        // function isMobile () {
        //     try { document.createEvent("TouchEvent"); return true; }
        //     catch (e) { return false; }
        // }

        layerControl = L.control.layers({}, null, {
            collapsed: false, //isMobile(), // we have collapsing already made in the utc clock
            hideSingleBase: true,
            position: 'bottomleft'
        }).addTo(map);

        // move legend div to our layerControl
        layerControl.legend = $('.openwebrx-map-legend')
            .css({'padding': '0', 'margin': '0'})
            .insertAfter(layerControl._overlaysList);

        var map_idx = LS.loadInt('leaflet_map_idx'); // should return 0 if not found
        $.each(mapSources, function (idx, ms) {
            $('#openwebrx-map-source').append(
                $('<option></option>')
                    .attr('selected', idx == map_idx ? true : false)
                    .attr('value', idx)
                    .attr('title', ms.info)
                    .text(ms.name)
            );
            ms.layer = L.tileLayer(ms.url, ms.options);
            if (idx == map_idx) ms.layer.addTo(map);
        });

        var apiKeys = {};
        if (weather_key) {
            apiKeys['weather_key'] = weather_key;
        }

        function isMapEligible (m) {
            if (!m) return false;
            if (!m.depends || !m.depends.length) return true; // if no depends -> true
            var looking = m.depends;
            var invert = false;
            if (looking.charAt(0) === '!') {
                invert = true;
                looking = looking.slice(1);
            }
            var eligible = false; // we have deps, so default is false until we find the dep keys
            Object.keys(apiKeys).forEach(function (k) {
                if (looking === k) eligible = true; // if we have the key and depend on it -> true
            });
            return invert ? !eligible : eligible;
        }

        function addMapOverlay (name) {
            $.each(mapExtraLayers, async function (idx, mel) {
                if (mel.name === name) {
                    if (!mel.layer) {
                        if (apiKeys[mel.depends]) mel.options.apikey = apiKeys[mel.depends];
                        if (typeof mel.url !== 'undefined') {
                            mel.layer = L.tileLayer(mel.url, mel.options);
                        } else if (typeof mel.createLayer === 'function') {
                            mel.layer = await mel.createLayer();
                        } else {
                            console.error('Cannot create layer for ' + mel.name);
                        }
                    }
                    if (map.hasLayer(mel.layer))
                        map.removeLayer(mel.layer);
                    map.addLayer(mel.layer);
                }
            });
        }
        function removeMapOverlay (name) {
            $.each(mapExtraLayers, function (idx, mel) {
                if (mel.name === name) {
                    if (map.hasLayer(mel.layer))
                        map.removeLayer(mel.layer);
                }
            });
        }
        $('#openwebrx-map-source').on('change', function (e) {
            var id = this.value;
            var m = mapSources[id];
            $.each(mapSources, function (idx, ms) {
                if (map.hasLayer(ms.layer))
                    map.removeLayer(ms.layer);
            });
            map.addLayer(m.layer);
            LS.save('leaflet_map_idx', id);
            $('#openwebrx-map-extralayers').find('input').each(function (idx, inp) {
                if ($(inp).is(':checked')) {
                    addMapOverlay($(inp).attr('name'));
                }
            });
        });
        $.each(mapExtraLayers, function (idx, mel) {
            if (!isMapEligible(mel)) return;
            if ($('#openwebrx-map-layer-' + mel.name).length)
                return; // checkbox with that name exists already
            var enabled = LS.loadBool('leaflet-layer-' + mel.name); // should return false if not found
            if (enabled) addMapOverlay(mel.name);
            $('#openwebrx-map-extralayers').append(
                $('<label><input type="checkbox" ' +
                    'name="' + mel.name + '" ' +
                    'idx="' + idx + '" ' +
                    'id="openwebrx-map-layer-' + mel.name + '"' +
                    (enabled ? ' checked ' : '') +
                    '>' + mel.name + '</label>'
                ).on('change', function (e) {
                    LS.save('leaflet-layer-' + mel.name, e.target.checked);
                    if (e.target.checked) {
                        addMapOverlay(mel.name);
                    } else {
                        removeMapOverlay(mel.name);
                    }
                })
            );
        });
    },

    placeReceiver: function(receiver_gps, name, onClick) {
        if (!this.receiver) {
            this.receiver = new LSimpleMarker();
            this.receiver.addListener('click', onClick);
        }

        this.receiver.setMarkerPosition(name, receiver_gps.lat, receiver_gps.lon);
        this.receiver.setMap(map);
    },

    createMarker: function(kind) {
        switch (kind) {
            case 'aircraft': return new LAircraftMarker();
            case 'aprs':     return new LAprsMarker();
            case 'feature':  return new LFeatureMarker();
            default:         return new LSimpleMarker();
        }
    },

    createLocator: function() {
        return new LLocator();
    },

    createCall: function() {
        return new LCall();
    },

    panTo: function(position) {
        // The bubble opening next would stop an animation
        map.setView([position.lat(), position.lng()], undefined, { animate: false });
    },

    showInfo: function(item, html) {
        var layer = item._marker || item._rect;
        var popup = layer.getPopup() || L.popup().on('remove', () => this.onInfoClosed());

        // Bind again, as a click on an open bubble would close it otherwise
        layer.unbindPopup().bindPopup(popup.setContent(html)).openPopup();
    }
};

// Web socket connection management, message processing
var mapManager = new MapManager(LeafletMap);
