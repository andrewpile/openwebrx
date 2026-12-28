//
// Waterfall colors
//

function Waterfall() {}

Waterfall.levels       = { min: -150, max: 0 };
Waterfall.fixed_levels = { min: -150, max: 0 };
Waterfall.auto_levels  = { min: -150, max: 0 };
Waterfall.cont_levels  = { min: -150, max: 0 };
Waterfall.auto_min_range = 0;
Waterfall.measure_minmax_now = false;
Waterfall.measure_minmax_continuous = false;

// Shades between two neighbors of the 256 theme colors
Waterfall.shades = 16;

// Pixels for all shades of the given 256 colors, from the weakest signal to
// the strongest one
Waterfall.makePixels = function(colors) {
    var last = (colors.length - 1) * this.shades;
    var rgba = new Uint8ClampedArray((last + 1) * 4);
    for (var i = 0; i <= last; i++) {
        var c0 = colors[Math.floor(i / this.shades)];
        var c1 = colors[Math.ceil(i / this.shades)];
        var v = (i % this.shades) / this.shades;
        for (var j = 0; j < 3; j++) rgba[i * 4 + j] = c0[j] + v * (c1[j] - c0[j]);
        rgba[i * 4 + 3] = 255;
    }
    return new Uint32Array(rgba.buffer);
};

Waterfall.pixels = Waterfall.makePixels(chroma.scale([0x000000, 0xFFFFFF]).colors(256, 'rgb'));

// Get current waterfall min/max levels range.
Waterfall.getRange = function() {
    return this.levels;
};

// Set waterfall color theme, passed as an array of
// integer RGB values.
Waterfall.setTheme = function(theme) {
    this.pixels = this.makePixels(chroma.scale(theme).colors(256, 'rgb'));
    waterfall_recolor();
};

// Configure waterfall parameters from the attributes
// sent by the server.
Waterfall.configure = function(config) {
    if ('waterfall_levels' in config)
        this.fixed_levels = config['waterfall_levels'];
    if ('waterfall_auto_levels' in config)
        this.auto_levels = config['waterfall_auto_levels'];
    if ('waterfall_auto_min_range' in config)
        this.auto_min_range = config['waterfall_auto_min_range'];
    if ('waterfall_auto_level_default_mode' in config)
        this.toggleContinuousRange(config['waterfall_auto_level_default_mode']);
};

// Use one-time automatic min/max level update.
Waterfall.setAutoRange = function() {
    this.measure_minmax_now = true;
};

// Use default min/max levels.
Waterfall.setDefaultRange = function() {
    this.levels.min = this.fixed_levels.min;
    this.levels.max = this.fixed_levels.max;
    this.updateSliders();
    this.resetContinuousColors();
};

// Enable continuous min/max level updates.
Waterfall.toggleContinuousRange = function(on) {
    // If no argument given, toggle continuous mode
    on = typeof(on) === 'undefined'? !this.measure_minmax_continuous : on;

    this.measure_minmax_continuous = on;

    $('#openwebrx-waterfall-colors-keep').attr('aria-pressed', on);
};

// Update waterfall min/max levels from sliders.
Waterfall.updateColors = function(which) {
    // Setting levels by hand ends the automatic updates
    if (this.measure_minmax_continuous) this.toggleContinuousRange(false);

    var $wfmax = $("#openwebrx-waterfall-color-max");
    var $wfmin = $("#openwebrx-waterfall-color-min");

    this.levels.max = parseInt($wfmax.val());
    this.levels.min = parseInt($wfmin.val());

    if (this.levels.min >= this.levels.max) {
        if (!which) {
            this.levels.min = this.levels.max -1;
        } else {
            this.levels.max = this.levels.min + 1;
        }
    }

    this.updateSliders();
};

// Update waterfall level sliders from min/max levels.
Waterfall.updateSliders = function() {
    $('#openwebrx-waterfall-color-max')
        .val(this.levels.max)
        .attr('title', 'Waterfall maximum level (' + Math.round(this.levels.max) + ' dB)');
    $('#openwebrx-waterfall-color-min')
        .val(this.levels.min)
        .attr('title', 'Waterfall minimum level (' + Math.round(this.levels.min) + ' dB)');
    $('#openwebrx-waterfall-level-max').text(String(Math.round(this.levels.max)).replace('-', '\u2212'));
    $('#openwebrx-waterfall-level-min').text(String(Math.round(this.levels.min)).replace('-', '\u2212'));
};

