//
// Tunes from one signal to the next, and stays while there is something to
// hear. Goes to the conversations that the receiver has noticed, wherever
// they are, and to bookmarks.
//

function Scanner(bookmarkBar, msec) {
    this.bbar     = bookmarkBar;
    this.msec     = msec;
    this.timer    = 0;
    this.stations = [];
    this.talks    = [];
    this.current  = null;
}

// Seconds of silence to wait before going on, as people pause
Scanner.prototype.patience = 4;

// Average level over time for each bookmark
Scanner.prototype.update = function(data) {
    if (!this.timer) return;
    this.stations.forEach((s) => {
        var level = data[Math.round(((s.frequency - center_freq) / bandwidth + 0.5) * data.length)];
        if (level !== undefined) s.level += (level - s.level) / 3.0;
    });
};

// Ask who is talking right now. Receivers that do not listen for voices only
// have their bookmarks scanned.
Scanner.prototype.listen = function() {
    if (this.asking) return;
    this.asking = true;
    fetch('talking.json').then((r) => r.ok? r.json() : []).then((talks) => {
        this.talks = talks.filter((t) => t.talking && Math.abs(t.frequency - center_freq) < bandwidth / 2);
    }).catch(() => { this.talks = []; }).then(() => { this.asking = false; });
};

// Signals to stop at, in order
Scanner.prototype.getBusy = function() {
    // Without a squelch, anything well above the noise counts
    var squelch = parseInt($('#openwebrx-panel-receiver .openwebrx-squelch-slider').val());
    var noise = noise_level();
    var threshold = Math.max(squelch, noise === null? -80 : noise + 10) - smeter_offset();
    return this.talks.concat(this.stations.filter((s) => s.level > threshold))
        .sort((a, b) => a.frequency - b.frequency);
};

Scanner.prototype.scan = function() {
    this.listen();
    var busy = this.getBusy(), now = Date.now();
    if (this.current && busy.some((s) => Math.abs(s.frequency - this.current.frequency) < 500)) {
        this.heard = now;
        return;
    }
    if (this.current && now - this.heard < this.patience * 1000) return;

    // Next one up the band, or the first one again. Not the one it started on.
    var from = this.current? this.current.frequency : UI.getFrequency();
    var others = busy.filter((s) => Math.abs(s.frequency - from) >= 500);
    var next = others.find((s) => s.frequency > from) || others[0];
    if (!next) {
        if (!this.told && now - this.started > 3000) {
            this.told = true;
            UI.showBubble('Nobody else is talking. Still scanning.');
        }
        return;
    }
    this.current = next;
    this.heard = now;
    this.told = false;
    UI.tuneBookmark(next.name? next : {
        name: (next.frequency / 1000000).toFixed(4) + ' MHz',
        frequency: next.frequency,
        modulation: next.modulation
    });
};

Scanner.prototype.stop = function() {
    clearInterval(this.timer);
    this.timer = 0;
};

Scanner.prototype.start = function() {
    if (this.timer) return;
    this.current = null;
    this.talks = [];
    this.told = false;
    this.started = Date.now();
    this.stations = this.bbar.getAllBookmarks()
        .filter((b) => b.scannable && b.frequency && b.modulation)
        .map((b) => Object.assign({}, b, { level: -1000 }));
    UI.showBubble('Scanning');
    this.listen();
    this.timer = setInterval(() => this.scan(), this.msec);
};

Scanner.prototype.isRunning = function() {
    return !!this.timer;
};
