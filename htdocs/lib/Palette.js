//
// Color palettes for the receiver page
//
// A palette colors the controls, the frequency scale, the spectrum, and,
// unless another waterfall theme is chosen, the waterfall. The style sheets
// see its colors as CSS variables, canvases ask Palette.color().
//

function Palette() {}

Palette.current = null;

// What to use for whoever has not chosen one
Palette.standard = 'spectrum';

// Palettes of several colors have a second one for bands, buttons and levels,
// and a third one for labels and peaks. The others use what comes next here.
Palette.roles = {
    ground: ['ground'], fill: ['fill'], line: ['line'], muted: ['muted'],
    text: ['text'], accent: ['accent'], warn: ['warn'],
    second: ['second', 'accent'], level: ['second', 'text'],
    third: ['third', 'accent'], label: ['third', 'text']
};

// Waterfall colors go from the weakest signal to the strongest one
Palette.list = {
    spectrum: {
        name: 'Spectrum',
        ground: '#04060F', fill: '#0C2260', line: '#2C4A8E', muted: '#A3B6DE',
        text: '#F2F6FF', accent: '#FFE23D', second: '#35D6F0', third: '#FF7A6B', warn: '#FF4A5E',
        waterfall: [
            '#03040B', '#040618', '#040825', '#050D36', '#061247', '#082167', '#0A2F86', '#117CA7', '#16CFE0', '#5FE84A',
            '#FFE23D', '#FFB634', '#FF8A2B', '#FF722D', '#FF5A2E', '#FF4A39', '#FF3A44', '#FF3448', '#FF2E4C'
        ]
    },
    aurora: {
        name: 'Aurora',
        ground: '#050B18', fill: '#0D2A45', line: '#2B5470', muted: '#9DBACB',
        text: '#E6F6FF', accent: '#FF8FD2', second: '#5CF2A6', third: '#8FD8FF', warn: '#FF7A66',
        waterfall: [
            '#040916', '#050C1C', '#050F22', '#071429', '#08192F', '#0A263A', '#0B3245', '#177668', '#1FC98F', '#8F8BFF',
            '#FF5FBC', '#FF93D2', '#FFA9DC', '#FFBDE4', '#FFD0EC', '#FFDDF2', '#FFE9F7', '#FFF4FB', '#FFFFFF'
        ]
    },
    sunset: {
        name: 'Sunset',
        ground: '#0C0718', fill: '#2C1654', line: '#553A7E', muted: '#BDA9D6',
        text: '#FFF0E6', accent: '#FFB347', second: '#FF6FA8', third: '#B79BFF', warn: '#FF6B5C',
        waterfall: [
            '#0A0616', '#0F0921', '#130B2B', '#190E36', '#1E1040', '#311454', '#431768', '#842177', '#C42A86', '#F0386B',
            '#FF7A45', '#FF9949', '#FFB84D', '#FFC964', '#FFD97A', '#FFE398', '#FFEDB5', '#FFF3CB', '#FFF9E0'
        ]
    },
    reef: {
        name: 'Reef',
        ground: '#03121A', fill: '#0A3A48', line: '#2A6470', muted: '#9CC4C8',
        text: '#EAFBF8', accent: '#FF8068', second: '#45DCCB', third: '#FFD58A', warn: '#FF6B7A',
        waterfall: [
            '#020F16', '#03151E', '#031A25', '#04212C', '#052833', '#073641', '#08434E', '#1F8A87', '#35D0C0', '#F5D06C',
            '#FF7355', '#FF9878', '#FFB08A', '#FFC099', '#FFD0A8', '#FFDCBD', '#FFE8D2', '#FFF4E9', '#FFFFFF'
        ]
    },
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
    this.set(LS.has('ui_palette')? LS.loadStr('ui_palette') : this.standard, false);
};

Palette.color = function(role) {
    var palette = this.list[this.current || this.standard];
    return palette[(this.roles[role] || [role]).find((name) => name in palette)];
};

// Apply palette by its name. Choosing one also brings the waterfall along.
Palette.set = function(name, chosen = true) {
    if (!(name in this.list)) name = this.standard;

    if (this.current !== name) {
        this.current = name;
        var palette = this.list[name];
        var root = document.documentElement;
        Object.keys(this.roles).forEach(function(role) {
            root.style.setProperty('--' + role, Palette.color(role));
        });
        root.style.setProperty('--waterfall', palette.waterfall.join(', '));
        root.style.colorScheme = palette.light? 'light' : 'dark';
        $('meta[name="theme-color"]').attr('content', palette.ground);

        // Redraw what is not drawn by the browser
        if (waterfall_setup_done) mkscale();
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
            .css('background', 'linear-gradient(90deg, ' + palette.ground + ' 50%, ' + palette.accent + ' 50%'
                + (palette.second? ' 75%, ' + palette.second + ' 75%' : '') + ')')
            .on('click', function() { me.set(name); });
    }));
};

// Do not flash another palette while the page loads
Palette.load();
