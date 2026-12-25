function Spectrum(el, msec) {
    this.el    = el;
    this.msec  = msec;
    this.ctx   = null;
    this.min   = 0;
    this.max   = 0;
    this.timer = 0;
    this.data  = [];

    // Make sure canvas fills the container
    el.style.width  = '100%';
    el.style.height = '100%';
};

Spectrum.prototype.update = function(data) {
    // Do not update if no redraw timer or no canvas
    if (!this.timer || (this.el.clientHeight == 0)) return;

    var i = this.data.length < data.length? this.data.length : data.length;

    // Truncate stored data length, add and fill missing data
    if (this.data.length > i) {
        this.data.length = i;
    } else if(this.data.length < data.length) {
        this.data.length = data.length;
        for(var j=i; j<data.length; ++j) this.data[j] = data[j];
    }

    // Average level over time
    for(var j=0; j<i; ++j) {
        this.data[j] = data[j]>this.data[j]?
            data[j] : this.data[j] + (data[j] - this.data[j]) / 10.0;
    }

//    this.min = Math.min(...data);
//    this.max = Math.max(...data);
    var wf_range = Waterfall.getRange();
    this.min = wf_range.min - 5;
    this.max = wf_range.max + 5;
};

Spectrum.prototype.draw = function() {
    // Do not draw if no redraw timer or no canvas
    if (!this.timer || (this.el.clientHeight == 0)) return;

    var vis_freq    = get_visible_freq_range();
    var vis_center  = vis_freq.center;
    var vis_start   = 0.5 - (center_freq - vis_freq.start) / bandwidth;
    var vis_end     = 0.5 - (center_freq - vis_freq.end) / bandwidth;

    var data_start  = Math.round(fft_size * vis_start);
    var data_end    = Math.round(fft_size * vis_end);
    var data_width  = data_end - data_start;
    var data_height = Math.abs(this.max - this.min);
    var ratio       = window.devicePixelRatio || 1;
    var spec_width  = this.el.offsetWidth;
    var spec_height = this.el.offsetHeight;

    // If canvas got resized, or no context yet...
    var pixel_width = Math.round(spec_width * ratio);
    if (!this.ctx || pixel_width!=this.el.width) {
        this.el.width  = pixel_width;
        this.el.height = Math.round(spec_height * ratio);
        this.ctx = this.el.getContext("2d");
        this.ctx.scale(ratio, ratio);
        this.ctx.lineWidth = 1.5;
        this.ctx.lineJoin = 'round';
    }

    // Clear canvas to transparency
    this.ctx.clearRect(0, 0, spec_width, spec_height);

    // Outline the strongest signal at each point, zoomed in or not
    var x_ratio = data_width / spec_width;
    var y_ratio = spec_height / data_height;
    var step    = Math.max(1, spec_width / data_width);
    var line    = new Path2D();
    for (var x=0; x<=spec_width; x+=step) {
        var from  = data_start + Math.floor(x * x_ratio);
        var to    = Math.max(from + 1, data_start + Math.floor((x + step) * x_ratio));
        var level = -Infinity;
        for (var i=from; i<to; i++) {
            if (this.data[i] > level) level = this.data[i];
        }
        if (level === -Infinity) level = this.min;
        line.lineTo(x, spec_height - (level - this.min) * y_ratio);
    }

    var area = new Path2D(line);
    area.lineTo(spec_width, spec_height);
    area.lineTo(0, spec_height);
    this.ctx.fillStyle = Palette.color('accent') + '2B';
    this.ctx.fill(area);
    this.ctx.strokeStyle = Palette.color('accent');
    this.ctx.stroke(line);

    SquelchLine.update();
};

Spectrum.prototype.open = function() {
    // Start redraw timer
    if (!this.timer) {
        var me = this;
        this.timer = setInterval(function() { me.draw(); }, this.msec);
    }
};
