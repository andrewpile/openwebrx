from csdr.chain.demodulator import BaseDemodulatorChain, SecondaryDemodulator, ServiceDemodulator
from pycsdr.types import AgcProfile
from importlib import import_module


def _find(path: str):
    # only imported when needed, since some of the modules depend on optional libraries
    module, className = path.split(".")
    return getattr(import_module("csdr.chain." + module), className)


# How to create the demodulator for a listener, given the properties of the receiver
_demodulators = {
    "nfm": ("analog.NFm", lambda p: (p["output_rate"], AgcProfile(p["nfm_agc_profile"]))),
    "wfm": ("analog.WFm", lambda p: (p["hd_output_rate"], p["wfm_deemphasis_tau"], p["wfm_rds_rbds"])),
    "bcfm": ("analog.BCFm", lambda p: (p["hd_output_rate"], p["wfm_deemphasis_tau"], p["wfm_rds_rbds"])),
    "am": ("analog.Am", lambda p: (AgcProfile(p["am_agc_profile"]),)),
    "sam": ("analog.SAm", lambda p: (p["output_rate"], AgcProfile(p["am_agc_profile"]))),
    "usb": ("analog.Ssb", lambda p: (AgcProfile(p["ssb_agc_profile"]),)),
    "lsb": ("analog.Ssb", lambda p: (AgcProfile(p["ssb_agc_profile"]),)),
    "cw": ("analog.Ssb", lambda p: (AgcProfile(p["ssb_agc_profile"]),)),
    "dmr": ("digiham.Dmr", lambda p: (p["digital_voice_codecserver"],)),
    "dstar": ("digiham.Dstar", lambda p: (p["digital_voice_codecserver"],)),
    "ysf": ("digiham.Ysf", lambda p: (p["digital_voice_codecserver"],)),
    "nxdn": ("digiham.Nxdn", lambda p: (p["digital_voice_codecserver"],)),
    "p25": ("digiham.P25", lambda p: (p["digital_voice_codecserver"],)),
    "tetra": ("tetra.Tetra", lambda p: ()),
    "hdr": ("hdradio.HdRadio", lambda p: ()),
    "m17": ("m17.M17", lambda p: ()),
    "drm": ("drm.Drm", lambda p: ()),
    "freedv": ("freedv.FreeDV", lambda p: ()),
    "radel": ("freedv.RADE", lambda p: ()),
    "radeu": ("freedv.RADE", lambda p: ()),
    "dab": ("dablin.Dablin", lambda p: (p["dab_output_rate"],)),
    "empty": ("analog.Empty", lambda p: ()),
    "iq": ("analog.IqStream", lambda p: ()),
}

# The same for background services, given the sample rate
_serviceDemodulators = {
    "nfm": ("analog.NFm", lambda rate: (rate,)),
    "am": ("analog.Am", lambda rate: ()),
    "sam": ("analog.SAm", lambda rate: (rate,)),
    "usb": ("analog.Ssb", lambda rate: ()),
    "lsb": ("analog.Ssb", lambda rate: ()),
    "cw": ("analog.Ssb", lambda rate: ()),
    "empty": ("analog.Empty", lambda rate: ()),
}

# Secondary demodulators, by who may use them
_sharedSecondary = {
    "packet": ("digimodes.PacketDemodulator", {}),
    "ais": ("digimodes.PacketDemodulator", {"ais": True}),
    "sstv": ("digimodes.SstvDemodulator", {}),
    "fax": ("digimodes.FaxDemodulator", {}),
    "navtex": ("digimodes.NavtexDemodulator", {"baudRate": 100, "bandWidth": 170 + 40}),
    "dsc": ("digimodes.DscDemodulator", {"baudRate": 100, "bandWidth": 170 + 40}),
    "page": ("toolbox.PageDemodulator", {}),
    "eas": ("toolbox.EasDemodulator", {}),
    "ism": ("toolbox.IsmDemodulator", {"sampleRate": 250000}),
    # WMBus likes 1.2Msps, which does not work for other ISM
    "wmbus": ("toolbox.IsmDemodulator", {"sampleRate": 1200000}),
    "speech": ("toolbox.AudioTranscriber", {}),
    "cwskimmer": ("toolbox.CwSkimmerDemodulator", {}),
    "rttyskimmer": ("toolbox.RttySkimmerDemodulator", {}),
    "hfdl": ("aircraft.HfdlDemodulator", {}),
    "vdl2": ("aircraft.Vdl2Demodulator", {}),
    "acars": ("aircraft.AcarsDemodulator", {}),
    "adsb": ("aircraft.AdsbDemodulator", {}),
    "uat": ("aircraft.UatDemodulator", {}),
    "lora-wan": ("lora.LoraWanDemodulator", {}),
    "lora-aprs": ("lora.LoraAprsDemodulator", {}),
    "lora-fanet": ("lora.LoraFanetDemodulator", {}),
    "meshtastic": ("lora.MeshtasticDemodulator", {}),
    "meshcore": ("lora.MeshcoreDemodulator", {}),
    "meshcom": ("lora.MeshComDemodulator", {}),
    "sonde-mts01": ("sonde.Mts01Demodulator", {}),
    "sonde-rs41": ("sonde.Rs41Demodulator", {}),
    "sonde-dfm9": ("sonde.Dfm9Demodulator", {}),
    "sonde-dfm17": ("sonde.Dfm17Demodulator", {}),
    "sonde-m10": ("sonde.M10Demodulator", {}),
    "sonde-m20": ("sonde.M20Demodulator", {}),
}

