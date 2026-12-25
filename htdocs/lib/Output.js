//
// Output panel: decoded text and pictures, message log, and chat
//
// The panels of all decoders live inside. The panel opens when a decoder
// starts, and also when there is an error or a chat message to show.
//

function Output() {}

Output.tab = null;

Output.init = function() {
    var me = this;
    this.$el = $('#openwebrx-output');

    this.$el.on('click', '[role=tab]', function() { me.show(this.dataset.tab); });
    this.$el.find('[data-action=close]').on('click', function() { me.hide(); });
    this.$el.find('[data-action=clear]').on('click', function() { me.clear(); });
};

Output.isOpen = function() {
    return !this.$el.prop('hidden');
};

Output.decoderPanels = function() {
    return this.$el.find('.openwebrx-panel').not('#openwebrx-panel-log').filter(function() {
        // Stations announce themselves a while after tuning in, if at all
        if (this.querySelector('.rds-container') && !$(this).find('.rds-autoclear').text()) return false;
        return panel_displayed(this);
    });
};

Output.show = function(tab) {
    if (tab === 'decoder' && !this.decoderPanels().length) tab = 'messages';
    this.tab = tab;
    this.$el.prop('hidden', false).attr('data-tab', tab);
    this.$el.find('[role=tab]').each(function() {
        var on = this.dataset.tab === tab;
        this.setAttribute('aria-selected', on);
        if (on) this.classList.remove('unread');
    });
    // Digital voice details have nothing to clear
    this.$el.find('[data-action=clear]').prop('hidden',
        tab === 'decoder' && !this.decoderPanels().not('.openwebrx-meta-panel').length);
    // Nothing could be measured or scrolled while hidden
    $('.nano').nanoScroller();
    $('.nano:visible').nanoScroller({ scroll: 'bottom' });
    this.$el.find('tbody, #openwebrx-messages, #openwebrx-chat-messages').scrollTop(1e9);
    mkscale();
};

Output.hide = function() {
    this.$el.prop('hidden', true);
};

// Open the panel on a given tab, or close it when already there.
Output.toggle = function(tab) {
    if (this.isOpen() && this.tab === tab) this.hide(); else this.show(tab);
};

// Something has arrived: show it, but do not take over an open panel.
Output.notify = function(tab) {
    if (!this.isOpen()) {
        this.show(tab);
    } else if (this.tab !== tab) {
        this.$el.find('[data-tab=' + tab + '][role=tab]').addClass('unread');
    }
};

// Decoder panels have been shown or hidden.
Output.update = function() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => {
        var panels = this.decoderPanels();
        var $tab = this.$el.find('[role=tab][data-tab=decoder]').prop('hidden', !panels.length);
        var mode = Modes.findByModulation(UI.getModulation());
        if (mode) $tab.text(panels.find('.rds-container').length? 'Station' : mode.name);

        var ids = panels.map(function() { return this.id; }).get().join();
        if (ids === this.shown) return;
        this.shown = ids;

        if (panels.length) {
            this.show('decoder');
        } else if (this.tab === 'decoder') {
            this.hide();
        }
    }, 0);
};

Output.clear = function() {
    if (this.tab === 'messages') {
        $('#openwebrx-messages').empty();
    } else if (this.tab === 'chat') {
        $('#openwebrx-chat-messages').empty();
    } else {
        // Decoders bring their own clear buttons, hidden by the style sheet
        this.decoderPanels().children('.openwebrx-button').click();
        $('#openwebrx-digimode-content .nano-content').contents().not('#openwebrx-cursor-blink').remove();
    }
};
