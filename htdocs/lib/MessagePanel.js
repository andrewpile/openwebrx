function MessagePanel(el) {
    this.el = el;
    this.render();
    this.initClearButton();
}

// Modes shown by this panel.
MessagePanel.prototype.modes = [];

// Table columns. Name is the CSS class, while optional style and span
// only apply to the table body.
MessagePanel.prototype.columns = [];

MessagePanel.prototype.supportsMessage = function(message) {
    return this.modes.includes(message.mode);
};

MessagePanel.prototype.render = function() {
    var titles = this.columns.map((c) => Utils.html`<th class="${c.name}">${c.title}</th>`);
    $(this.el).append('<table><thead><tr>' + titles.join('') + '</tr></thead><tbody></tbody></table>');
};

// Make table cells out of values, one per column. The values are text,
// unless they are ready-made markup (see Utils.html).
MessagePanel.prototype.makeCells = function(values) {
    return new Html(this.columns.map(function(c, i) {
        var style = c.style? Utils.html` style="${c.style}"` : '';
        var span  = c.span? Utils.html` colspan="${c.span}"` : '';
        return Utils.html`<td class="${c.name}"${style}${span}>${values[i]}</td>`;
    }).join(''));
};

// Make a dotted line with an attribute name and its value.
MessagePanel.prototype.makeAttr = function(name, value) {
    return Utils.html`<div style="border-bottom:1px dotted;"><span style="float:left;">${name
        }</span><span style="float:right;word-break:break-all;">${value}</span></div>`;
};

// Append a table row with given cells.
MessagePanel.prototype.addRow = function(cells) {
    return $('<tr>' + cells + '</tr>').appendTo($(this.el).find('tbody'));
};

// Append a table row starting a message, marked with the sender's color.
MessagePanel.prototype.addHead = function(values, color) {
    this.addRow(this.makeCells(values)).addClass('head').css('--sender', color || '');
};

MessagePanel.prototype.pushMessage = function(message) {
};

// Automatic clearing is not enabled by default.
// Call this method from the constructor to enable.
MessagePanel.prototype.initClearTimer = function() {
    var me = this;
    if (me.removalInterval) clearInterval(me.removalInterval);
    me.removalInterval = setInterval(function () {
        me.clearMessages(250);
    }, 15000);
};

// Clear all currently shown messages.
MessagePanel.prototype.clearMessages = function(toRemain) {
    var $elements = $(this.el).find('tbody tr');
    // limit to 1000 entries in the list since browsers get laggy at some point
    var toRemove = $elements.length - toRemain;
    if (toRemove <= 0) return;
    $elements.slice(0, toRemove).remove();
};

// Add CLEAR button to the message list.
MessagePanel.prototype.initClearButton = function() {
    var me = this;
    me.clearButton = $(
        '<div class="openwebrx-button">Clear</div>'
    );
    me.clearButton.css({
        position: 'absolute',
        top: '10px',
        right: '10px'
    });
    me.clearButton.on('click', function() {
        me.clearMessages(0);
    });
    $(me.el).append(me.clearButton);
};

// Scroll to the bottom of the message list.
MessagePanel.prototype.scrollToBottom = function() {
    var $t = $(this.el).find('tbody');
    $t.scrollTop($t[0].scrollHeight);
};

function WsjtMessagePanel(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
    this.qsoModes = ['FT8', 'JT65', 'JT9', 'FT4', 'FST4', 'Q65', 'MSK144'];
    this.beaconModes = ['WSPR', 'FST4W'];
    this.modes = [].concat(this.qsoModes, this.beaconModes);
}

WsjtMessagePanel.prototype = Object.create(MessagePanel.prototype);

WsjtMessagePanel.prototype.columns = [
    { title: 'UTC', name: 'time' },
    { title: 'dB', name: 'decimal' },
    { title: 'DT', name: 'decimal' },
    { title: 'Freq', name: 'decimal freq' },
    { title: 'Message', name: 'message', style: 'font-family:monospace;' }
];