_listenerSecondary = {
    "pocsag": ("digiham.PocsagDemodulator", {}),
    "selcall": ("toolbox.SelCallDemodulator", {}),
    "zvei": ("toolbox.ZveiDemodulator", {}),
    "bpsk31": ("digimodes.PskDemodulator", {"baudRate": 31.25}),
    "bpsk63": ("digimodes.PskDemodulator", {"baudRate": 62.5}),
    "rtty170": ("digimodes.RttyDemodulator", {"baudRate": 45.45, "bandWidth": 170}),
    "rtty450": ("digimodes.RttyDemodulator", {"baudRate": 50, "bandWidth": 450, "invert": True}),
    "rtty85": ("digimodes.RttyDemodulator", {"baudRate": 50, "bandWidth": 85, "invert": True}),
    "mfrtty170": ("digimodes.MFRttyDemodulator", {"targetWidth": 170.0, "baudRate": 45.45, "reverse": False}),
    "mfrtty450": ("digimodes.MFRttyDemodulator", {"targetWidth": 450.0, "baudRate": 50.0, "reverse": True}),
    "sitorb": ("digimodes.SitorBDemodulator", {"baudRate": 100, "bandWidth": 170 + 40}),
    "cwdecoder": ("digimodes.CwDemodulator", {"bandWidth": 75.0}),
}

# These write files no matter who is asking, so they are not for listeners
_serviceSecondary = {
    "audio": ("toolbox.AudioRecorder", {}),
    "meteor-lrpt": ("satellite.MeteorLrptDemodulator", {}),
    "elektro-lrit": ("satellite.ElektroLritDemodulator", {}),
    # NOAA-15 and NOAA-19 satellites have been retired, not operational
    # "noaa-apt-15": ("satellite.NoaaAptDemodulator", {"satellite": 15}),
    # "noaa-apt-19": ("satellite.NoaaAptDemodulator", {"satellite": 19}),
}


def _create(mod: str, demodulators: dict, params) -> BaseDemodulatorChain:
    if mod not in demodulators:
        raise ValueError("unsupported modulation: {}".format(mod))
    path, args = demodulators[mod]
    return _find(path)(*args(params))


def createDemodulator(mod: str, props) -> BaseDemodulatorChain:
    return _create(mod, _demodulators, props)


def createServiceDemodulator(mod: str, sampleRate: int = 48000) -> BaseDemodulatorChain:
    return _create(mod, _serviceDemodulators, sampleRate)


def _createSecondary(mod: str, special: dict, **kwargs) -> SecondaryDemodulator:
    # these make no difference between listeners and services
    if mod in ["ft8", "wspr", "jt65", "jt9", "ft4", "fst4", "fst4w", "q65"]:
        from owrx.wsjt import WsjtParser
        return _find("digimodes.AudioChopperDemodulator")(mod, WsjtParser())
    elif mod == "js8":
        from owrx.js8 import Js8Parser
        return _find("digimodes.AudioChopperDemodulator")(mod, Js8Parser())
    elif mod == "msk144":
        return _find("digimodes.Msk144Demodulator")()

    demodulators = {**_sharedSecondary, **special}
    if mod not in demodulators:
        raise ValueError("unsupported modulation: {}".format(mod))
    path, args = demodulators[mod]
    return _find(path)(**args, **kwargs)


def createSecondaryDemodulator(mod: str) -> SecondaryDemodulator:
    return _createSecondary(mod, _listenerSecondary)


def createSecondaryServiceDemodulator(mod: str) -> ServiceDemodulator:
    return _createSecondary(mod, _serviceSecondary, service=True)
