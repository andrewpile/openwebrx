//
// Color palettes for the receiver page
//
// A palette colors the controls, the frequency scale, the spectrum, and,
// unless another waterfall theme is chosen, the waterfall. The style sheets
// see its colors as CSS variables, canvases ask Palette.color().
//

function Palette() {}

Palette.current = null;

// Waterfall colors go from the weakest signal to the strongest one
Palette.list = {
    phosphor: {
        name: 'Phosphor',
        ground: '#04140B', fill: '#0E3A24', line: '#2F5B42', muted: '#9CC9AE',
        text: '#D9FFE8', accent: '#5CFF9D', warn: '#FF6B5C',
        waterfall: ['#030E09', '#052215', '#0F5733', '#28A060', '#5CFF9D', '#A8FFCB', '#E6FFF0']
    },
    amber: {
        name: 'Amber',
        ground: '#150D02', fill: '#40290A', line: '#665024', muted: '#D0B98F',
        text: '#FFF0D4', accent: '#FFB627', warn: '#FF6B5C',
        waterfall: ['#0E0801', '#241502', '#633A07', '#B5710D', '#FFB627', '#FFD98D', '#FFF6E0']
    },
    ice: {
        name: 'Ice',
        ground: '#04101A', fill: '#0D3349', line: '#2C546C', muted: '#9DBED2',
        text: '#DDF3FF', accent: '#5CCBFF', warn: '#FF7A66',
        waterfall: ['#030B12', '#051D2D', '#0C4C70', '#258BBE', '#5CCBFF', '#AAE4FF', '#EAF8FF']
    },
    violet: {
        name: 'Violet',
        ground: '#0D0719', fill: '#2E1D4F', line: '#4F3D73', muted: '#B9AAD3',
        text: '#F0E7FF', accent: '#BD92FF', warn: '#FF7A66',
        waterfall: ['#090411', '#190C2E', '#432177', '#8151C8', '#BD92FF', '#DCC5FF', '#F6EFFF']
    },
    night: {
        name: 'Red night',
        ground: '#120403', fill: '#3E120D', line: '#6B2F28', muted: '#D09A91',
        text: '#FFD9D2', accent: '#FF6250', warn: '#FFC24B',
        waterfall: ['#0C0202', '#230705', '#64150E', '#B53224', '#FF6250', '#FFA99E', '#FFE3DE']
    },
    mono: {
        name: 'Mono',
        ground: '#0B0B0B', fill: '#2C2C2C', line: '#505050', muted: '#B4B4B4',
        text: '#F2F2F2', accent: '#FFFFFF', warn: '#FF6B5C',
        waterfall: ['#060606', '#151515', '#404040', '#828282', '#CFCFCF', '#E9E9E9', '#FFFFFF']
    },
    daylight: {
        name: 'Daylight', light: true,
        ground: '#F4F7F3', fill: '#D5E3D8', line: '#9DB5A4', muted: '#46604F',
        text: '#10231A', accent: '#0A6B3B', warn: '#B3261E',
        waterfall: ['#FFFFFF', '#E5F0E9', '#9CC9AE', '#439166', '#0E5C36', '#083921', '#031C0F']
    }
};

Palette.load = function() {
    this.set(LS.has('ui_palette')? LS.loadStr('ui_palette') : 'phosphor', false);
};

Palette.color = function(role) {
    return this.list[this.current || 'phosphor'][role];
};

// Apply palette by its name. Choosing one also brings the waterfall along.
Palette.set = function(name, chosen = true) {
    if (!(name in this.list)) name = 'phosphor';

    if (this.current !== name) {
        this.current = name;
        var palette = this.list[name];
        var root = document.documentElement;
        ['ground', 'fill', 'line', 'muted', 'text', 'accent', 'warn'].forEach(function(role) {
            root.style.setProperty('--' + role, palette[role]);
        });
        root.style.setProperty('--waterfall', palette.waterfall.join(', '));
        root.style.colorScheme = palette.light? 'light' : 'dark';
        $('meta[name="theme-color"]').attr('content', palette.ground);

        // Redraw what is not drawn by the browser
        if (waterfall_setup_done) mkscale();
        if (bandplan) bandplan.draw();
    }

    if (chosen) {
        LS.save('ui_palette', name);
        UI.setWfTheme('palette');
    }
    if (UI.wfTheme === 'palette') Waterfall.setTheme(this.color('waterfall'));

    $('.openwebrx-swatch').each(function() {
        this.setAttribute('aria-checked', this.dataset.palette === name);
    });
};

// Fill given element with a swatch for each palette.
Palette.renderSwatches = function($el) {
    var me = this;
    $el.append($.map(this.list, function(palette, name) {
        return $('<button type="button" role="radio" class="openwebrx-swatch"></button>')
            .attr({ 'data-palette': name, 'aria-label': palette.name, 'title': palette.name })
            .attr('aria-checked', name === me.current)
            .css('background', 'linear-gradient(90deg, ' + palette.ground + ' 50%, ' + palette.accent + ' 50%)')
            .on('click', function() { me.set(name); });
    }));
};

// Do not flash another palette while the page loads
Palette.load();