WsjtMessagePanel.prototype.pushMessage = function(msg) {
    var linkedmsg = msg['msg'];
    var matches;

    if (this.qsoModes.indexOf(msg['mode']) >= 0) {
        matches = linkedmsg.match(/^(.*?)([A-Z0-9\/]+)\s([A-Z0-9\/]+)\s(([A-R]{2}[0-9]{2})|(R?[+\-]?[0-9]{2})|(RRR))$/);
        if (matches) {
            var destination = matches[2]!=='CQ' && matches[2]!=='DX' && matches[2]!=='TEST'?
                Utils.linkifyCallsign(matches[2]) : matches[2];
            var locator = matches[5] && matches[5]!=='RR73'?
                Utils.linkifyLocator(matches[5]) : matches[4];
            linkedmsg = Utils.html`${matches[1]}${destination} ${Utils.linkifyCallsign(matches[3])} ${locator}`;
        }
    } else if (this.beaconModes.indexOf(msg['mode']) >= 0) {
        matches = linkedmsg.match(/([A-Z0-9]+)\s([A-R]{2}[0-9]{2})\s([0-9]+)/);
        if (matches) {
            linkedmsg = Utils.html`${Utils.linkifyCallsign(matches[1])} ${Utils.linkifyLocator(matches[2])} ${matches[3]}`;
        }
    }
    this.addRow(this.makeCells([
        Utils.HHMMSS(msg['timestamp']), msg['db'], msg['dt'], msg['freq'], linkedmsg
    ])).attr('data-timestamp', msg['timestamp']);
    this.scrollToBottom();
}

