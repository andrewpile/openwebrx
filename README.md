# OpenWebRX+, redesigned

A fork of [OpenWebRX+](https://github.com/luarvique/openwebrx), the web receiver for software defined radios. It has a new
interface that works on phones, records and transcribes the conversations it hears, and shows who was heard on a map.

![Walkthrough of the receiver, menu, recordings, maps, pictures and themes](docs/images/walkthrough.gif)

It is based on OpenWebRX+ 1.2.135, and supports the same hardware, modes and decoders. The signals, call signs and
conversations in these pictures are made up.

## Features

- **Receiver page** with the waterfall in the whole window, and a small tag next to the tuned signal
- **Sharper waterfall**, drawn at the full resolution of the screen, also when zoomed in
- **60 fps spectrum** with the peaks of the past minute fading out behind it
- **One menu** that searches bands, modes, stations, pages and commands
- **Phone and tablet layout** with a tuning dial, swiping and pinching
- **31 themes** for controls and waterfall alike, 17 dark and 14 light
- **Recordings** of the conversations on the tuned band, searchable, and transcribed on your own machine by NVIDIA's
  Parakeet speech model
- **Maps** of voices, digital modes and places, built in and working offline
- **SSTV pictures** on a page of their own, without the ones that are just noise, and with the call signs read from them

### Receiver

The same signals in OpenWebRX+ and in this fork:

| OpenWebRX+ | This fork |
|---|---|
| ![Receiver page of OpenWebRX+](docs/images/receiver-before.webp) | ![Receiver page of this fork](docs/images/receiver-after.webp) |

- Click a signal to tune, and the tag next to it opens with the mode, step, noise reduction and recorder.
- Drag the edges of the passband in the spectrum. The dashed line is the squelch: drag it, or click it to set it by itself.
- The frequency scale shows the bands, and the names of stations and digital modes are above their signals.
- *Auto* keeps the squelch just above the noise, and *Scan* goes to the conversations that the receiver has noticed.
- Only one tab plays at a time, and sound works on iPhones and in Safari.

Press <kbd>/</kbd> or the menu button to go anywhere, by name or by frequency:

![Menu](docs/images/menu.webp)

### Waterfall and spectrum

- The waterfall has a column for each pixel of the screen, as far as the FFT size allows, and gets redrawn in more detail
  when you zoom in. High density screens also get two lines per pixel of the page, so the picture is finer and shows twice
  as much history.
- Changing the theme recolors what is already on the screen.
- The spectrum moves at the refresh rate of the screen, 60 frames per second on most. It glides between the levels that
  the receiver sends: up at once, so that short signals show, and down slowly.
- Peaks of the past minute stay behind the line and fade out, so you can see where something was a moment ago.
- The scale, band plan and spectrum are sharp on high density screens too.

For more detail, raise *FFT size* and *FFT speed* in the general settings. The defaults are 4096 bins and 9 lines per
second; 8192 and 18 are finer and smoother, and take more CPU and bandwidth.

### Phones

| Receiver | Recordings | Map |
|---|---|---|
| ![Receiver on a phone](docs/images/phone-receiver.webp) | ![Recordings on a phone](docs/images/phone-recordings.webp) | ![Map on a phone](docs/images/phone-map.webp) |

Turn the dial or swipe the waterfall to tune, pinch to zoom, and move two fingers to look around without tuning. The map,
files and settings pages fit on phones too.

### Themes

Choose one in the menu under *Colors*. It applies to the receiver, recordings, maps and pictures. Spectrum is the default.

Spectrum, Aurora, Sunset and Reef have several colors: one for the tuned signal, one for bands, buttons and levels, and one
for station names and past peaks. The line of the spectrum changes color with the strength of the signal.

| | |
|---|---|
| <img src="docs/images/theme-spectrum.webp" width="400" alt="Spectrum theme"><br>Spectrum | <img src="docs/images/theme-aurora.webp" width="400" alt="Aurora theme"><br>Aurora |
| <img src="docs/images/theme-sunset.webp" width="400" alt="Sunset theme"><br>Sunset | <img src="docs/images/theme-reef.webp" width="400" alt="Reef theme"><br>Reef |
| <img src="docs/images/theme-phosphor.webp" width="400" alt="Phosphor theme"><br>Phosphor | <img src="docs/images/theme-amber.webp" width="400" alt="Amber theme"><br>Amber |
| <img src="docs/images/theme-ice.webp" width="400" alt="Ice theme"><br>Ice | <img src="docs/images/theme-violet.webp" width="400" alt="Violet theme"><br>Violet |
| <img src="docs/images/theme-night.webp" width="400" alt="Red night theme"><br>Red night | <img src="docs/images/theme-mono.webp" width="400" alt="Mono theme"><br>Mono |
| <img src="docs/images/theme-daylight.webp" width="400" alt="Daylight theme"><br>Daylight |  |

These twenty use the colors of [20 gradient palettes](https://www.threads.com/@griffinwooldridge1/post/DhikH9BDqtC) by Griffin
Wooldridge. The gradient colors the waterfall, from the weakest signal to the strongest one.

|  |  |
| --- | --- |
| <img src="docs/images/theme-irisember.webp" width="400" alt="Iris Ember theme"><br>Iris Ember | <img src="docs/images/theme-ultraviolet.webp" width="400" alt="Ultraviolet theme"><br>Ultraviolet |
| <img src="docs/images/theme-tangerinesky.webp" width="400" alt="Tangerine Sky theme"><br>Tangerine Sky | <img src="docs/images/theme-emeraldnight.webp" width="400" alt="Emerald Night theme"><br>Emerald Night |
| <img src="docs/images/theme-infrared.webp" width="400" alt="Infrared theme"><br>Infrared | <img src="docs/images/theme-persimmonteal.webp" width="400" alt="Persimmon Teal theme"><br>Persimmon Teal |
| <img src="docs/images/theme-alpinedusk.webp" width="400" alt="Alpine Dusk theme"><br>Alpine Dusk | <img src="docs/images/theme-bloodorange.webp" width="400" alt="Blood Orange theme"><br>Blood Orange |
| <img src="docs/images/theme-limecobalt.webp" width="400" alt="Lime Cobalt theme"><br>Lime Cobalt | <img src="docs/images/theme-glaciermint.webp" width="400" alt="Glacier Mint theme"><br>Glacier Mint |
| <img src="docs/images/theme-blackplum.webp" width="400" alt="Black Plum theme"><br>Black Plum | <img src="docs/images/theme-buttercocoa.webp" width="400" alt="Butter Cocoa theme"><br>Butter Cocoa |
| <img src="docs/images/theme-rosewater.webp" width="400" alt="Rosewater theme"><br>Rosewater | <img src="docs/images/theme-coldplunge.webp" width="400" alt="Cold Plunge theme"><br>Cold Plunge |
| <img src="docs/images/theme-goldenhour.webp" width="400" alt="Golden Hour theme"><br>Golden Hour | <img src="docs/images/theme-olivegrove.webp" width="400" alt="Olive Grove theme"><br>Olive Grove |
| <img src="docs/images/theme-orchidsky.webp" width="400" alt="Orchid Sky theme"><br>Orchid Sky | <img src="docs/images/theme-acidmoss.webp" width="400" alt="Acid Moss theme"><br>Acid Moss |
| <img src="docs/images/theme-washeddenim.webp" width="400" alt="Washed Denim theme"><br>Washed Denim | <img src="docs/images/theme-warmstone.webp" width="400" alt="Warm Stone theme"><br>Warm Stone |

### Recordings

![Recordings with a transcript](docs/images/recordings.webp)

The receiver records the conversations on the tuned band, up to 12 at a time. With *Keep device running at all times* set for the device, it goes on while nobody is listening. Each one gets a transcript that
follows the sound, and the call signs that were said in it. Search for words or call signs, or tune in to what is on the
air now. The page updates by itself as new ones come in, and air traffic has a section of its own.

#### How transcription works

1. The receiver watches the voice parts of the band for speech, and saves each conversation as an MP3 file.
2. The server in [docker/speech](docker/speech) turns it into text with times. It runs
   [Parakeet TDT 0.6B v2](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2) by NVIDIA, reduced to 8 bits, on
   [ONNX Runtime](https://onnxruntime.ai/) through [onnx-asr](https://github.com/istupakov/onnx-asr). One core of an Intel
   N100 is about four times faster than real time, without a graphics card, and it takes 1 to 2 GB of memory. The model
   knows English only, and is less prone than Whisper to make up text when all it gets is noise.
3. The receiver puts call signs together from the spelled letters, allowing for the usual mistakes, and checks US ones
   against the FCC's list of active amateur licenses.

The receiver talks to the server the way OpenAI's API and whisper.cpp do it, so another model can take its place.

### Maps

![Map of digital modes](docs/images/map-digital.webp)

*Voices* shows the stations heard in recordings and pictures, with what they said and how sure the call sign is. *Digital*
shows FT8, WSPR and the like, and *Places* shows repeaters, broadcasters and other web receivers, with a button to tune in.

![Map of voices, with a transcript](docs/images/voices.webp)

### Pictures

![Pictures received over SSTV](docs/images/pictures.webp)

The server in [docker/reader](docker/reader) reads the call signs in them with
[RapidOCR](https://github.com/RapidAI/RapidOCR). It cleans up each picture in several ways and reads them all, as no single
one works for every kind of noise.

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
