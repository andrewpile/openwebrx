# OpenWebRX+, redesigned

A fork of [OpenWebRX+](https://github.com/luarvique/openwebrx), the web receiver for software defined radios. It has a new
interface that works on phones, records and transcribes the conversations it hears, and shows who was heard on a map.

![Walkthrough of the receiver, menu, recordings, maps, pictures and themes](docs/images/walkthrough.gif)

It is based on OpenWebRX+ 1.2.135, and supports the same hardware, modes and decoders. The signals, call signs and
conversations in these pictures are made up.

## What is different

| | OpenWebRX+ | This fork |
|---|---|---|
| **Receiver page** | Header, receiver panel and status bars on top of the waterfall | Waterfall in the whole window, with a small tag next to the tuned signal |
| **Spectrum** | Can be switched on | Always there, with the peaks of the past minute fading out behind it |
| **Finding things** | Icons, lists and panel sections | One menu that searches bands, modes, stations, pages and commands |
| **Phones and tablets** | The desktop layout | A layout of its own, with a tuning dial, swiping and pinching |
| **Colors** | Waterfall themes and panel opacity | Seven themes for controls and waterfall alike |
| **Voice** | Recorded by hand | Conversations on the tuned band are recorded, transcribed and searchable |
| **Maps** | Google Maps or OpenStreetMap | Built in and works offline, with views for voices, digital modes and places |
| **SSTV pictures** | Among all the other files | On a page of their own without the ones that are just noise, with the call signs read from them |

### Receiver

The same signals at the same time, in OpenWebRX+ and in this fork:

| OpenWebRX+ | This fork |
|---|---|
| ![Receiver page of OpenWebRX+](docs/images/receiver-before.webp) | ![Receiver page of this fork](docs/images/receiver-after.webp) |

- Click a signal to tune, and the tag next to it opens with the mode, step, noise reduction and recorder.
- Drag the edges of the passband in the spectrum. The dashed line is the squelch: drag it, or click it to set it by itself.
- The frequency scale shows the bands, and the names of stations and digital modes are above their signals.
- Only one tab plays at a time, and sound works on iPhones.

Press <kbd>/</kbd> or the menu button to go anywhere, by name or by frequency:

![Menu](docs/images/menu.webp)

### Phones

| OpenWebRX+ | This fork | Recordings | Map |
|---|---|---|---|
| ![OpenWebRX+ on a phone](docs/images/phone-before.webp) | ![Receiver on a phone](docs/images/phone-after.webp) | ![Recordings on a phone](docs/images/phone-recordings.webp) | ![Map on a phone](docs/images/phone-map.webp) |

Turn the dial or swipe the waterfall to tune, pinch to zoom, and move two fingers to look around without tuning. The map,
files and settings pages fit on phones too.

### Themes

Choose one in the menu under *Colors*. It applies to the receiver, recordings, maps and pictures.

| | |
|---|---|
| <img src="docs/images/theme-phosphor.webp" width="400" alt="Phosphor theme"><br>Phosphor | <img src="docs/images/theme-amber.webp" width="400" alt="Amber theme"><br>Amber |
| <img src="docs/images/theme-ice.webp" width="400" alt="Ice theme"><br>Ice | <img src="docs/images/theme-violet.webp" width="400" alt="Violet theme"><br>Violet |
| <img src="docs/images/theme-night.webp" width="400" alt="Red night theme"><br>Red night | <img src="docs/images/theme-mono.webp" width="400" alt="Mono theme"><br>Mono |
| <img src="docs/images/theme-daylight.webp" width="400" alt="Daylight theme"><br>Daylight |  |

### Recordings

![Recordings with a transcript](docs/images/recordings.webp)

The receiver records the conversations on the tuned band, up to 12 at a time. With *Keep device running at all times* set for the device, it goes on while nobody is listening. Each one gets a transcript that
follows the sound, and the call signs that were said in it. Search for words or call signs, or tune in to what is on the
air now. Air traffic has a section of its own.

### Maps

| OpenWebRX+ | This fork |
|---|---|
| ![Map of OpenWebRX+](docs/images/map-before.webp) | ![Map of digital modes in this fork](docs/images/map-after.webp) |

*Voices* shows the stations heard in recordings and pictures, with what they said and how sure the call sign is. *Digital*
shows FT8, WSPR and the like, and *Places* shows repeaters, broadcasters and other web receivers, with a button to tune in.

![Map of voices, with a transcript](docs/images/voices.webp)

### Pictures

![Pictures received over SSTV](docs/images/pictures.webp)

## Setup

There are no packages for this fork. The simplest way to run it is to put its files into the Docker image of the same
OpenWebRX+ version:

```bash
git clone https://github.com/andrewpile/openwebrx.git
cd openwebrx
docker run -d --name openwebrx -p 8073:8073 --device /dev/bus/usb \
  -v openwebrx-settings:/var/lib/openwebrx \
  -v "$PWD/htdocs:/usr/lib/python3/dist-packages/htdocs:ro" \
  -v "$PWD/owrx:/usr/lib/python3/dist-packages/owrx:ro" \
  slechev/openwebrxplus:1.2.135
```

Then open port 8073 in a browser. The OpenWebRX+ [documentation](https://fms.komkon.org/OWRX/) covers users, devices and
bands.

These are off until you turn them on in the settings:

| Feature | Setting | Needs |
|---|---|---|
| Recordings | Decoding, *Record voice conversations on the current band* | Disk space, 14 MB for an hour of conversation |
| Transcripts and call signs | Decoding, *Transcription server* | The server in [docker/speech](docker/speech), or another one with the same API |
| Call signs in pictures | Decoding, *Text reading server* | The server in [docker/reader](docker/reader) |
| Built in map | General, *Map type* | |

Both servers run without a graphics card, and nothing gets sent to the cloud:

```bash
docker build -t openwebrx-speech docker/speech
docker run -d --name openwebrx-speech -p 8080:8080 openwebrx-speech
```

```bash
docker build -t openwebrx-reader docker/reader
docker run -d --name openwebrx-reader -p 8081:8080 openwebrx-reader
```

In the settings, their addresses are `http://<your server>:8080/v1/audio/transcriptions` and `http://<your server>:8081`.

## What comes from OpenWebRX+

[OpenWebRX+](https://github.com/luarvique/openwebrx) by Marat Fayzullin adds these to the original:

* AIS, SSTV, FAX, FLEX, POCSAG, HFDL, VDL2, ADSB, ACARS, ISM, RDS, SAM, SITOR-B, RTTY, and CW decoders.
* DTMF, EEA, EIA, CCIR, and several ZVEY SELCALL decoders.
* Background SSTV and FAX decoding with received images browser.
* Built-in chat between receiver users.
* Built-in recorder for received audio.
* Built-in scanner over bookmarks.
* Ability for the admin to see user connections and ban abusive users.
* Adjustable noise filtering based on spectral subtraction.
* Adjustable tuning step.
* Automatically created bookmarks for shortwave broadcasts.
* Automatically created bookmarks for nearby HAM repeaters.
* Waterfall panning and zooming on touchscreen based devices.
* Bandpass control with the scroll wheel.
* Improved tuning in CW mode.
* More reliable SDRPlay devices operation.
* Map shows other public web SDRs from all around the world.
* Map shows shortwave broadcasters from all around the world.
* Map shows aircraft positions received over ADSB, VDL2, HFDL.
* Map shows nearby HAM repeaters.
* Better map information, with distances, APRS paths, weather, etc.
* Support for configurable session timeout, with a policy page.
* HTTPS protocol support (requires certificate).
* Foldable receiver panel with configurable opacity.
* Spectrum display.

## What comes from OpenWebRX

[OpenWebRX](https://github.com/jketterl/openwebrx) by András Retzler and Jakob Ketterl is where it all started.
It has these features:

- [csdr](https://github.com/jketterl/csdr) based demodulators (AM/FM/SSB/CW/BPSK31/BPSK63)
- filter passband can be set from GUI
- it extensively uses HTML5 features like WebSocket, Web Audio API, and Canvas
- it works in Google Chrome, Chromium and Mozilla Firefox
- supports a wide range of [SDR hardware](https://github.com/jketterl/openwebrx/wiki/Supported-Hardware#sdr-devices)
- Multiple SDR devices can be used simultaneously
- [digiham](https://github.com/jketterl/digiham) based demodularors (DMR, YSF, Pocsag, D-Star, NXDN)
- [wsjt-x](https://wsjt.sourceforge.io/) based demodulators (FT8, FT4, WSPR, JT65, JT9, FST4,
  FST4W)
- [direwolf](https://github.com/wb2osz/direwolf) based demodulation of APRS packets
- [JS8Call](http://js8call.com/) support
- [DRM](https://github.com/jketterl/openwebrx/wiki/DRM-demodulator-notes) support
- [FreeDV](https://github.com/jketterl/openwebrx/wiki/FreeDV-demodulator-notes) support
- M17 support based on [m17-cxx-demod](https://github.com/mobilinkd/m17-cxx-demod)

## Community

For the radio side of things, there is the OpenWebRX+ [Telegram channel](https://t.me/openwebrx) and
[chat](https://t.me/openwebrx_chat), and the OpenWebRX [group](https://groups.io/g/openwebrx) and
[Discord server](https://discord.gg/gnE9hPz).

## Licensing

OpenWebRX is available under Affero GPL v3 license
([summary](https://tldrlegal.com/license/gnu-affero-general-public-license-v3-(agpl-3.0))).

OpenWebRX is also available under a commercial license on request. Please contact me at the address
*&lt;randras@sdr.hu&gt;* for licensing options.