function PacketMessagePanel(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

PacketMessagePanel.prototype = Object.create(MessagePanel.prototype);

PacketMessagePanel.prototype.modes = ['APRS', 'AIS', 'SONDE'];

PacketMessagePanel.prototype.columns = [
    { title: 'UTC', name: 'time' },
    { title: 'Callsign', name: 'callsign' },
    { title: 'Coord', name: 'coord' },
    { title: 'Comment', name: 'message' }
];

PacketMessagePanel.prototype.pushMessage = function(msg) {
    if (msg.type && msg.type === 'thirdparty' && msg.forwarded) {
        msg = msg.forwarded;
    }

    var source = msg.source;
    if (msg.type) {
        if (msg.type === 'nmea') {
            // Do not show AIS-specific stuff for now
            return;
        }
        if (msg.type === 'item') {
            source = msg.item;
        }
        if (msg.type === 'object') {
            source = msg.object;
        }
    }

    var timestamp = msg.timestamp? Utils.HHMMSS(msg.timestamp) : '';

    var classes = [];
    var styles = {};
    var overlay = '';
    var stylesToString = function (s) {
        return $.map(s, function (value, key) {
            return key + ':' + value + ';'
        }).join('')
    };
    if (msg.symbol) {
        classes.push('aprs-symbol');
        classes.push('aprs-symboltable-' + (msg.symbol.table === '/' ? 'normal' : 'alternate'));
        styles['background-position-x'] = -(msg.symbol.index % 16) * 15 + 'px';
        styles['background-position-y'] = -Math.floor(msg.symbol.index / 16) * 15 + 'px';
        if (msg.symbol.table !== '/' && msg.symbol.table !== '\\') {
            var s = {};
            s['background-position-x'] = -(msg.symbol.tableindex % 16) * 15 + 'px';
            s['background-position-y'] = -Math.floor(msg.symbol.tableindex / 16) * 15 + 'px';
            overlay = Utils.html`<div class="aprs-symbol aprs-symboltable-overlay" style="${stylesToString(s)}"></div>`;
        }
    } else if (msg.lat && msg.lon) {
        classes.push('openwebrx-maps-pin');
        overlay = Utils.html`<svg viewBox="0 0 20 35"><use xlink:href="static/gfx/svg-defs.svg#maps-pin"></use></svg>`;
    }
    var attrs = Utils.html`class="${classes.join(' ')}" style="${stylesToString(styles)}"`;
    var link  = Utils.linkToMap(msg.lat && msg.lon? source : null, overlay, attrs);

    // Compose comment
    var comment = msg.comment || msg.message || '';
    if (comment !== '') {
        // Show comment as it is
    } else if (msg.weather) {
        // Add weather readings
        if (msg.weather.temperature) {
            comment += 'Temperature ' + msg.weather.temperature.toFixed(1) + '°C';
        }
        if (msg.weather.humidity) {
            comment += (comment? ', ':'') + 'Humidity ' + msg.weather.humidity + '%';
        }
        if (msg.weather.barometricpressure) {
            comment += (comment? ', ':'') + 'Pressure ' + msg.weather.barometricpressure.toFixed(1) + ' mbar';
        }
    } else if (msg.altitude || msg.speed) {
        // Add position readings
        if (msg.altitude) {
            comment += 'Altitude ' + msg.altitude.toFixed(0) + ' m';
            if (msg.vspeed > 0) comment += ' ↑' + msg.vspeed.toFixed(1) + ' m/s';
            if (msg.vspeed < 0) comment += ' ↓' + (-msg.vspeed).toFixed(1) + ' m/s';
        }
        if (msg.speed) {
            comment += (comment? ', ':'') + 'Speed ' + msg.speed.toFixed(1) + ' km/h';
            if (msg.course) comment += ' ' + Utils.degToCompass(msg.course);
        }
    } else if (msg.device) {
        // Add device model and manufacturer
        comment = Utils.deviceName(msg.device);
    } else if (msg.country) {
        // Add country flag and name in lieu of comment
        comment = new Html(Lookup.cdata2country([msg.ccode, Utils.htmlEscape(msg.country)]));
    } else if (msg.mode === 'AIS') {
        // Get country flag and name from the MMSI
        comment = new Html(Lookup.mmsi2country(source));
    }

    // Linkify source based on what it is (sonde, vessel, or HAM callsign)
    source = Utils.linkifyByMode(msg.mode, source);

    this.addRow(this.makeCells([timestamp, source, link, comment]));
    this.scrollToBottom();
};

PocsagMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

PocsagMessagePanel.prototype = Object.create(MessagePanel.prototype);

PocsagMessagePanel.prototype.modes = ['Pocsag'];

PocsagMessagePanel.prototype.columns = [
    { title: 'Address', name: 'address' },
    { title: 'Message', name: 'message' }
];

PocsagMessagePanel.prototype.pushMessage = function(msg) {
    this.addRow(this.makeCells([msg.address, msg.message]));
    this.scrollToBottom();
};

PageMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

PageMessagePanel.prototype = Object.create(MessagePanel.prototype);

PageMessagePanel.prototype.modes = ['FLEX', 'POCSAG'];

PageMessagePanel.prototype.columns = [
    { title: 'CapCode', name: 'address' },
    { title: 'Mode', name: 'mode' },
    { title: 'Time', name: 'timestamp', style: 'text-align:right;' }
];

PageMessagePanel.prototype.pushMessage = function(msg) {
    // Get channel from the message (FLEX only)
    var channel = msg.hasOwnProperty('channel')? '/' + msg.channel : '';

    // Append message header (address, time, etc)
    this.addHead([msg.address, msg.mode + msg.baud + channel, Utils.HHMMSS(msg.timestamp)], msg.color);

    // Append message body (text)
    if (msg.hasOwnProperty('message')) {
        this.addRow(Utils.html`<td class="message" colspan="3">${msg.message}</td>`);
    }

    // Jump list to the last received message
    this.scrollToBottom();
};

HfdlMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

HfdlMessagePanel.prototype = Object.create(MessagePanel.prototype);

HfdlMessagePanel.prototype.modes = ['HFDL', 'VDL2', 'ADSB', 'ACARS', 'UAT'];

HfdlMessagePanel.prototype.columns = [
    { title: 'Time', name: 'timestamp' },
    { title: 'Flight', name: 'flight' },
    { title: 'Aircraft', name: 'aircraft' },
    { title: 'Data', name: 'data', style: 'text-align:left;' }
];

HfdlMessagePanel.prototype.pushMessage = function(msg) {
    // Only linkify ICAO-compliant flight IDs
    var flight =
      !msg.flight? ''
    : !msg.flight.match(/^[A-Z]{3}[0-9]+[A-Z]*$/)? msg.flight
    : Utils.linkifyFlight(msg.flight);

    var aircraft =
      msg.aircraft? Utils.linkifyFlight(msg.aircraft)
    : msg.icao?     Utils.linkifyIcao(msg.icao)
    : '';

    var tstamp =
      msg.msgtime?   Utils.html`<b>${msg.msgtime}</b>`
    : msg.timestamp? Utils.HHMMSS(msg.timestamp)
    : '';

    // Add location, altitude, speed, etc
    var data = '';
    if (msg.lat && msg.lon) {
        data += '@' + msg.lat.toFixed(4) + ',' + msg.lon.toFixed(4);
    }
    if (msg.altitude)    data += ' ⤒' + msg.altitude + 'ft';
    if (msg.vspeed>0)    data += ' ↗' + msg.vspeed + 'ft/m';
    if (msg.vspeed<0)    data += ' ↘' + (-msg.vspeed) + 'ft/m';
    if (msg.speed)       data += ' →' + msg.speed + 'kt';
    if (msg.origin)      data += ' ↰' + msg.origin;
    if (msg.destination) data += ' ↳' + msg.destination;

    // If no location data in the message, use message type as data
    if (!data.length && msg.type) data = msg.type;

    // Make data point to the map
    if (data.length && msg.mapid) data = Utils.linkToMap(msg.mapid, data);

    // Add message direction to the aircraft
    //if (aircraft && msg.direction) {
    //    aircraft += (
    //      msg.direction === 'U'? '&#9664;'
    //    : msg.direction === 'D'? '&#9654;'
    //    : '');
    //}

    // Append report
    this.addHead([tstamp, flight, aircraft, data], msg.color);

    // Append messsage if present
    if (msg.message) {
        this.addRow(Utils.html`<td class="message" colspan="4">${msg.message}</td>`);
    }

    // Jump list to the last received message
    this.scrollToBottom();
};

AdsbMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.clearButton.css('display', 'none');
}

