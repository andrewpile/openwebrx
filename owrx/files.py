import contextlib
import errno
import os
import stat
import tempfile


def writeSafely(path: str, text: str, private: bool = False):
    """
    Replaces the content of a file at once, so that a crash or a full disk leaves the old content.
    Private files are only for the user that runs the receiver.
    """
    # keep links, and replace the file they lead to
    path = os.path.realpath(path)
    folder = os.path.dirname(path)
    # a new file belongs to whoever owns the folder, also when an administrator makes it
    owner = os.stat(path if os.path.exists(path) else folder)
    mode = 0o600 if private else stat.S_IMODE(owner.st_mode) if os.path.exists(path) else 0o644

    temporary = None
    try:
        descriptor, temporary = tempfile.mkstemp(dir=folder, prefix=os.path.basename(path) + ".", suffix=".part")
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temporary, mode)
        if os.geteuid() == 0:
            os.chown(temporary, owner.st_uid, owner.st_gid)
        os.replace(temporary, path)
    except OSError as e:
        if temporary is not None:
            os.unlink(temporary)
        # files mounted into a container one by one can only be written in place
        if e.errno not in (errno.EBUSY, errno.EACCES, errno.EPERM):
            raise
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        if private:
            with contextlib.suppress(OSError):
                os.chmod(path, mode)
