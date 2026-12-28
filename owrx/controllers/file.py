from owrx.controllers.admin import Authentication
from owrx.controllers.template import WebpageController
from owrx.controllers.assets import AssetsController
from owrx.storage import Storage
from owrx.markup import join, render

import json
import re
import os
import logging

logger = logging.getLogger(__name__)


class FileController(AssetsController):
    def getFilePath(self, file):
        return Storage.getFilePath(file)


class FilesController(WebpageController):
    def __init__(self, handler, request, options):
        self.authentication = Authentication()
        self.user  = self.authentication.getUser(request)
        self.isimg = re.compile(r'.*\.(png|bmp|gif|jpg)$')
        self.issnd = re.compile(r'.*\.(mp3|wav)$')
        super().__init__(handler, request, options)

    def isAuthorized(self):
        return Authentication.isAdmin(self.user)

    def renderFile(self, file):
        if self.isimg.match(file):
            shot, size = "files/" + file, ""
        else:
            shot = "static/gfx/audio-file.png" if self.issnd.match(file) else "static/gfx/text-file.png"
            size = self.renderSize(os.path.getsize(Storage.getFilePath(file)))
        # Admin user gets to delete files
        button = render(
            '<button type="button" class="btn btn-sm btn-danger file-delete" value="{}">delete</button>', file
        ) if self.isAuthorized() else ""
        return render(
            """
                <td class="file-tile">
                    <a href="files/{file}" download="{file}">
                        <img src="{shot}" alt="">
                        <div class="file-size">{size}</div>
                        <p class="file-title">{file}</p>
                    </a>{button}
                </td>
            """,
            file=file,
            shot=shot,
            size=size,
            button=button,
        )

    @staticmethod
    def renderSize(size: int) -> str:
        if size >= 1024 * 1024:
            return "%dMB" % round(size / 1024 / 1024)
        elif size >= 1024:
            return "%dkB" % round(size / 1024)
        else:
            return "%d bytes" % size if size > 0 else ""

    def template_variables(self):
        files = [self.renderFile(f) for f in Storage.getSharedInstance().getStoredFiles()]
        variables = super().template_variables()
        variables["rows"] = join(render("<tr>{}</tr>", join(files[i:i + 3])) for i in range(0, len(files), 3))
        return variables

    def indexAction(self):
        self.serve_template("files.html", **self.template_variables())

    def delete(self):
        try:
            data = json.loads(self.get_body().decode("utf-8"))
            file = data["name"].strip() if "name" in data else ""
            # Only delete if we have a file name AND are authorized
            if self.isAuthorized() and len(file) > 0:
                Storage.getSharedInstance().deleteFile(file)
            self.send_response("{}", content_type="application/json", code=200)
        except Exception as e:
            logger.debug("delete(): " + str(e))
            self.send_response("{}", content_type="application/json", code=400)
