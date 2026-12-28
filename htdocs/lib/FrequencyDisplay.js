function FrequencyDisplay(element) {
    this.suffixes = {
        '': 0,
        'k': 3,
        'M': 6,
        'G': 9,
        'T': 12
    };
    this.element = $(element);
    this.digits = [];
    this.precision = 1;
    this.setupElements();
    this.setFrequency(0);
}

FrequencyDisplay.prototype.setupElements = function() {
    this.displayContainer = $('<div>');
    this.digitContainer = $('<span>');
    this.unitContainer = $('<span> Hz</span>');
    this.displayContainer.html([this.digitContainer, this.unitContainer]);
    this.element.html(this.displayContainer);
};

FrequencyDisplay.prototype.getSuffix = function() {
    var me = this;
    return Object.keys(me.suffixes).filter(function(key){
        return me.suffixes[key] == me.exponent;
    })[0] || "";
};

FrequencyDisplay.prototype.setFrequency = function(freq) {
    this.frequency = freq;
    if (this.frequency === 0 || Number.isNaN(this.frequency)) {
        this.exponent = 0
    } else {
        this.exponent = Math.floor(Math.log10(this.frequency) / 3) * 3;
    }

    var digits = Math.max(0, this.exponent - this.precision);
    // Group digits below the first point in threes: 14.250.00
    var formatted = (freq / 10 ** this.exponent).toFixed(digits)
        .replace(/\.(\d{3})(?=\d)/, '.$1.');
    $('.openwebrx-value-frequency').text(formatted);
    var children = this.digitContainer.children();
    for (var i = 0; i < formatted.length; i++) {
        if (!this.digits[i]) {
            this.digits[i] = $('<span>');
            var before = children[i];
            if (before) {
                $(before).after(this.digits[i]);
            } else {
                this.digitContainer.append(this.digits[i]);
            }
        }
        this.digits[i][(isNaN(formatted[i]) ? 'remove' : 'add') + 'Class']('digit');
        this.digits[i].html(formatted[i]);
    }
    while (this.digits.length > formatted.length) {
        this.digits.pop().remove();
    }
    this.unitContainer.text(' ' + this.getSuffix() + 'Hz');
};

FrequencyDisplay.prototype.setTuningPrecision = function(precision) {
    if (typeof(precision) == 'undefined') return;
    // Always show tens of Hz, or decoders would seem to be off frequency
    this.precision = Math.min(precision, 1);
    this.setFrequency(this.frequency);
};

function TuneableFrequencyDisplay(element) {
    FrequencyDisplay.call(this, element);
    this.setupEvents();
}

TuneableFrequencyDisplay.prototype = new FrequencyDisplay();

TuneableFrequencyDisplay.prototype.setupElements = function() {
    FrequencyDisplay.prototype.setupElements.call(this);
    this.input = $('<input type="number" step="any">');
    this.suffixInput = $('<select tabindex="-1">');
    this.suffixInput.append($.map(this.suffixes, function(e, p) {
        return $('<option value="' + e + '">' + p + 'Hz</option>');
    }));
    this.inputGroup = $('<div class="input-group">');
    this.inputGroup.append([this.input, this.suffixInput]);
    this.inputGroup.hide();
    this.element.append(this.inputGroup);
};

// Add given number of units to one of the digits.
TuneableFrequencyDisplay.prototype.changeDigit = function($digit, units) {
    var index = this.digitContainer.find('.digit').index($digit);
    if (index < 0) return;
    var unit = 10 ** (Math.floor(Math.max(this.exponent, Math.log10(this.frequency))) - index);
    this.element.trigger('frequencychange', this.frequency + units * unit);
};

