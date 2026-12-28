function BookmarkBar() {
    var me = this;
    me.modesToScan = ['lsb', 'usb', 'cw', 'am', 'sam', 'nfm'];
    me.localBookmarks = new BookmarkLocalStorage();
    me.$container = $('#openwebrx-bookmarks-container');
    me.bookmarks = {};
    me.byPriority = [];

    me.$container.on('click', '.bookmark', function(e){
        var $bookmark = $(e.target).closest('.bookmark');
        me.$container.find('.bookmark').removeClass('selected');
        if (UI.tuneBookmark($bookmark.data())) {
            $bookmark.addClass('selected');
            UI.toggleScanner(false);
        }
    });

    me.$container.on('click', '.action[data-action=edit]', function(e){
        e.stopPropagation();
        var $bookmark = $(e.target).closest('.bookmark');
        me.showEditDialog($bookmark.data());
    });

    me.$container.on('click', '.action[data-action=delete]', function(e){
        e.stopPropagation();
        var $bookmark = $(e.target).closest('.bookmark');
        me.localBookmarks.deleteBookmark($bookmark.data());
        me.loadLocalBookmarks();
    });

    $('.openwebrx-bookmark-button').click(function() { me.showEditDialog(); });

    // Add bookmark dialog
    me.$dialog = $('#openwebrx-dialog-bookmark');
    me.$dialog.find('[data-action=cancel]').click(function(){
        me.$dialog[0].close();
    });
    me.$dialog.find('form').on('submit', function(e){
        e.preventDefault();
        me.storeBookmark();
    });
}

// Place names above their frequencies, in two rows if there is the height for
// it. Those that do not fit become ticks, with user's own bookmarks being the
// last ones to go.
BookmarkBar.prototype.position = function(){
    var range = get_visible_freq_range();
    if (!range) return;

    var width = waterfallWidth();
    var menu  = $('#openwebrx-menu-button').outerWidth();
    var rows  = this.$container.height() < 90? [0] : [0, 1];
    var taken = [];

    this.byPriority.forEach(function($b) {
        var x = scale_px_from_freq($b.data('frequency'), range);
        var w = $b.data('width');
        var visible = x > 0 && x < width;
        // Names stay on the screen, only their stems go to the very edge
        var left = Math.min(Math.max(x - w / 2, menu), width - w - 2);
        // Stems go down from their names, through the rows below
        var row = visible && x >= left? rows.find(function(row) {
            return !taken.some(function(t) {
                if (t.row === row) return left < t.right + 8 && left + w + 8 > t.left;
                return t.row < row? t.x > left - 3 && t.x < left + w + 3 : x > t.left - 3 && x < t.right + 3;
            });
        }) : undefined;
        var fits = row !== undefined;
        if (fits) taken.push({ row: row, x: x, left: left, right: left + w });
        $b.toggleClass('tick', !fits).css({ display: visible? '' : 'none', left: x });
        $b[0].style.setProperty('--shift', (left - x) + 'px');
        $b[0].style.setProperty('--row', row || 0);
    });
};

BookmarkBar.prototype.loadLocalBookmarks = function(){
    var bwh = bandwidth / 2;
    var start = center_freq - bwh;
    var end = center_freq + bwh;
    var bookmarks = this.localBookmarks.getBookmarks().filter(function(b){
        return b.frequency >= start && b.frequency <= end;
    });
    this.replace_bookmarks(bookmarks, 'local', true);
};

BookmarkBar.prototype.replace_bookmarks = function(bookmarks, source, editable) {
    editable = !!editable;
    bookmarks = bookmarks.map(function(b){
        b.source = source;
        b.editable = editable;
        return b;
    });
    this.bookmarks[source] = bookmarks;
    this.render();
};