AdsbMessagePanel.prototype = Object.create(MessagePanel.prototype);

AdsbMessagePanel.prototype.modes = ['ADSB-LIST'];

AdsbMessagePanel.prototype.columns = [
    { title: 'Flight', name: 'flight' },
    { title: 'Aircraft', name: 'aircraft' },
    { title: 'Squawk', name: 'squawk' },
    { title: 'Dist', name: 'distance' },
    { title: 'Alt\u00a0(ft)', name: 'altitude' },
    { title: 'Speed\u00a0(kt)', name: 'speed' },
    { title: 'Signal', name: 'rssi' }
];

AdsbMessagePanel.prototype.pushMessage = function(msg) {
    // Must have list of aircraft
    if (!msg.aircraft) return;

    // Create new table body
    var body = msg.aircraft.map(entry => {
        // Signal strength
        var rssi = entry.rssi? entry.rssi + '\u00a0dB' : '';

        // Flight identificators
        var flight =
          entry.flight? Utils.linkifyFlight(entry.flight)
        : '';
        var aircraft =
          entry.aircraft? Utils.linkifyFlight(entry.aircraft)
        : entry.icao?     Utils.linkifyIcao(entry.icao)
        : '';

        // Add country flag
        var flag = entry.ccode && Lookup.ccode2flag(entry.ccode);
        if (flag) aircraft = Utils.html`${new Html(flag)}&nbsp;${aircraft}`;

        // Altitude and climb / descent
        var alt  = entry.altitude? '' + entry.altitude : '';
        if (entry.vspeed) {
            var vspeed = entry.vspeed;
            vspeed = vspeed>0? vspeed + '↑' : (-vspeed) + '↓';
            alt    = vspeed + '\u00a0'.repeat(6 - alt.length) + alt;
        }

        // Speed and direction
        var speed = entry.speed? '' + entry.speed : '';
        if (entry.course) {
            var dir = Utils.degToCompass(entry.course);
            speed = dir + '\u00a0'.repeat(5 - speed.length) + speed;
        }

        // Replace squawk with emergency status, if present
        var squawk = entry.squawk? entry.squawk : '';
        if (entry.emergency && (entry.emergency!=='NONE')) {
            squawk = Utils.html`<div style="color:white;background-color:red;"><b>&nbsp;${entry.emergency}&nbsp;</b></div>`;
        }

        // Compute distance to the receiver
        var distance = '';
        var receiver_pos = Utils.getReceiverPos();
        if (receiver_pos && entry.lat && entry.lon) {
            var id = entry.icao?     entry.icao
                   : entry.aircraft? entry.aircraft
                   : entry.flight?   entry.flight
                   : null;

            distance = Utils.distanceKm(entry, receiver_pos) + '\u00a0km';
            if (id) distance = Utils.linkToMap(id, distance);
        }

        return '<tr>' + this.makeCells([flight, aircraft, squawk, distance, alt, speed, rssi]) + '</tr>';
    });

    // Assign new table body
    $(this.el).find('tbody').html(body.join(''));
};

DscMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

DscMessagePanel.prototype = Object.create(MessagePanel.prototype);

DscMessagePanel.prototype.modes = ['DSC'];

DscMessagePanel.prototype.columns = [
    { title: 'UTC', name: 'timestamp' },
    { title: 'From', name: 'src' },
    { title: 'To', name: 'dst' },
    { title: 'Data', name: 'data', style: 'text-align:left;' }
];

DscMessagePanel.prototype.pushMessage = function(msg) {
    var src    = msg.src? Utils.linkifyVessel(msg.src) : '';
    var dst    = msg.dst? Utils.linkifyVessel(msg.dst) : '';
    var data   = (
      (msg.category? ' ' + msg.category : '')
    + (msg.format?   ' ' + msg.format : '')
    + (msg.eos?      ' ' + msg.eos : '')
    + (!msg.ecc && !msg.data? ' ?' : '')
    ).trim().toUpperCase();

    // Format timestamp
    var timestamp =
      msg.time?      Utils.html`<b>${msg.time}</b>`
    : msg.timestamp? Utils.HHMMSS(msg.timestamp)
    : '';

    // Format debugging data
    var symbols = Utils.htmlEscape(msg.data).replace(
        /(.*)\|(.*)/, ' $1<span style="opacity:0.5;"> | $2 &hellip;</span>'
    );

    // Combine remaining attributes into a message
    var message = (
      (msg.distress? Utils.html` ${msg.distress}` : '')
    + (msg.id?     Utils.html` SHIP ${Utils.linkifyVessel(msg.id)}` : '')
    + (msg.loc?    Utils.html` AT ${msg.loc}` : '')
    + (msg.num?    Utils.html` DIAL ${msg.num}` : '')
    + (msg.rxfreq? Utils.html` RX ${Utils.printFreq(msg.rxfreq)}` : '')
    + (msg.txfreq? Utils.html` TX ${Utils.printFreq(msg.txfreq)}` : '')
    + symbols
    ).trim();

    // Append report
    this.addHead([timestamp, src, dst, data], msg.color);

    // Append messsage if present
    if (message) {
        this.addRow('<td class="message" colspan="4">' + message + '</td>');
    }

    // Jump list to the last received message
    this.scrollToBottom();
};

IsmMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
    // These are basic message attributes
    this.basicInfo = ['mode', 'id', 'model', 'timestamp', 'freq', 'color'];
}

IsmMessagePanel.prototype = Object.create(MessagePanel.prototype);

IsmMessagePanel.prototype.modes = ['ISM', 'WMBUS'];

IsmMessagePanel.prototype.columns = [
    { title: 'ID', name: 'address' },
    { title: 'Device', name: 'device' },
    { title: 'Time', name: 'timestamp', style: 'text-align:right;', span: 2 }
];

