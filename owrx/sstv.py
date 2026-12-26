from owrx.bitmap import BitmapParser
import base64

modeNames = {
    0:  "Robot 12",
    4:  "Robot 24",
    8:  "Robot 36",
    12: "Robot 72",
    32: "Martin 4",
    36: "Martin 3",
    40: "Martin 2",
    44: "Martin 1",
    48: "Scottie 4",
    51: "SC2 30",
    52: "Scottie 3",
    55: "SC2 180",
    56: "Scottie 2",
    59: "SC2 60",
    60: "Scottie 1",
    63: "SC2 120",
    68: "AVT 90",
    76: "Scottie DX",
    93: "PD 50",
    94: "PD 290",
    95: "PD 120",
    96: "PD 180",
    97: "PD 240",
    98: "PD 160",
    99: "PD 90",

    # Unsupported modes
    1:  "Robot BW8R",
    2:  "Robot BW8G",
    3:  "Robot BW8B",
    5:  "Robot BW12R",
    6:  "Robot BW12G",
    7:  "Robot BW12B",
    9:  "Robot BW24R",
    10: "Robot BW24G",
    11: "Robot BW24B",
    13: "Robot BW36R",
    14: "Robot BW36G",
    15: "Robot BW36B",
    41: "Martin HQ1",
    42: "Martin HQ2",
    85: "FAX480",
    90: "FAST FM",
    100: "Proskan J120",
    104: "MSCAN TV-1",
    105: "MSCAN TV-2",
    113: "Pasokon P3",
    114: "Pasokon P5",
    115: "Pasokon P7",
}


class SstvParser(BitmapParser):
    def __init__(self, service: bool = False):
        super().__init__("SSTV", service)

    def finishFrame(self):
        self.closeImage(self.line, self.height, self.height // 2)

    def parseData(self):
        # No result yet
        out = None

        # Parse bitmap file data (scanlines)
        if self.width>0:
            w = self.width * 3
            if len(self.data)>=w:
                # Advance scanline
                self.line = self.line + 1
                # If running as a service...
                if self.service:
                    # Write a scanline into open image file
                    self.writeFile(self.data[0:w])
                    # Close once the last scanline reached
                    if self.line>=self.height:
                        self.closeImage(self.line, self.height)
                out = self.makeOutput(
                    pixels = base64.b64encode(self.data[0:w]).decode(),
                    line   = self.line-1,
                    width  = self.width,
                    height = self.height
                )
                # If we reached the end of frame, finish scan
                if self.line>=self.height:
                    self.width  = 0
                    self.height = 0
                    self.line   = 0
                # Remove parsed data
                del self.data[0:w]

        else:
            # Search for the leading 'BM' or ' ['
            w = self.data.find(b'BM')
            d = self.data.find(b' [')
            # If not found...
            if w<0 and d<0:
                # Skip all but last character (may have 'B')
                del self.data[0:len(self.data)-1]
            elif w<0 or (d>=0 and d<w):
                # Skip everything until ' ['
                del self.data[0:d]
                out = self.parseMessage(len(self.data))
            else:
                # Skip everything until 'BM'
                del self.data[0:w]
                # If got the entire header...
                if len(self.data)>=54:
                    self.parseSize()
                    # SSTV mode is passed via reserved area at offset 6
                    mode = self.data[6]
                    modeName = modeNames.get(mode, "Unknown Mode %d" % mode)
                    out = self.startFrame(54, modeName, sstvMode=modeName)

        # Return parsed result or None if no result yet
        return out