// Update automatic min/max levels.
Waterfall.updateAutoColors = function(levels) {
    var min_level = levels.min - this.auto_levels.min;
    var max_level = levels.max + this.auto_levels.max;

    max_level = Math.max(min_level + (this.auto_min_range || 0), max_level);

    this.levels.min = min_level;
    this.levels.max = max_level;
    this.updateSliders();
};

// Reset continuous min/max levels.
Waterfall.resetContinuousColors = function() {
    this.cont_levels.min = this.levels.min;
    this.cont_levels.max = this.levels.max;
};

// Update continous min/max levels.
Waterfall.updateContinuousColors = function(levels) {
    if (levels.max > this.cont_levels.max + 1) {
        this.cont_levels.max += 1;
    } else if (levels.max < this.cont_levels.max - 1) {
        this.cont_levels.max -= 0.1;
    }

    if (levels.min < this.cont_levels.min - 1) {
        this.cont_levels.min -= 1;
    } else if (levels.min > this.cont_levels.min + 1) {
        this.cont_levels.min += 0.1;
    }

    this.updateAutoColors(this.cont_levels);
};

// Measure min/max levels from the incoming data, if necessary.
Waterfall.measureRange = function(data) {
    // Drop out unless we actually need to measure levels
    if (!this.measure_minmax_now && !this.measure_minmax_continuous) return;

    // Get visible range of frequencies
    var range = get_visible_freq_range();
    var start = center_freq - bandwidth / 2;

    // This is based on an oversampling factor of about 1.25
    range.start = Math.max(0.1, (range.start - start) / bandwidth);
    range.end   = Math.min(0.9, (range.end - start) / bandwidth);

    // Align to the range edges, do not let things flip over
    if (range.start >= 0.9)
        range.start = range.end - range.bw / bandwidth;
    else if (range.end <= 0.1)
        range.end = range.start + range.bw / bandwidth;

    // Find min/max levels within the range
    data = data.slice(range.start * data.length, range.end * data.length);
    var levels = {
        min: Math.min.apply(Math, data),
        max: Math.max.apply(Math, data)
    };

    if (this.measure_minmax_now) {
        this.measure_minmax_now = false;
        this.updateAutoColors(levels);
        this.resetContinuousColors();
    }

    if (this.measure_minmax_continuous) {
        this.updateContinuousColors(levels);
    }
};

// Draw a single line of waterfall pixels based on the input data.
Waterfall.drawLine = function(out, data, offset = 0) {
    var line = new Uint32Array(out.buffer, out.byteOffset, out.length / 4);
    var pixels = this.pixels;
    var last = pixels.length - 1;
    var min = this.levels.min - offset;
    var scale = 1 / (this.levels.max - this.levels.min);
    for (var x = 0; x < data.length; x++) {
        var level = (data[x] - min) * scale;
        line[x] = pixels[Math.round(Math.max(0, Math.min(1, level)) * last)];
    }
};

// Keep where in the color scale a line of data is, to draw it with any colors
Waterfall.remember = function(history, data) {
    var scale = 255 / (this.levels.max - this.levels.min);
    for (var x = 0; x < history.length; x++) history[x] = (data[x] - this.levels.min) * scale;
};

// Get the signal power for each place in the color scale
Waterfall.getPowers = function() {
    var span = Math.max(1, this.levels.max - this.levels.min);
    if (!this.powers || Math.abs(this.powers.span - span) > 1) {
        this.powers = Float32Array.from({ length: 256 }, (_, i) => Math.pow(10, i / 255 * span / 10));
        this.powers.span = span;
    }
    return this.powers;
};

// Draw remembered pixels with current colors. Averages the power of the ones
// that share a pixel.
Waterfall.drawHistory = function(out, history) {
    var line = new Uint32Array(out.buffer, out.byteOffset, out.length / 4);
    var share = history.length / line.length;
    var powers = share > 1? this.getPowers() : null;
    var scale = powers && 2550 / powers.span;
    for (var x = 0, y = 0; y < line.length; x += share) {
        var level = history[x];
        if (powers) {
            var sum = 0;
            for (var i = 0; i < share; i++) sum += powers[history[x + i]];
            level = Math.min(255, Math.round(Math.log10(sum / share) * scale));
        }
        line[y++] = this.pixels[level * this.shades];
    }
};