IsmMessagePanel.prototype.pushMessage = function(msg) {
    // Get basic information
    var address = msg.id || '???';
    var device  = msg.model || '';
    var tstamp  = msg.timestamp? Utils.HHMMSS(msg.timestamp) : '';

    // Append message header (address, time, etc)
    this.addHead([address, device, tstamp], msg.color);

    // Append attributes in pairs, skip basic information
    var last = null;
    for (var key in msg) {
        if (this.basicInfo.indexOf(key) < 0) {
            var cell = Utils.html`<td class="attr" colspan="2">${this.makeAttr(key, msg[key])}</td>`;
            if (!last) {
                last = cell;
            } else {
                this.addRow(last + cell);
                last = null;
            }
        }
    }

    // Last row
    if (last) this.addRow(last + '<td class="attr"/>');

    // Jump list to the last received message
    this.scrollToBottom();
};

// Panel showing pictures as they are being received.
ImageMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

ImageMessagePanel.prototype = Object.create(MessagePanel.prototype);

// Append a new canvas for a picture.
ImageMessagePanel.prototype.addImage = function(msg, mode) {
    var f = msg.frequency>0? ' at ' + Math.floor(msg.frequency/1000) + 'kHz' : '';
    var $row = this.addRow(this.makeCells([
        Utils.html`<div>${msg.timestamp} ${msg.width}x${msg.height} ${mode}${f}</div><div><canvas class="frame" id="${
            msg.filename}" width="${msg.width}" height="${msg.height}"></canvas></div>`
    ]));
    var $canvas = $row.find('canvas');
    $canvas.parent().on('click', function() { Utils.saveCanvas(msg.filename); });
    this.scrollToBottom();
    // Save canvas context for future use
    this.ctx = $canvas[0].getContext("2d");
};

// Draw a line of pixels, either grayscale or BMP BGR.
ImageMessagePanel.prototype.drawLine = function(msg, pixels, depth) {
    var img = this.ctx.createImageData(msg.width, 1);
    // Convert to HTML RGBA pixels
    for (var x = 0; x < msg.width; x++) {
        for (var c = 0; c < 3; c++) {
            img.data[x*4 + c] = pixels.charCodeAt(depth==8? x : x*3 + 2 - c);
        }
        img.data[x*4 + 3] = 0xFF;
    }
    // Render scanline
    this.ctx.putImageData(img, 0, msg.line);
};

SstvMessagePanel = function(el) {
    ImageMessagePanel.call(this, el);
}

SstvMessagePanel.prototype = Object.create(ImageMessagePanel.prototype);

SstvMessagePanel.prototype.modes = ['SSTV'];

SstvMessagePanel.prototype.columns = [{ title: 'TV', name: 'message' }];

SstvMessagePanel.prototype.pushMessage = function(msg) {
    // See service log for debug messages
    if(msg.hasOwnProperty('message')) return;

    if(msg.width>0 && msg.height>0 && !msg.hasOwnProperty('line')) {
        this.addImage(msg, msg.sstvMode);
    }
    else if(msg.width>0 && msg.height>0 && msg.line>=0 && msg.hasOwnProperty('pixels')) {
        this.drawLine(msg, atob(msg.pixels), 24);
    }
};

FaxMessagePanel = function(el) {
    ImageMessagePanel.call(this, el);
}

FaxMessagePanel.prototype = Object.create(ImageMessagePanel.prototype);

FaxMessagePanel.prototype.modes = ['Fax'];

FaxMessagePanel.prototype.columns = [{ title: 'Fax', name: 'message' }];

