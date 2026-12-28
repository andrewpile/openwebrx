//
// Lets one of the open tabs play sound at a time
//

function SoundTurn() {}

SoundTurn.mine = false;
// Tab that took the sound from this one
SoundTurn.taker = null;

// Calls back with true when this tab may play, and with false when it has to stop
SoundTurn.init = function(callback) {
    this.id = Math.random();
    this.callback = callback;
    if (!('BroadcastChannel' in window)) {
        this.mine = true;
        return;
    }
    this.channel = new BroadcastChannel('openwebrx-sound');
    this.channel.onmessage = (e) => {
        if (e.data.type === 'take' && this.mine) {
            this.mine = false;
            this.taker = e.data.id;
            callback(false);
        } else if (e.data.type === 'free' && this.taker === e.data.id) {
            // Goes back to where it came from
            this.take();
            callback(true);
        }
    };
    window.addEventListener('pagehide', () => this.free());
};

SoundTurn.take = function() {
    this.mine = true;
    this.taker = null;
    if (this.channel) this.channel.postMessage({ type: 'take', id: this.id });
};

SoundTurn.free = function() {
    if (!this.mine || !this.channel) return;
    this.mine = false;
    this.channel.postMessage({ type: 'free', id: this.id });
};