TuneableFrequencyDisplay.prototype.setupEvents = function() {
    var me = this;

    me.displayContainer.on('wheel', function(e){
        e.preventDefault();
        e.stopPropagation();

        me.changeDigit($(e.target), e.originalEvent.deltaY > 0? -1 : 1);
    });

    var submit = function(){
        var exponent = parseInt(me.suffixInput.val());
        var freq = parseFloat(me.input.val()) * 10 ** exponent;
        if (!isNaN(freq)) {
            me.element.trigger('frequencychange', freq);
        }
        me.inputGroup.hide();
        me.displayContainer.show();
    };
    $inputs = $.merge($(), me.input);
    $inputs = $.merge($inputs, me.suffixInput);
    $('body').on('click', function(e) {
        if (!me.input.is(':visible')) return;
        if ($.contains(me.element[0], e.target)) return;
        submit();
    });
    $inputs.on('blur', function(e){
        if (!me.input.is(':visible')) return;
        if ($inputs.toArray().indexOf(e.relatedTarget) >= 0) {
            return;
        }
        submit();
    });
    me.input.on('keydown', function(e){
        // Do not let these keys act as shortcuts, too
        if (e.keyCode == 13 || e.keyCode == 27) e.stopPropagation();
        if (e.keyCode == 13) return submit();
        if (e.keyCode == 27) {
            me.inputGroup.hide();
            me.displayContainer.show();
            return;
        }
        var c = String.fromCharCode(e.which);
        Object.entries(me.suffixes).forEach(function(e) {
            if (e[0].toUpperCase() == c) {
                me.suffixInput.val(e[1]);
                return submit();
            }
        })
    });
    var currentExponent;
    me.suffixInput.on('change', function() {
        var newExponent = me.suffixInput.val();
        delta = currentExponent - newExponent;
        if (delta >= 0) {
            me.input.val(parseFloat(me.input.val()) * 10 ** delta);
        } else {
            // should not be necessary to handle this separately, but floating point precision in javascript
            // does not handle this well otherwise
            me.input.val(parseFloat(me.input.val()) / 10 ** -delta);
        }
        currentExponent = newExponent;
        me.input.focus();
    });
    $inputs.on('click', function(e){
        e.stopPropagation();
    });
    me.element.on('click', function(){
        currentExponent = me.exponent;
        me.input.val(me.frequency / 10 ** me.exponent);
        me.suffixInput.val(me.exponent);
        me.inputGroup.show();
        me.displayContainer.hide();
        // Typing replaces the old frequency
        me.input.focus().select();
    });
};

$.fn.frequencyDisplay = function() {
    if (!this.data('frequencyDisplay')) {
        this.data('frequencyDisplay', new FrequencyDisplay(this));
    }
    return this.data('frequencyDisplay');
}

$.fn.tuneableFrequencyDisplay = function() {
    if (!this.data('frequencyDisplay')) {
        this.data('frequencyDisplay', new TuneableFrequencyDisplay(this));
    }
    return this.data('frequencyDisplay');
}

//
// Tuning by touch
//
// Swiping the dial or the frequency sideways turns the dial, one tuning step
// per mark, and a flick keeps it turning. Swiping a digit up or down changes
// that digit only, unless the signal tag is out of the way, see lib/SignalTag.js.
//

function TuningDial() {}

TuningDial.stepWidth = 10;    // pixels per tuning step, as in css/signal.css
TuningDial.digitHeight = 24;  // pixels per unit of a digit
TuningDial.minDelta = 8;      // pixels before a touch becomes a swipe
TuningDial.turned = 0;        // pixels turned since the last full step

TuningDial.init = function() {
    var me = this;
    this.$dial = $('.openwebrx-dial');
    this.$freq = $('.webrx-actual-freq');

    // Touching anything stops the dial
    document.addEventListener('pointerdown', function() { me.stop(); }, true);

    this.$dial.add(this.$freq).on('pointerdown', function(e) {
        me.start(this, e.originalEvent);
    }).on('pointermove', function(e) {
        me.move(this, e.originalEvent);
    }).on('pointerup pointercancel', function(e) {
        me.end(e.originalEvent);
    });

    // A swipe over the frequency must not start typing
    this.$freq[0].addEventListener('click', function(e) {
        if (!me.swiped) return;
        me.swiped = false;
        e.preventDefault();
        e.stopPropagation();
    }, true);
    this.draw();
};

TuningDial.start = function(el, e) {
    this.swiped = false;
    if (this.drag || !e.isPrimary || e.button !== 0) return;
    // A mouse clicks the frequency to type, and has a wheel for its digits
    if (el === this.$freq[0] && (e.pointerType === 'mouse' || $(e.target).closest('.input-group').length)) return;
    this.drag = {
        id: e.pointerId, x: e.clientX, y: e.clientY,
        lastX: e.clientX, lastY: e.clientY, speed: 0, time: e.timeStamp,
        $digit: $(e.target).closest('.digit')
    };
};

