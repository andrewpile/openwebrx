/* @preserve
 * Leaflet.Maidenhead, commit 44319e4ac3e790c60647e3fb7d2e22d182ffa0ee (2026-12-12)
 * https://github.com/ha8tks/Leaflet.Maidenhead
 *
 * MIT License
 *
 * Copyright (c) 2019 ha8tks
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
/*
 * L.Maidenhead displays a Maidenhead Locator of lines on the map.
 */

L.Maidenhead = L.LayerGroup.extend({

    options: {
        // Line and label color
        color: 'rgba(255, 0, 0, 0.4)',
        // Redraw on move or moveend
        redraw: 'move'
    },

    initialize: function (options) {
        L.LayerGroup.prototype.initialize.call(this);
        L.Util.setOptions(this, options);
    },

    onAdd: function (map) {
        this._map = map;
        map.on('viewreset ' + this.options.redraw, this.redraw, this);
        this.redraw();
    },

    onRemove: function (map) {
        // remove exactly our listener (not every 'move' listener of the map) and the grid
        map.off('viewreset ' + this.options.redraw, this.redraw, this);
        this.clearLayers();
    },

    // index into the per-zoom tables (fractional zoom rounded, beyond the tables clamped)
    _zoomIndex: function () {
        return Math.max(0, Math.min(20, Math.round(this._map.getZoom())));
    },

    redraw: function () {

        if (!this._map) return this;

        var d3 = new Array(20,10,10,10,10,10,1 ,1 ,1 ,1 ,1/24,1/24,1/24,1/24,1/24,1/240,1/240,1/240,1/240/24,1/240/24,1/240/24 );
        var lat_cor = new Array(0 ,8 ,8 ,8 ,10,14,6 ,8 ,8 ,8 ,1.4 ,2.5 ,3 ,3.5 ,4 ,4 ,3.5 ,3.5 ,1.47 ,1.8 ,1.6 );

        var bounds = this._map.getBounds();
        var zoom = this._zoomIndex();

        var unit = d3[zoom];
        var lcor = lat_cor[zoom];

        var w = bounds.getWest();
        var e = bounds.getEast();
        var n = bounds.getNorth();
        var s = bounds.getSouth();

        var c = (zoom == 1) ? 2 : 0.1;

        if (n > 85) n = 85;
        if (s < -85) s = -85;

        var left = Math.floor(w/(unit*2))*(unit*2);
        var right = Math.ceil(e/(unit*2))*(unit*2);
        var top = Math.ceil(n/unit)*unit;
        var bottom = Math.floor(s/unit)*unit;

        this.eachLayer(this.removeLayer, this);

        for (var lon = left; lon < right; lon += (unit * 2)) {
            for (var lat = bottom; lat < top; lat += unit) {

                var rectBounds = [[lat, lon], [lat + unit, lon + (unit * 2)]];
                this.addLayer(L.rectangle(rectBounds, {color: this.options.color, weight: 1, fill: false, interactive: false}));

                this.addLayer(
                    this._getLabel(
                        lon + unit - (unit / lcor),
                        lat + (unit / 2) + (unit / lcor * c)
                    )
                );
            }
        }

        return this;
    },

    _getLabel: function (lon, lat) {

        var title_size = new Array(0 ,10,12,16,20,26,12,16,24,36,12,14,20,36,60,12,20,36,8,12,24);
        var size = title_size[this._zoomIndex()] + 'px';

        var title = '<span style="cursor: default;"><font style="color:' +
            this.options.color + '; font-size:' + size +
            '; font-weight: 900; ">' + this._getLocator(lon, lat) + '</font></span>';

        var myIcon = L.divIcon({
            className: 'my-div-icon',
            html: title
        });

        var marker = L.marker([lat, lon], { icon: myIcon, interactive: false, keyboard: false });

        return marker;
    },

    _getLocator: function (lon, lat) {

        var ydiv_arr = new Array(10, 1, 1/24, 1/240, 1/240/24);
        var d1 = "ABCDEFGHIJKLMNOPQR".split("");
        var d2 = "ABCDEFGHIJKLMNOPQRSTUVWX".split("");
        var d4 = new Array(0,1,1,1,1,1,2,2,2,2,3,3,3,3,3,4,4,4,5,5,5);

        var locator = "";
        var x = lon;
        var y = lat;

        var precision = d4[this._zoomIndex()];

        while (x < -180) { x += 360; }
        while (x > 180) { x -= 360; }

        x = x + 180;
        y = y + 90;

        locator = locator +
            d1[Math.floor(x / 20)] +
            d1[Math.floor(y / 10)];

        for (var i = 0; i < 4; i++) {
            if (precision > i + 1) {

                var rlon = x % (ydiv_arr[i] * 2);
                var rlat = y % (ydiv_arr[i]);

                if ((i % 2) == 0) {
                    locator += Math.floor(rlon/(ydiv_arr[i+1]*2))
                             + "" +
                             Math.floor(rlat/(ydiv_arr[i+1]));
                } else {
                    locator += d2[Math.floor(rlon/(ydiv_arr[i+1]*2))]
                             + "" +
                             d2[Math.floor(rlat/(ydiv_arr[i+1]))];
                }
            }
        }

        return locator;
    },

});

L.maidenhead = function (options) {
    return new L.Maidenhead(options);
};
