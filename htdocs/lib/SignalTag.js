//
// Signal tag: receiver controls attached to the tuned signal
//
// The tag follows the passband on the waterfall. After a few seconds without
// mouse movement it shrinks to one line, but not on touch screens. Its
// values open popovers. It can be dragged down, out of the way. Phones have it docked along the bottom instead, see Mobile.js.
//

function SignalTag() {}

SignalTag.width = 340;
SignalTag.height = 260;
SignalTag.restAfter = 4000;
SignalTag.minDelta = 8;     // pixels before a press becomes a drag
SignalTag.peek = 122;       // pixels that stay visible at the bottom, down to the meter
SignalTag.lowered = 0;      // pixels below its usual place

SignalTag.init = function() {
    var me = this;
    this.$el = $('#openwebrx-panel-receiver');
    this.$passband = $('#openwebrx-passband');

    // Hold the tag open while it is in use
    var woken = false;
    this.$el.on('pointerenter focusin', function(e) {
        if (e.type === 'pointerenter') {
            woken = e.originalEvent.pointerType === 'touch' && me.$el.hasClass('resting');
        }
        me.open();
    });
    // The touch that opens a resting tag must not press what appears under it,
    // and neither does dragging the tag
    this.$el[0].addEventListener('click', function(e) {
        if (!woken && !me.moved) return;
        woken = me.moved = false;
        e.preventDefault();
        e.stopPropagation();
    }, true);
    document.addEventListener('mousemove', function() {
        if (!me.isResting()) me.open();
    }, { passive: true, capture: true });

    this.$el.on('click', '.openwebrx-tag-arrow', function() { zoom_set(zoom_level); });

    this.$el.find('[popover]').each(function() {
        this.addEventListener('toggle', function(e) {
            var on = e.newState === 'open';
            $('[popovertarget=' + this.id + ']').attr('aria-expanded', on);
            if (on) me.positionPopover(this);
            me.open();
        });
    });

    // Buttons should not take the keyboard away from the shortcuts
    document.addEventListener('mousedown', function(e) {
        if (e.target.closest('button')) e.preventDefault();
    });

    // The output panel may need the tag's place, see position()
    new ResizeObserver(function() { me.position(); }).observe($('#openwebrx-output')[0]);

    this.initMove();
    this.initEdges();
    this.initSteps();
    Palette.renderSwatches($('#openwebrx-swatches'));
    this.open();
};

//
// Dragging the tag up and down. On phones it is docked, and drags open or shut.
//

SignalTag.initMove = function() {
    var me = this;
    this.lowered = LS.has('ui_tag_lowered')? LS.loadInt('ui_tag_lowered') : 0;
    this.$el.toggleClass('shut', LS.has('ui_tag_shut') && LS.loadBool('ui_tag_shut'));

    this.$el.on('pointerdown', '.openwebrx-tag', function(e) {
        me.moved = false;
        if (!e.originalEvent.isPrimary || e.button || $(e.target).closest('.input-group').length) return;
        me.move = { id: e.pointerId, x: e.clientX, y: e.clientY, from: me.lowered };
    }).on('pointermove', function(e) {
        var move = me.move;
        if (!move || move.id !== e.pointerId) return;
        var dy = e.clientY - move.y;
        if (!move.on) {
            var dx = Math.abs(e.clientX - move.x);
            if (Math.max(dx, Math.abs(dy)) < me.minDelta) return;
            // Sideways, or on a digit, it tunes
            if (dx >= Math.abs(dy) || TuningDial.drag) {
                me.move = null;
                return;
            }
            move.on = me.moved = true;
            me.$el.addClass('moving')[0].setPointerCapture(e.pointerId);
            me.$el.find(':popover-open').each(function() { this.hidePopover(); });
        }
        if (!Mobile.on) {
            me.lowered = Math.max(0, Math.min(me.maxLowered(), move.from + dy));
            me.position();
        } else if (Math.abs(dy) > 24 && window.innerHeight > 480) {
            me.$el.toggleClass('shut', dy > 0);
        }
    }).on('pointerup pointercancel', function(e) {
        if (me.move && me.move.id === e.pointerId) me.cancelMove();
    });
};

//
// Edges of the passband, which set the bandwidth with a mouse
//