TuningDial.move = function(el, e) {
    var drag = this.drag;
    if (!drag || drag.id !== e.pointerId) return;

    if (!drag.axis) {
        var dx = Math.abs(e.clientX - drag.x);
        var dy = Math.abs(e.clientY - drag.y);
        if (Math.max(dx, dy) < this.minDelta) return;
        // Up or down moves the signal tag, unless it is on a digit
        if (dy > dx && (!drag.$digit.length || SignalTag.isCut())) {
            this.drag = null;
            return;
        }
        drag.axis = dy > dx? 'digit' : 'dial';
        drag.lastX = e.clientX;
        drag.lastY = e.clientY;
        drag.time = e.timeStamp;
        this.swiped = true;
        el.setPointerCapture(e.pointerId);
        UI.toggleScanner(false);
        if (drag.axis === 'digit') drag.$digit.addClass('turning');
        return;
    }

    if (drag.axis === 'digit') {
        var units = Math.trunc((drag.lastY - e.clientY) / this.digitHeight);
        if (!units) return;
        drag.lastY -= units * this.digitHeight;
        this.$freq.frequencyDisplay().changeDigit(drag.$digit, units);
        zoom_follow();
        return;
    }

    // The marks follow the finger, so higher frequencies come from the right
    var moved = drag.lastX - e.clientX;
    var elapsed = Math.max(1, e.timeStamp - drag.time);
    // Smooth out uneven events
    var weight = Math.min(1, elapsed / 50);
    drag.speed = drag.speed * (1 - weight) + moved / elapsed * weight;
    drag.lastX = e.clientX;
    drag.time = e.timeStamp;
    this.turn(moved);
};

TuningDial.end = function(e) {
    var drag = this.drag;
    if (!drag || drag.id !== e.pointerId) return;
    this.drag = null;
    drag.$digit.removeClass('turning');
    if (drag.axis !== 'dial') return;

    // A finger that rests before it lifts does not flick
    var flick = e.type === 'pointerup' && e.timeStamp - drag.time < 60 && Math.abs(drag.speed) > 0.3;
    if (flick) this.spin(drag.speed); else this.settle();
};

// Another finger wants something else
TuningDial.cancel = function() {
    if (!this.drag) return;
    this.drag.$digit.removeClass('turning');
    this.drag = null;
    this.settle();
};

// Turn by given pixels. Returns false at the end of the band.
TuningDial.turn = function(pixels) {
    this.turned += pixels;
    var steps = Math.trunc(this.turned / this.stepWidth);
    if (steps) {
        this.turned -= steps * this.stepWidth;
        var before = UI.getFrequency();
        tuneBySteps(steps);
        if (UI.getFrequency() === before) {
            this.settle();
            return false;
        }
        zoom_follow();
    }
    this.draw();
    return true;
};

// Keep turning, slower and slower. Speed is in pixels per millisecond.
TuningDial.spin = function(speed) {
    var me = this;
    var last = performance.now();
    var frame = function(now) {
        var elapsed = Math.max(0, Math.min(100, now - last));
        last = now;
        speed *= Math.exp(-elapsed / 325);
        if (Math.abs(speed) < 0.03) return me.settle();
        if (me.turn(speed * elapsed)) me.frame = requestAnimationFrame(frame);
    };
    this.frame = requestAnimationFrame(frame);
};

TuningDial.stop = function() {
    if (!this.frame) return;
    cancelAnimationFrame(this.frame);
    this.settle();
};

// Rest on the tuned mark
TuningDial.settle = function() {
    this.frame = null;
    this.turned = 0;
    this.draw();
};

TuningDial.draw = function() {
    if (!this.$dial) return;
    var step = tuning_step > 0? tuning_step : 1;
    // Every tenth mark is taller
    var mark = (UI.getFrequency() / step) % 10;
    this.$dial.css('--turn', -(mark * this.stepWidth + this.turned) + 'px');
};
