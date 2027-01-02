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
    irisember: {
        name: 'Iris Ember',
        ground: '#140A2E', fill: '#39156D', line: '#77217C', muted: '#AC9B93',
        text: '#FFEACA', accent: '#FF6B4A', second: '#D364A0', third: '#FFD08A', warn: '#FF4A6E',
        waterfall: ['#140A2E', '#1F0D40', '#2C1157', '#3F1778', '#C2308F', '#FF6B4A', '#FF9364', '#FFB77A', '#FFD08A']
    },
    ultraviolet: {
        name: 'Ultraviolet',
        ground: '#0B0620', fill: '#281376', line: '#4320BF', muted: '#9D98AB',
        text: '#F6F0FF', accent: '#A67BFF', second: '#906EFF', warn: '#FF7A66',
        waterfall: ['#0B0620', '#110933', '#190C4B', '#25116D', '#5B2BFF', '#A67BFF', '#C2A2FF', '#DAC4FF', '#EBDDFF']
    },
    tangerinesky: {
        name: 'Tangerine Sky',
        ground: '#0F3494', fill: '#204BA9', line: '#446AB9', muted: '#C4D1E7',
        text: '#EAF2F9', accent: '#F6A584', second: '#8EBBF6', third: '#FFC08A', warn: '#FFD84A',
        waterfall: ['#0F3494', '#1E49A7', '#3263C0', '#4D88E2', '#C4DAF0', '#FFC08A', '#FF9E64', '#FF8044', '#FF6B2C']
    },
    emeraldnight: {
        name: 'Emerald Night',
        ground: '#04140F', fill: '#083326', line: '#0B523A', muted: '#92A19A',
        text: '#EFFDF5', accent: '#5ED6A0', second: '#439A7A', warn: '#FF7A66',
        waterfall: ['#04140F', '#051E16', '#072A20', '#0A3B2D', '#0F7D55', '#5ED6A0', '#90E5BD', '#BCF2D7', '#DCFBE9']
    },
    infrared: {
        name: 'Infrared',
        ground: '#0E0513', fill: '#4D0A3C', line: '#860D48', muted: '#A59599',
        text: '#FFEAE8', accent: '#FF5C7A', second: '#E35082', third: '#FFD0CC', warn: '#FFB84D',
        waterfall: ['#0E0513', '#1D061D', '#31082A', '#4C0A3B', '#D81159', '#FF5C7A', '#FF8A9B', '#FFB3B8', '#FFD0CC']
    },
    persimmonteal: {
        name: 'Persimmon Teal',
        ground: '#063B44', fill: '#0A5159', line: '#266E6F', muted: '#ABCBC6',
        text: '#CEE9E1', accent: '#E29E85', second: '#7CC4B0', third: '#FFC58F', warn: '#FFD84A',
        waterfall: ['#063B44', '#084850', '#0B5860', '#0F6F76', '#7CC4B0', '#FFC58F', '#FA9D6D', '#F5794F', '#F2603A']
    },
    alpinedusk: {
        name: 'Alpine Dusk',
        ground: '#101B3A', fill: '#253161', line: '#504684', muted: '#ABA5A9',
        text: '#FFF1E6', accent: '#F09AA8', second: '#A488BB', third: '#FFE0C7', warn: '#FF6B5C',
        waterfall: ['#101B3A', '#172348', '#212D59', '#2E3A71', '#7D5BA8', '#F09AA8', '#F6B6B4', '#FBCEBF', '#FFE0C7']
    },
    daylight: {
        name: 'Daylight', light: true,
        ground: '#F4F7F3', fill: '#D5E3D8', line: '#9DB5A4', muted: '#46604F',
        text: '#10231A', accent: '#0A6B3B', warn: '#B3261E',
        waterfall: ['#FFFFFF', '#E5F0E9', '#9CC9AE', '#439166', '#0E5C36', '#083921', '#031C0F']
    },
    bloodorange: {
        name: 'Blood Orange', light: true,
        ground: '#FFF1DC', fill: '#FFD8B0', line: '#FF8D56', muted: '#795251',
        text: '#3D0A12', accent: '#C92A1E', second: '#B74622', third: '#98593C', warn: '#8E1B6E',
        waterfall: ['#FFF1DC', '#FFE4C5', '#FFD5A9', '#FFBF82', '#FF6A2B', '#C92A1E', '#911D19', '#601215', '#3D0A12']
    },
    limecobalt: {
        name: 'Lime Cobalt', light: true,
        ground: '#F3F8B8', fill: '#D6E885', line: '#72B99D', muted: '#4A5B80',
        text: '#0A1F6B', accent: '#1B55C4', second: '#33708E', third: '#586E6B', warn: '#B3261E',
        waterfall: ['#F3F8B8', '#EAF3A9', '#E0ED96', '#D1E57B', '#4FA9A6', '#1B55C4', '#143FA0', '#0E2C81', '#0A1F6B']
    },
    glaciermint: {
        name: 'Glacier Mint', light: true,
        ground: '#EEFFF9', fill: '#B6F3E2', line: '#83BCB7', muted: '#3D6677',
        text: '#0B3A52', accent: '#177A8C', second: '#277A81', warn: '#B3261E',
        waterfall: ['#EEFFF9', '#E0FCF3', '#CFF8EC', '#B7F3E2', '#4CCFC0', '#1A8C9C', '#146B7E', '#0F4E64', '#0B3A52']
    },
    blackplum: {
        name: 'Black Plum', light: true,
        ground: '#F9E6F2', fill: '#EFCEE4', line: '#CA94C2', muted: '#645168',
        text: '#1C0A26', accent: '#53205F', second: '#994693', warn: '#B3261E',
        waterfall: ['#F9E6F2', '#F3D9EA', '#ECC8E0', '#E3B0D3', '#9A4794', '#53205F', '#3D1748', '#2A1034', '#1C0A26']
    },
    buttercocoa: {
        name: 'Butter Cocoa', light: true,
        ground: '#FFF6D6', fill: '#F8E09E', line: '#D4A665', muted: '#6B5949',
        text: '#2A140B', accent: '#7A4524', second: '#8E6336', warn: '#B3261E',
        waterfall: ['#FFF6D6', '#FDF0C7', '#FAE9B5', '#F7DF9B', '#C68F4E', '#7A4524', '#5A311A', '#3E2011', '#2A140B']
    },
    rosewater: {
        name: 'Rosewater', light: true,
        ground: '#FFF3F2', fill: '#FFD8DA', line: '#F590A4', muted: '#834C63',
        text: '#5A1535', accent: '#BC3C66', second: '#A6516B', warn: '#9A3412',
        waterfall: ['#FFF3F2', '#FFECEC', '#FFE3E4', '#FFD6D8', '#F58FA3', '#BC3C66', '#952C52', '#721F41', '#5A1535']
    },
    coldplunge: {
        name: 'Cold Plunge', light: true,
        ground: '#EAF5FF', fill: '#C9E2FD', line: '#70B0F2', muted: '#4A5B8A',
        text: '#0B1F5C', accent: '#1A57C2', second: '#316BB5', warn: '#B3261E',
        waterfall: ['#EAF5FF', '#DCEDFE', '#CAE3FD', '#B1D5FB', '#4A9BEE', '#1A57C2', '#144199', '#0F2D76', '#0B1F5C']
    },
    goldenhour: {
        name: 'Golden Hour', light: true,
        ground: '#FFF3C4', fill: '#FFDB7F', line: '#CAA579', muted: '#704E7D',
        text: '#48216A', accent: '#5B2A86', second: '#AE4575', third: '#9A5756', warn: '#B3261E',
        waterfall: ['#FFF3C4', '#FFECAF', '#FFE395', '#FFD671', '#FF9A3D', '#E0567A', '#AB447F', '#7C3583', '#5B2A86']
    },
    olivegrove: {
        name: 'Olive Grove', light: true,
        ground: '#F7F5DA', fill: '#E2E3AC', line: '#AAB263', muted: '#575E47',
        text: '#1F2A14', accent: '#55662A', second: '#657034', warn: '#B3261E',
        waterfall: ['#F7F5DA', '#F0EFCA', '#E7E7B6', '#DADB9A', '#96A14A', '#55662A', '#3F4E21', '#2C391A', '#1F2A14']
    },
    orchidsky: {
        name: 'Orchid Sky', light: true,
        ground: '#FBE8FF', fill: '#EFCFFF', line: '#AC9AFF', muted: '#53548C',
        text: '#111A5E', accent: '#395BE0', second: '#6F5BA8', third: '#605CBB', warn: '#B3261E',
        waterfall: ['#FBE8FF', '#F5DBFF', '#EECBFF', '#E3B5FF', '#9A8CFF', '#3E63F0', '#2C46B6', '#1C2C82', '#111A5E']
    },
    acidmoss: {
        name: 'Acid Moss', light: true,
        ground: '#F8FFC2', fill: '#DDF247', line: '#98BE24', muted: '#5A6245',
        text: '#10190B', accent: '#3F5F17', second: '#5B7716', warn: '#B3261E',
        waterfall: ['#F8FFC2', '#F3FCA9', '#ECF98B', '#E2F560', '#8DB61E', '#3F5F17', '#2C4312', '#1C2A0E', '#10190B']
    },
    washeddenim: {
        name: 'Washed Denim', light: true,
        ground: '#F2F6FB', fill: '#D8E2F0', line: '#97AFD2', muted: '#535D73',
        text: '#14213D', accent: '#35548A', second: '#526C95', warn: '#B3261E',
        waterfall: ['#F2F6FB', '#E7EDF6', '#D8E3F0', '#C4D4E8', '#6F90BF', '#35548A', '#28406B', '#1C2E50', '#14213D']
    },
    warmstone: {
        name: 'Warm Stone', light: true,
        ground: '#FBFAF7', fill: '#E9E5DF', line: '#B7B0A7', muted: '#615F5D',
        text: '#23211F', accent: '#6E6963', second: '#726E68', warn: '#B3261E',
        waterfall: ['#FBFAF7', '#F6F4F0', '#F0EDE8', '#E8E4DD', '#B6AFA6', '#6E6963', '#504C48', '#363330', '#23211F']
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