SignalTag.initEdges = function() {
    var me = this;
    var envelope = null;
    this.$passband.on('pointerdown', '.openwebrx-passband-edge', function(e) {
        if (e.button || !UI.getDemodulator()) return;
        e.preventDefault();
        this.setPointerCapture(e.pointerId);
        envelope = UI.getDemodulator().envelope;
        // Shift moves both edges, like on the scale
        envelope.grab(Demodulator.draggable_ranges[e.shiftKey? 'pbs' : this.dataset.edge], e.pageX);
        me.$passband.addClass('dragging');
    }).on('pointermove', '.openwebrx-passband-edge', function(e) {
        if (envelope) envelope.drag_move(e.pageX);
    }).on('pointerup pointercancel', '.openwebrx-passband-edge', function() {
        if (envelope) envelope.drag_end();
        envelope = null;
        me.$passband.removeClass('dragging');
    });
    this.$passband[0].addEventListener('wheel', canvas_mousewheel, false);
};

SignalTag.cancelMove = function() {
    if (this.move && this.move.on) {
        LS.save('ui_tag_lowered', Math.round(this.lowered));
        LS.save('ui_tag_shut', this.$el.hasClass('shut'));
        // No click may follow, and the next one counts again
        setTimeout(() => { this.moved = false; }, 300);
    }
    this.move = null;
    this.$el.removeClass('moving');
};

// Only shows its upper part. It is all about getting it back up then.
SignalTag.isCut = function() {
    var tag = this.$el.find('.openwebrx-tag')[0];
    return Mobile.on? this.$el.hasClass('shut') && window.innerHeight > 480 : tag.scrollHeight > tag.clientHeight;
};

// Place of the status bar, which the tag stays above
SignalTag.floor = function() {
    return $('.openwebrx-waterfall-container').height() - ($('#openwebrx-status').outerHeight() || 0);
};

SignalTag.maxLowered = function() {
    var top = this.$el[0].offsetTop - (parseFloat(this.$el[0].style.getPropertyValue('--lowered')) || 0);
    return Math.max(0, this.floor() - top - this.peek);
};

// Popover with tuning steps follows the hidden list box.
SignalTag.initSteps = function() {
    var $steps = $('#openwebrx-steps');
    var $listbox = $('#openwebrx-tuning-step-listbox');
    $listbox.find('option').each(function() {
        $('<button type="button" class="openwebrx-choice"></button>')
            .text(this.text).attr('data-step', this.value).appendTo($steps);
    });
    $steps.on('click', 'button', function() {
        $listbox.val(this.dataset.step).change();
        $('#openwebrx-popover-step')[0].hidePopover();
    });
};

SignalTag.isResting = function() {
    return this.$el.hasClass('resting');
};

SignalTag.isBusy = function() {
    // A finger could not reach the dial of a resting tag
    return Mobile.on || Mobile.touch || this.$el.is(':hover') || !!this.$el.find(':popover-open').length
        || this.$el.find('.input-group').is(':visible') || this.$el[0].contains(document.activeElement);
};

// Show all controls, then shrink again after a while.
SignalTag.open = function() {
    this.$el.removeClass('resting');
    clearTimeout(this.timer);
    this.timer = setTimeout(() => {
        if (this.isBusy()) this.open(); else this.$el.addClass('resting');
    }, this.restAfter);
};

// Type in a frequency.
SignalTag.edit = function() {
    this.$el.prop('hidden', false);
    this.open();
    this.$el.find('.webrx-actual-freq > div').first().click();
};

// Hide the tag, or bring it back.
SignalTag.toggle = function() {
    this.$el.prop('hidden', !this.$el.prop('hidden'));
    this.position();
};

