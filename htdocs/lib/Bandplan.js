//
// Bands on the frequency scale: a color behind the numbers, and a name
//

function Bandplan() {
    this.bands   = [];
    this.enabled = false;
}

Bandplan.prototype.update = function(bands) {
    // Sort by low_bound for accurate rendering of overlapping bands
    this.bands = bands.sort(function (a, b) {
        return a.low_bound - b.low_bound;
    });
    mkscale();
};

Bandplan.prototype.toggle = function(on) {
    this.enabled = on;
    mkscale();
};

// Bands on the screen, from left to right. Each one ends where the next one
// starts, as they may overlap.
Bandplan.prototype.visible = function(range) {
    if (!this.enabled) return [];
    return this.bands.map((band, i) => {
        var next = this.bands[i + 1];
        var end  = next? Math.min(band.high_bound, next.low_bound) : band.high_bound;
        return {
            name:  band.name,
            odd:   i % 2 === 1,
            start: Math.max(0, scale_px_from_freq(band.low_bound, range)),
            end:   Math.min(waterfallWidth(), scale_px_from_freq(end, range))
        };
    }).filter((band) => band.end > band.start);
};

Bandplan.prototype.drawColors = function(ctx, range, height) {
    this.visible(range).forEach(function(band) {
        ctx.fillStyle = Palette.color('fill');
        ctx.fillRect(band.start, 0, band.end - band.start, height);
        if (!band.odd) return;
        // Neighbors have to look different
        ctx.fillStyle = Palette.color('line');
        ctx.globalAlpha = 0.45;
        ctx.fillRect(band.start, 0, band.end - band.start, height);
        ctx.globalAlpha = 1;
    });
};

// Names go between the numbers, into the free space closest to the middle of
// the band. Given spaces are pairs of positions.
Bandplan.prototype.drawNames = function(ctx, range, y, spaces) {
    this.visible(range).forEach(function(band) {
        var middle = (band.start + band.end) / 2;
        var parts  = spaces
            .map((s) => [Math.max(s[0], band.start + 6), Math.min(s[1], band.end - 6)])
            .sort((a, b) => Math.abs(a[0] + a[1] - 2 * middle) - Math.abs(b[0] + b[1] - 2 * middle));

        // Leave out words from the end until it fits
        for (var words = band.name.split(' '); words.length; words.pop()) {
            var name  = words.join(' ');
            var width = ctx.measureText(name).width;
            var part  = parts.find((p) => p[1] - p[0] >= width);
            if (!part) continue;
            var x = Math.min(Math.max(middle - width / 2, part[0]), part[1] - width);
            ctx.fillText(name, x, y);
            return;
        }
    });
};
