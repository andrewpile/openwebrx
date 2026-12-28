from owrx.bitmap import BitmapParser
from owrx.config import Config
import base64


class FaxParser(BitmapParser):
    def __init__(self, service: bool = False):
        self.depth = 0
        super().__init__("Fax", service, maxBytes = 16 * 1024 * 1024)

    def finishFrame(self):
        # Done with the image file
        pm = Config.get()
        self.closeImage(self.line, self.height, pm["fax_min_length"])
        # Done with the scan
        self.width  = 0
        self.height = 0
        self.depth  = 0
        self.line   = 0

    def parseData(self):
        # No result yet
        out = None

        # Pixel size, line width in pixels and bytes
        b = self.depth / 8 if self.depth>8 else 1
        w = self.width
        l = w * b

        # Search for BMP header and comments first, in case
        # previous bitmap terminates early
        ll = min(l, len(self.data)) if l>0 else len(self.data)
        ph = self.data[0:ll].find(b'BM')
        pc = self.data[0:ll].find(b' [')

        #
        # If comment found, and we are not receiving an image...
        #
        if pc>=0 and (ph<0 or pc<ph) and l==0:
            # Skip everything until ' ['
            del self.data[0:pc]
            out = self.parseMessage(ll)

        #
        # If BMP header ('BM ... <IOC> <LPM> ... <40> ...') found...
        #
        elif ph>=0 and ph+14<ll and self.data[ph+14]==40 and (self.data[ph+6]==144 or self.data[ph+6]==72) and (self.data[ph+7]==120 or self.data[ph+7]==60):
            # Skip everything until 'BM'
            del self.data[0:ph]
            # If got the entire header...
            if len(self.data)>=54+4*256:
                self.parseSize()
                self.depth = self.data[28] + (self.data[29]<<8)
                # Find total header size, 256x4 palette follows the header
                headerSize = 54 + (4*256 if self.depth==8 else 0)
                # Fax mode is passed via reserved area at offset 6
                modeName = "IOC-%d %dLPM" % (self.data[6] * 4, self.data[7])
                out = self.startFrame(headerSize, modeName, depth=self.depth, faxMode=modeName)

        #
        # If currently receiving image...
        #
        elif l>0:
            if len(self.data)>=l:
                # Check for trailing lines marked with "END-PAGE!"
                frameEnded = self.data[0:9] == b"END-PAGE!"
                # If running as a service, write a scanline into open image file
                if self.service and not frameEnded:
                    self.writeFile(self.data[0:l])
                out = self.makeOutput(
                    line   = self.line,
                    width  = self.width,
                    height = self.height,
                    depth  = self.depth,
                    rle    = False,
                    ended  = frameEnded,
                    pixels = base64.b64encode(self.data[0:l]).decode()
                )
                # Advance scanline
                if not frameEnded:
                    self.line  = self.line + 1
                    frameEnded = self.line >= self.height
                # If we reached the end of frame, finish scan
                if frameEnded:
                    self.finishFrame()
                # Remove parsed data
                del self.data[0:l]

        #
        # If not receiving anything...
        #
        else:
            # Skip all data, but leave some since we may have 'BM ...'
            l = ph if ph>=0 and ph+14>=len(self.data) else len(self.data)-1
            del self.data[0:l]

        # Return parsed result or None if no result yet
        return out