// Called whenever the frequency scale is redrawn.
SignalTag.position = function() {
    var demod = UI.getDemodulator();
    var range = get_visible_freq_range();
    if (!this.$el || !demod || !range) return;

    var line = center_freq + demod.get_offset_frequency();
    var bandpass = demod.getBandpass();
    var low  = bandpass? bandpass.low_cut  : 0;
    var high = bandpass? bandpass.high_cut : 0;
    var x1 = scale_px_from_freq(line + low, range);
    var x2 = Math.max(x1 + 2, scale_px_from_freq(line + high, range));
    var x  = scale_px_from_freq(line, range);
    var screen = waterfallWidth();

    this.$passband.css({ left: x1 + 'px', width: (x2 - x1) + 'px' });
    this.$passband[0].style.setProperty('--carrier', (x - x1) + 'px');
    var fixed = !bandpass || bandpass.low_cut === null || bandpass.high_cut === null;
    $('#openwebrx-passband-width').text(fixed? 'Fixed' : this.printPassband(low, high));
    this.$passband.toggleClass('fixed', fixed).toggleClass('leftmost', x1 < 110)
        .find('.openwebrx-passband-size').text(+((high - low) / 1000).toFixed(2) + ' kHz');

    if (Mobile.on) return;

    // The part that does not fit is cut off, rather than cover the status bar
    var lowered = Math.min(this.lowered, this.maxLowered());
    this.$el[0].style.setProperty('--lowered', lowered + 'px');
    this.$el.find('.openwebrx-tag').css('max-height', lowered? this.floor() - this.$el[0].offsetTop + 'px' : '');

    // Prefer the right side of the passband
    var margin = 16;
    var gone = x2 < 0? 'left' : x1 > screen? 'right' : '';
    var flip = gone? gone === 'right' : x2 + margin + this.width > screen - margin;
    var left  = Math.max(margin, Math.min(x2, screen - this.width - margin * 2) + margin);
    var right = Math.max(margin, Math.min(screen - x1, screen - this.width - margin * 2) + margin);

    // On short screens, stay beside the output panel rather than cover it
    var beside = this.besideOutput(margin);
    if (beside && (flip? screen - right - this.width : left) < beside) {
        flip = false;
        left = beside;
    }

    this.$el.toggleClass('flipped', flip).attr('data-gone', gone)
        .css(flip? { left: 'auto', right: right + 'px' } : { left: left + 'px', right: 'auto' });

    var popover = this.$el.find(':popover-open')[0];
    if (popover) this.positionPopover(popover);
};

// Where the tag clears an output panel that reaches up to it, or 0 if there
// is no such panel, or no room next to it.
SignalTag.besideOutput = function(margin) {
    var output = $('#openwebrx-output')[0].getBoundingClientRect();
    if (!output.width) return 0;
    if (!this.isResting()) this.height = this.$el[0].offsetHeight;
    var tagBottom = this.$el[0].getBoundingClientRect().top + this.height;
    var fits = output.right + margin + this.width <= waterfallWidth();
    return output.top < tagBottom && fits? output.right + margin : 0;
};

SignalTag.printPassband = function(low, high) {
    var khz = Math.max(Math.abs(low), Math.abs(high)) >= 10000;
    var print = (hz) => String(khz? hz / 1000 : hz).replace('-', '\u2212');
    return print(low) + ' to ' + print(high) + (khz? ' kHz' : ' Hz');
};

// Popovers are not laid out with the tag, so place them under it, or above it
// if there is more room. Above is where they always go on phones.
SignalTag.positionPopover = function(popover) {
    var tag = this.$el.find('.openwebrx-tag')[0].getBoundingClientRect();
    popover.style.left = tag.left + 'px';
    popover.style.width = tag.width + 'px';
    if (Mobile.on || tag.top > window.innerHeight - tag.bottom) {
        var gap = Mobile.on? 0 : 8;
        popover.style.top = 'auto';
        popover.style.bottom = (window.innerHeight - tag.top + gap) + 'px';
        popover.style.maxHeight = (tag.top - gap - 8) + 'px';
    } else {
        popover.style.top = (tag.bottom + 8) + 'px';
        popover.style.bottom = 'auto';
        popover.style.maxHeight = (window.innerHeight - tag.bottom - 16) + 'px';
    }
};

SignalTag.updateStep = function() {
    var $listbox = $('#openwebrx-tuning-step-listbox');
    $('#openwebrx-value-step').text($listbox.find('option:selected').text());
    $('#openwebrx-steps button').each(function() {
        this.setAttribute('aria-pressed', this.dataset.step === $listbox.val());
    });
};

