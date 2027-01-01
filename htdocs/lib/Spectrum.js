//
// Spectrum strip above the waterfall: the current signal levels, and behind
// them the peaks of the past minute, fading out as they get older
//

function Spectrum(el) {
    this.el    = el;
    this.ctx   = null;
    this.min   = 0;
    this.max   = 0;
    this.timer = 0;
    this.data  = [];
    this.shown = null;
    this.drawn = 0;
    this.due   = 0;
    this.peaks = new SpectrumPeaks();

    // Make sure canvas fills the container
    el.style.width  = '100%';
    el.style.height = '100%';
}

// The line rises at once, and falls slower, so that short signals can be seen
Spectrum.RISE_MSEC = 25;
Spectrum.FALL_MSEC = 220;

// Fast screens refresh 120 times a second or more, which the eye does not need here
Spectrum.FRAME_MSEC = 1000 / 60;

Spectrum.prototype.update = function(data) {
    // Do not update if not drawing or no canvas
    if (!this.timer || (this.el.clientHeight == 0)) return;

    // Levels of another band have nothing to do with this one
    var band = [center_freq, bandwidth, data.length].join();
    if (band !== this.band) {
        this.band  = band;
        this.shown = Float32Array.from(data);
        this.peaks.reset(data);
    }

    this.data = data;
    this.peaks.update(data, performance.now());

    var wf_range = Waterfall.getRange();
    this.min = wf_range.min - 5;
    this.max = wf_range.max + 5;

    SquelchLine.update();
};

// Move the shown levels towards the received ones, by the time that passed
Spectrum.prototype.ease = function(now) {
    var passed = now - this.drawn;
    var rise = 1 - Math.exp(-passed / Spectrum.RISE_MSEC);
    var fall = 1 - Math.exp(-passed / Spectrum.FALL_MSEC);
    this.drawn = now;
    for (var i=0; i<this.shown.length; i++) {
        var delta = this.data[i] - this.shown[i];
        this.shown[i] += delta * (delta > 0? rise : fall);
    }
};

Spectrum.prototype.draw = function(now) {
    // Do not draw if nothing received yet, or no canvas
    if (!this.shown || (this.el.clientHeight == 0)) return;

    this.ease(now);

    var vis_freq    = get_visible_freq_range();
    var vis_start   = 0.5 - (center_freq - vis_freq.start) / bandwidth;
    var vis_end     = 0.5 - (center_freq - vis_freq.end) / bandwidth;
    var ratio       = window.devicePixelRatio || 1;
    var view = {
        start:  Math.round(fft_size * vis_start),
        end:    Math.round(fft_size * vis_end),
        min:    this.min,
        max:    this.max,
        width:  this.el.offsetWidth,
        height: this.el.offsetHeight
    };

    // If canvas got resized, or no context yet...
    var pixel_width  = Math.round(view.width * ratio);
    var pixel_height = Math.round(view.height * ratio);
    if (!this.ctx || pixel_width != this.el.width || pixel_height != this.el.height) {
        this.el.width  = pixel_width;
        this.el.height = pixel_height;
        this.ctx = this.el.getContext("2d");
        this.ctx.scale(ratio, ratio);
        this.ctx.lineWidth = 1.5;
        this.ctx.lineJoin = 'round';
    }

    var line = Spectrum.outline(Spectrum.columns(this.shown, view), view);
    var area = Spectrum.area(line, view);
    var ctx  = this.ctx;

    ctx.clearRect(0, 0, view.width, view.height);
    ctx.drawImage(this.peaks.draw(view, ratio, now), 0, 0, view.width, view.height);

    // Peaks only show above the current levels
    ctx.globalCompositeOperation = 'destination-out';
    ctx.fillStyle = '#000';
    ctx.fill(area);
    ctx.globalCompositeOperation = 'source-over';

    ctx.fillStyle = Palette.color('fill') + 'B0';
    ctx.fill(area);
    // Strong signals have another color than noise, if the palette has two
    var stroke = ctx.createLinearGradient(0, view.height * 0.7, 0, view.height * 0.25);
    stroke.addColorStop(0, Palette.color('second'));
    stroke.addColorStop(1, Palette.color('accent'));
    ctx.strokeStyle = stroke;
    ctx.stroke(line);
};

Spectrum.prototype.open = function() {
    if (this.timer) return;
    var me = this;
    var frame = function(now) {
        me.timer = requestAnimationFrame(frame);
        // Frames never come exactly on time, so take one that is a little early
        if (now < me.due - 2) return;
        me.due = Math.max(me.due + Spectrum.FRAME_MSEC, now);
        me.draw(now);
    };
    this.timer = requestAnimationFrame(frame);
};

