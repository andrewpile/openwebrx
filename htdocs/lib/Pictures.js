//
// Pictures on the recordings page: what was received over slow-scan TV
//

function Pictures() {}

Pictures.list = [];
// Also show the ones that are just noise
Pictures.noise = false;
Pictures.current = null;

Pictures.init = function() {
    var me = this;
    this.dialog = $('#picture')[0];

    $('#pictures').on('click', 'li button', function() { me.open(this.value); });
    $('#noise').on('click', function() {
        me.noise = !me.noise;
        me.render();
    });
    $('#picture .previous').on('click', () => this.step(-1));
    $('#picture .next').on('click', () => this.step(1));
    $('#picture .close').on('click', () => this.dialog.close());
    $(this.dialog).on('click', (e) => {
        // The dark part around it
        if (e.target === this.dialog) this.dialog.close();
    }).on('keydown', (e) => {
        if (e.key === 'ArrowLeft') this.step(-1);
        if (e.key === 'ArrowRight') this.step(1);
    });

    window.addEventListener('hashchange', () => this.show());
    setInterval(() => { if (this.isShown() && !document.hidden) this.refresh(); }, 30000);
    this.show();
};

Pictures.isShown = function() {
    return window.location.hash === '#pictures';
};

Pictures.show = function() {
    var on = this.isShown();
    $('body').toggleClass('pictures-view', on);
    if (!on) {
        this.dialog.close();
        return;
    }
    window.scrollTo(0, 0);
    this.refresh();
};

Pictures.refresh = function() {
    return Recordings.fetch('pictures.json').then((data) => {
        this.list = data.pictures;
        this.render();
    }).catch(() => {
        if (!this.list.length) $('#pictures-message').text('Can not reach the receiver.').prop('hidden', false);
    });
};

Pictures.shown = function() {
    return this.noise? this.list : this.list.filter((p) => p.clear);
};

Pictures.describe = function(p) {
    return 'Picture from ' + Recordings.printTime(p.received);
};

Pictures.render = function() {
    var shown = this.shown(), days = [];
    shown.forEach((p) => {
        var name = Recordings.printDay(p.received);
        if (!days.length || days[days.length - 1].name !== name) days.push({ name: name, pictures: [] });
        days[days.length - 1].pictures.push(p);
    });
    Recordings.update('#pictures .days', days.map((d) => $('<section></section>').append(
        $('<h2></h2>').text(d.name),
        $('<ul></ul>').append(d.pictures.map((p) => $('<li></li>').append(
            $('<button type="button"></button>').val(p.name).append(
                $('<img loading="lazy" />').attr({ src: 'files/' + p.name, alt: this.describe(p) }),
                $('<span></span>').append(
                    $('<b></b>').text(Recordings.printTime(p.received)),
                    $('<span></span>').text(
                        p.callsigns && p.callsigns.length? p.callsigns.join(' ') :
                        p.frequency? Recordings.printFreq(p.frequency) : ''
                    )
                )
            )
        )))
    )));

    var hidden = this.list.filter((p) => !p.clear).length;
    $('#noise').prop('hidden', !hidden)
        .text(this.noise? 'Hide the ones that are just noise' : 'Show ' + hidden + ' more that are just noise');
    $('#pictures-message').prop('hidden', shown.length > 0)
        .text('No pictures yet. They show up here when someone sends one over slow-scan TV.');
};

Pictures.open = function(name) {
    var shown = this.shown(), at = shown.findIndex((p) => p.name === name), p = shown[at];
    if (!p) {
        // Asked for on another page
        if (!this.isShown()) this.refresh().then(() => { if (this.shown().some((p) => p.name === name)) this.open(name); });
        return;
    }
    this.current = name;
    $('#picture img').attr({ src: 'files/' + name, alt: this.describe(p) });
    $('#picture .what b').text(p.frequency? Recordings.printFreq(p.frequency) + ' MHz' : 'Slow-scan TV');
    $('#picture .what span').text(
        [(p.callsigns || []).join(' '), Recordings.printDay(p.received) + ', ' + Recordings.printTime(p.received)]
            .filter((x) => x).join(', ')
    );
    $('#picture .save').attr({ href: 'files/' + name, download: name });
    $('#picture .previous').prop('disabled', at === 0);
    $('#picture .next').prop('disabled', at === shown.length - 1);
    if (!this.dialog.open) this.dialog.showModal();
};

Pictures.step = function(by) {
    var shown = this.shown(), p = shown[shown.findIndex((p) => p.name === this.current) + by];
    if (p) this.open(p.name);
};

$(function() { Pictures.init(); });