FaxMessagePanel.prototype.pushMessage = function(msg) {
    // See service log for debug messages
    if(msg.hasOwnProperty('message')) return;

    if(msg.width>0 && msg.height>0 && !msg.hasOwnProperty('line')) {
        this.addImage(msg, msg.faxMode);
    }
    else if(msg.width>0 && msg.height>0 && msg.line>=0 && msg.ended) {
        const canvas  = this.ctx.canvas;
        const image   = this.ctx.getImageData(0, 0, canvas.width, canvas.height);
        canvas.height = msg.line;
        this.ctx.putImageData(image, 0, 0);
    }
    else if(msg.width>0 && msg.height>0 && msg.line>=0 && msg.hasOwnProperty('pixels')) {
        var pixels = atob(msg.pixels);

        // Unpack RLE-compressed line of pixels
        if(msg.rle) {
            var rle = pixels;
            pixels = '';
            for(var x=0 ; x<rle.length ; ) {
                var c = rle.charCodeAt(x);
                if(c<128) {
                    pixels += rle.slice(x+1, x+c+2);
                    x += c + 2;
                } else {
                    pixels += rle.slice(x+1, x+2).repeat(c-128+2)
                    x += 2;
                }
            }
        }

        this.drawLine(msg, pixels, msg.depth);
    }
};

SkimmerMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.texts = [];
    $(el).find('table').attr('width', '100%');

    // CLEAR button clears underlying texts storage
    var me = this;
    this.clearButton.on('click', function() { me.texts = []; });
}

SkimmerMessagePanel.prototype = Object.create(MessagePanel.prototype);

SkimmerMessagePanel.prototype.modes = ['CW', 'RTTY'];

SkimmerMessagePanel.prototype.columns = [
    { title: 'Freq', name: 'freq' },
    { title: 'Text', name: 'text' }
];

SkimmerMessagePanel.prototype.renderLine = function(data) {
    return(
        '<td class="freq">' +
            '<span class="db" style="width:0%;">&nbsp;</span>' +
            '<span>&nbsp;</span>' +
        '</td>' +
        '<td class="text">&nbsp;</td>'
    );
};

SkimmerMessagePanel.prototype.pushMessage = function(msg) {
    // Must have some text
    if (!msg.text) return;

    // Clear cache if requested
//    if (msg.changed) this.texts = [];

    // Current time and SnR
    var now = Date.now();
    var snr = msg.db || 0;

    // Skimmer table body
    var body = $(this.el).find('tbody')[0];

    // No need to recolor yet
    var needRecolor = this.texts.length;

    // Modify or add a new entry
    var j = this.texts.findIndex(function(x) { return x.freq >= msg.freq });
    if (j < 0) {
        // Append a new entry
        if (msg.text.trim().length > 0) {
            this.texts.push({ freq: msg.freq, text: msg.text, db: snr, ts: now });
            j = this.texts.length - 1;
            body.insertRow(j).innerHTML = this.renderLine(this.texts[j]);
            needRecolor = j;
        } else {
            return;
        }
    } else if (this.texts[j].freq == msg.freq) {
        // Update existing entry
        this.texts[j].text = (this.texts[j].text + msg.text).slice(-64);
        this.texts[j].db   = snr;
        this.texts[j].ts   = now;
    } else {
        // Insert a new entry
        if (msg.text.trim().length > 0) {
            this.texts.splice(j, 0, { freq: msg.freq, text: msg.text, db: snr, ts: now });
            body.insertRow(j).innerHTML = this.renderLine(this.texts[j]);
            needRecolor = j;
        } else {
            return;
        }
    }

    // Update row contents
    var f = Math.floor(this.texts[j].freq / 100.0) / 10.0;
    var d = Math.floor(Math.max(0, Math.min(100, 100.0 * this.texts[j].db / 30.0)));
    body.rows[j].cells[0].children[0].style.width = '' + d + '%';
    body.rows[j].cells[0].children[1].innerText = f.toFixed(1);
    body.rows[j].cells[1].innerText = this.texts[j].text;

    // Remove stale rows, recolor as needed
    for (var j = 0 ; j < this.texts.length ; j++) {
        // Limit the lifetime of entries depending on their length
        var cutoff = 5000 * this.texts[j].text.length;
        if (now - this.texts[j].ts >= cutoff) {
            body.deleteRow(j);
            needRecolor = j;
            this.texts.splice(j--, 1);
        } else if (j >= needRecolor) {
            body.rows[j].style = 'color:black;background-color:' + (j&1? '#E0FFE0':'#FFFFFF') + ';';
        }
    }
};

