from owrx.controllers.admin import Authentication
from owrx.controllers.template import WebpageController
from owrx.controllers.assets import AssetsController
from owrx.storage import Storage
from owrx.markup import join, render

import re
import os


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
        if not self.isAuthorized():
            self.send_json({}, code=403)
            return
        file = self.read_json().get("name", "").strip()
        if len(file) > 0:
            Storage.getSharedInstance().deleteFile(file)
        self.send_json({})