BookmarkBar.prototype.render = function(){
    var bookmarks = Object.values(this.bookmarks).reduce(function(l, v){ return l.concat(v); });
    bookmarks = bookmarks.sort(function(a, b) {
        if (a.frequency != b.frequency) {
            return a.frequency - b.frequency;
        } else if (a.source == 'dial_frequencies') {
            // green bookmarks (bandplan) at the bottom
            return -1;
        } else {
            // then yellow bookmarks (server), then blue ones (local)
            return ((a.source == 'server') && (b.source == 'local')) ? -1 : 1;
        }
    });

    var icon = function(action, title, path) {
        return '<button type="button" class="action" data-action="' + action + '" title="' + title + '" aria-label="' + title + '">' +
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + path + '" /></svg></button>';
    };
    var elements = bookmarks.map(function(b) {
        var $label = $('<div class="bookmark-content"></div>').append($('<span></span>').text(b.name));
        if (b.editable) $label.append(
            icon('edit', 'Edit', 'M5 19h3L19 8l-3-3L5 16z'),
            icon('delete', 'Delete', 'M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13')
        );
        var $bookmark = $('<div class="bookmark"></div>').attr('data-source', b.source).append($label);
        if (b.description) {
            $bookmark.prop('title', b.description);
        }
        // All letters have the same width, so there is no need to measure
        return $bookmark.data(b).data('width', Math.min(b.name.length, 18) * 7.8 + 6);
    });

    var order = ['local', 'dial_frequencies', 'server'];
    this.byPriority = elements.slice().sort(function(a, b) {
        return order.indexOf(a.data('source')) - order.indexOf(b.data('source'));
    });

    this.$container.find('.bookmark').remove();
    this.$container.append(elements);
    this.position();
};

BookmarkBar.prototype.showEditDialog = function(bookmark) {
    if (!bookmark) {
        var freq  = UI.getFrequency();
        var mode1 = UI.getModulation();
        var mode2 = UI.getUnderlying();
        if (!!mode1 && !!mode2) {
            // check for default underlying demod
            var m = Modes.findByModulation(mode1);
            if (m && m.underlying.indexOf(mode2) == 0) mode2 = '';
        }
        bookmark = {
            name        : '',
            frequency   : freq,
            modulation  : mode1,
            underlying  : mode2,
            description : '',
            scannable   : this.modesToScan.indexOf(mode1) >= 0
        }
    }
    this.$dialog.bookmarkDialog().setValues(bookmark);
    this.$dialog.find('.openwebrx-dialog-error').text('');
    this.$dialog.find('h2').text(bookmark.id? 'Edit bookmark' : 'Add bookmark');
    this.$dialog[0].showModal();
};

BookmarkBar.prototype.sanitizeBookmark = function(b) {
    // must have name, frequency, and modulation
    if (!b.name || !b.frequency || !b.modulation)
        return "Must have name, frequency, and modulation.";

    // must have non-empty name
    b.name = b.name.trim();
    if (b.name.length <= 0) return "Must have a non-empty name.";

    // must have positive frequency
    b.frequency = Number(b.frequency);
    if (b.frequency <= 0) return "Frequency must be positive.";

    // must have valid modulation
    var mode = Modes.findByModulation(b.modulation);
    if (!mode) return "Must have valid modulation."

    // check that underlying demodulator is valid
    if (!b.underlying)
        b.underlying = '';
    else if (!mode.underlying)
        return "Must not have underlying modulation.";
    else if (mode.underlying.indexOf(b.underlying) < 0)
        return "Must have valid underlying modulation.";

    return null;
};

BookmarkBar.prototype.storeBookmark = function() {
    var me = this;
    var bookmark = this.$dialog.bookmarkDialog().getValues();
    if (!bookmark) return;

    var error = this.sanitizeBookmark(bookmark);
    this.$dialog.find('.openwebrx-dialog-error').text(error || '');
    if (error) return;

    var bookmarks = me.localBookmarks.getBookmarks();

    if (!bookmark.id) {
        if (bookmarks.length) {
            bookmark.id = 1 + Math.max.apply(Math, bookmarks.map(function(b){ return b.id || 0; }));
        } else {
            bookmark.id = 1;
        }
    }

    bookmarks = bookmarks.filter(function(b) { return b.id !== bookmark.id; });
    bookmarks.push(bookmark);

    me.localBookmarks.setBookmarks(bookmarks);
    me.loadLocalBookmarks();
    me.$dialog[0].close();
};

BookmarkBar.prototype.getAllBookmarks = function() {
    var sb = this.bookmarks['server'];
    var lb = this.bookmarks['local'];
    return !sb.length? (!lb.length? [] : lb) : !lb.length? sb : sb.concat(lb);
};