MeshtasticMessagePanel = function(el) {
    MessagePanel.call(this, el);
    this.initClearTimer();
}

MeshtasticMessagePanel.prototype = Object.create(MessagePanel.prototype);

MeshtasticMessagePanel.prototype.modes = ['Meshtastic'];

MeshtasticMessagePanel.prototype.columns = [
    { title: 'Time', name: 'timestamp' },
    { title: 'From', name: 'src' },
    { title: 'To', name: 'dst' },
    { title: 'Data', name: 'data', style: 'text-align:left;' }
];

MeshtasticMessagePanel.prototype.makeAddr = function(addr) {
  return '!' + ('0000000' + addr.toString(16)).slice(-8);
};

MeshtasticMessagePanel.prototype.formatAttr = function(data, key, prefix = '') {
    var v = data[key];

    // If value is a dictionary, iterate over its contents
    if ((typeof(v) === 'object') && (Object.getPrototypeOf(v) === Object.prototype)) {
        var result = '';
        // prefix += key + '.';
        for (var key in v) {
            result += this.formatAttr(v, key, prefix);
        }
        return(result);
    }

    // Perform conversions
    switch (key) {
    case 'time':
    case 'timestamp':
        v = (new Date(v * 1000)).toUTCString();
        break;
    case 'latitude_i':
    case 'longitude_i':
        v = v / 10000000.0;
        break;
    case 'voltage':
    case 'ch1_voltage':
    case 'ch2_voltage':
        v = v.toFixed(2) + ' V';
        break;
    case 'ch1_current':
    case 'ch2_current':
        v = v.toFixed(3) + ' A';
        break;
    case 'battery_level':
    case 'channel_utilization':
    case 'air_util_tx':
    case 'relative_humidity':
        v = v.toFixed(0) + ' %';
        break;
    case 'temperature':
        v = v.toFixed(1) + ' °C';
        break;
    case 'barometric_pressure':
        v = v.toFixed(1) + ' hPa';
        break;
    case 'macaddr':
        v = atob(v).split('').map(function(c) {
            return ('0' + c.charCodeAt(0).toString(16)).slice(-2);
        }).join('').toUpperCase();
        break;
    }

    // Output regular values as they are
    return Utils.html`<tr><td colspan="4">${this.makeAttr(prefix + key, v)}</td></tr>`;
};

MeshtasticMessagePanel.prototype.pushMessage = function(msg) {
    var tstamp = msg.timestamp? Utils.HHMMSS(msg.timestamp) : '';
    var text   = msg.type || msg.longName || msg.comment || '';
    var id     = this.makeAddr(msg.src);
    var src    = Utils.linkToMap(id, msg.nickName || id);
    var dst    = msg.dst == 0xFFFFFFFF? 'ALL'
               : msg.dstNickName || this.makeAddr(msg.dst);

    // Append report
    this.addHead([tstamp, src, dst, text], msg.color);

    // Append message
    if (msg.message) {
        this.addRow(Utils.html`<td colspan="4">${msg.message}</td>`);
    }

    // Append data
    if (msg.data) {
        for (var key in msg.data) {
            $(this.el).find('tbody').append(String(this.formatAttr(msg.data, key)));
        }
    }

    // Jump list to the last received message
    this.scrollToBottom();
};

// Create $.fn.wsjtMessagePanel() and others, to get the panel of an element.
Object.entries({
    wsjt: WsjtMessagePanel,
    packet: PacketMessagePanel,
    pocsag: PocsagMessagePanel,
    page: PageMessagePanel,
    hfdl: HfdlMessagePanel,
    adsb: AdsbMessagePanel,
    dsc: DscMessagePanel,
    ism: IsmMessagePanel,
    sstv: SstvMessagePanel,
    fax: FaxMessagePanel,
    skimmer: SkimmerMessagePanel,
    meshtastic: MeshtasticMessagePanel
}).forEach(function([name, constructor]) {
    $.fn[name + 'MessagePanel'] = function() {
        if (!this.data('panel')) {
            this.data('panel', new constructor(this));
        }
        return this.data('panel');
    };
});