SignalTag.updateNoise = function() {
    $('#openwebrx-value-noise').text(UI.nrEnabled? UI.nrThreshold + ' dB' : 'Off');
    $('#openwebrx-nr-checkbox').prop('checked', UI.nrEnabled);
    $('#openwebrx-nr-level').text(UI.nrThreshold + ' dB');
    $('#openwebrx-panel-nr')[0].style.setProperty('--at', (UI.nrThreshold + 20) * 2.5 + '%');
};

SignalTag.updateMode = function() {
    var mode = Modes.findByModulation(UI.getModulation());
    $('.openwebrx-value-mode').text(mode? mode.name : '');
};

//
// Squelch line on the spectrum strip
//

function SquelchLine() {}

SquelchLine.moved = false;  // by the press that is about to become a click
SquelchLine.auto = false;   // follows the noise, see DemodulatorPanel.js

SquelchLine.init = function() {
    var me = this;
    this.$el = $('#openwebrx-squelch');
    this.$handle = $('#openwebrx-squelch-handle');
    this.$slider = $('#openwebrx-panel-receiver .openwebrx-squelch-slider');

    this.$el.on('pointerdown', '.openwebrx-squelch-grip', function(e) {
        if (me.$slider.prop('disabled') || e.button) return;
        e.preventDefault();
        this.setPointerCapture(e.pointerId);
        me.drag = { y: e.clientY, from: me.y(), moved: false };
    }).on('pointermove', '.openwebrx-squelch-grip', function(e) {
        if (!me.drag) return;
        var delta = e.clientY - me.drag.y;
        if (Math.abs(delta) > 2) me.drag.moved = true;
        if (me.drag.moved) me.set(me.drag.from + delta);
    }).on('pointerup pointercancel', '.openwebrx-squelch-grip', function(e) {
        me.moved = me.drag && me.drag.moved;
        // The line lies across the spectrum, where a click tunes
        if (me.drag && !me.moved && e.type === 'pointerup' && this !== me.$handle[0]) {
            UI.setFrequency(UI.getFrequency(e.pageX - zoom_offset_px));
            UI.toggleScanner(false);
        }
        me.drag = null;
    });

    // Not earlier than the click, which would go to what is under the handle
    // when that moves to its new level
    this.$handle.on('click', function() {
        if (!me.moved) UI.getDemodulatorPanel().switchAutoSquelch();
        me.moved = false;
    });

    this.$handle.on('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            e.stopPropagation();
            UI.getDemodulatorPanel().switchAutoSquelch();
            return;
        }
        var step = { ArrowUp: 1, ArrowDown: -1, PageUp: 10, PageDown: -10 }[e.key];
        if (!step) return;
        e.preventDefault();
        e.stopPropagation();
        Shortcuts.moveSlider(me.$slider, step);
    });
};

SquelchLine.y = function() {
    var level = parseInt(this.$slider.val()) - smeter_offset();
    var height = $('.openwebrx-spectrum-container').height();
    return Math.max(12, Math.min(height - 1,
        height * (1 - (level - spectrum.min) / (spectrum.max - spectrum.min))));
};

// Set squelch to a place on the spectrum. The very bottom turns it off.
SquelchLine.set = function(y) {
    var height = $('.openwebrx-spectrum-container').height();
    var level = spectrum.min + (1 - y / height) * (spectrum.max - spectrum.min) + smeter_offset();
    this.$slider.val(y >= height - 3? this.$slider.attr('min') : Math.min(0, Math.round(level))).change();
};

// Called whenever the spectrum changes, as its range may change.
SquelchLine.update = function() {
    if (!this.$el || !(spectrum.max > spectrum.min)) return;
    var value = parseInt(this.$slider.val());
    var none = this.$slider.prop('disabled');
    var off = none || value <= parseInt(this.$slider.attr('min'));
    var y = off? $('.openwebrx-spectrum-container').height() - 1 : this.y();
    this.$el.toggleClass('off', off)[0].style.setProperty('--y', y + 'px');

    var text = none? 'none' : off? 'off' : this.auto? 'auto' : String(value).replace('-', '\u2212');
    var key = text + value;
    if (key === this.key) return;
    this.key = key;
    this.$handle.prop('disabled', none).find('b').text(text);
    this.$handle.attr({ 'aria-valuenow': value, 'aria-valuetext': off? 'Off' : value + ' dB' });
};