// The strongest level in each column of the screen, zoomed in or not
Spectrum.columns = function(levels, view) {
    var bins = view.end - view.start;
    var step = Math.max(1, view.width / bins);
    var out  = [];
    for (var x=0; x<=view.width; x+=step) {
        var from  = view.start + Math.floor(x * bins / view.width);
        var to    = Math.max(from + 1, view.start + Math.floor((x + step) * bins / view.width));
        var level = -Infinity;
        for (var i=from; i<to; i++) {
            if (levels[i] > level) level = levels[i];
        }
        out.push(level);
    }
    return out;
};

Spectrum.outline = function(columns, view) {
    var step  = Math.max(1, view.width / (view.end - view.start));
    var scale = view.height / (view.max - view.min);
    var line  = new Path2D();
    columns.forEach(function(level, i) {
        line.lineTo(i * step, view.height - (Math.max(level, view.min) - view.min) * scale);
    });
    return line;
};

Spectrum.area = function(line, view) {
    var area = new Path2D(line);
    area.lineTo(view.width, view.height);
    area.lineTo(0, view.height);
    return area;
};

//
// Peaks of the past minute, kept as the strongest levels of each few seconds
//

function SpectrumPeaks() {
    this.canvas = document.createElement('canvas');
    this.slots  = [];
    this.level  = null;
    this.since  = 0;
    this.key    = '';
}

SpectrumPeaks.SLOTS = 12;
SpectrumPeaks.SLOT_MSEC = 5000;

// How dark a peak is when new. It gets there in as many layers as there are slots.
SpectrumPeaks.OPACITY = 0.75;

SpectrumPeaks.prototype.reset = function(data) {
    this.level = Float32Array.from(data);
    this.slots = [];
};

SpectrumPeaks.prototype.update = function(data, now) {
    // Start a new slot every few seconds, also for the time nothing was received
    if (now - this.since > SpectrumPeaks.SLOTS * SpectrumPeaks.SLOT_MSEC) this.slots = [];
    if (!this.slots.length) this.since = now - SpectrumPeaks.SLOT_MSEC;
    while (now - this.since >= SpectrumPeaks.SLOT_MSEC) {
        this.slots.unshift(new Float32Array(data.length).fill(-Infinity));
        this.since += SpectrumPeaks.SLOT_MSEC;
    }
    this.slots.length = Math.min(this.slots.length, SpectrumPeaks.SLOTS);

    // Average a little, as noise has a high peak somewhere all the time
    var newest = this.slots[0];
    for (var i=0; i<data.length; i++) {
        this.level[i] += (data[i] - this.level[i]) * 0.3;
        if (this.level[i] > newest[i]) newest[i] = this.level[i];
    }
};

// Each layer has the peaks up to a certain age. New ones are in all the
// layers, and so the darkest.
SpectrumPeaks.prototype.draw = function(view, ratio, now) {
    var key = [Object.values(view), ratio, Palette.color('third'), Math.floor(now / 200)].join();
    if (key === this.key) return this.canvas;
    this.key = key;

    this.canvas.width  = Math.max(1, Math.round(view.width * ratio));
    this.canvas.height = Math.max(1, Math.round(view.height * ratio));
    var ctx = this.canvas.getContext('2d');
    ctx.scale(ratio, ratio);
    ctx.fillStyle = Palette.color('third');
    ctx.strokeStyle = Palette.color('third');
    ctx.lineJoin = 'round';

    // The first layer comes in while the last one goes, so together they are one
    var last     = SpectrumPeaks.SLOTS - 1;
    var opacity  = 1 - Math.pow(1 - SpectrumPeaks.OPACITY, 1 / last);
    var progress = Math.min(1, (now - this.since) / SpectrumPeaks.SLOT_MSEC);
    var highest, line, area;
    for (var age=0; age<=last; age++) {
        // Right after the start there are fewer slots than layers
        if (this.slots[age]) {
            var columns = Spectrum.columns(this.slots[age], view);
            highest = highest? highest.map((level, i) => Math.max(level, columns[i])) : columns;
            line = Spectrum.outline(highest, view);
            area = Spectrum.area(line, view);
        }
        if (!line) break;
        ctx.globalAlpha = opacity * Math.max(0, age === 0? progress : age === last? 1 - progress : 1);
        ctx.fill(area);
        ctx.stroke(line);
    }
    return this.canvas;
};
