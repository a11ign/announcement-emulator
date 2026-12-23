"""A11-907: removal that is gentle on the disk: idle priority, small batches, a wait while the disk is pressed, and a time budget. Links are never followed."""
import os, re, shutil, stat, subprocess, time

BATCH_FILES = 200
BATCH_BYTES = 256 * 10 ** 6
PAUSE_S = 0.05
PRESSED = 20.0      # `some avg10` of the pressure file, above which the removal waits
WAIT_S = 2.0
GIT_GOING = '.git-being-removed'
PRESSURE_ENV = 'TIDY_PRESSURE_FILE'      # the tests' stand-in for /proc/pressure/io


def lower_priority():
    """This process at idle disk priority and nice 19, where the host has them."""
    try: os.nice(19)
    except OSError: pass
    if shutil.which('ionice'): subprocess.run(['ionice', '-c3', '-p', str(os.getpid())], check=False, capture_output=True)


def pressure():
    """`some avg10` of the disk, 0 where the host does not say."""
    try:
        with open(os.environ.get(PRESSURE_ENV) or '/proc/pressure/io', encoding='utf-8') as f: found = re.search(r'^some avg10=([\d.]+)', f.read(), re.M)
    except OSError: return 0.0
    return float(found.group(1)) if found else 0.0


class OutOfTime(Exception):
    """The budget ended: what is left is removed next time."""


class Remover:
    """Removes files and folders. `budget` is the seconds that waiting and removing may take together, over all calls; None is no limit. `bytes` is what was removed."""
    def __init__(self, budget=None, clock=time.monotonic, sleep=time.sleep):
        self.left, self.clock, self.sleep = budget, clock, sleep
        self.bytes, self.files, self.batch_bytes, self.started = 0, 0, 0, None

    def remove(self, path, failed):
        """Each part that cannot be removed is added to `failed`, and the rest goes on."""
        self.started, self.files, self.batch_bytes = self.clock(), 0, 0
        try:
            self._wait()
            self._remove(path, failed)
        finally:
            if self.left is not None: self.left -= self.clock() - self.started

    def _check_time(self):
        if self.left is not None and self.clock() - self.started >= self.left: raise OutOfTime

    def _wait(self):
        self._check_time()
        while pressure() > PRESSED:
            self.sleep(WAIT_S)
            self._check_time()

    def _remove(self, path, failed):
        try: found = os.lstat(path)
        except OSError as error: failed.append(f'{path}: {error.strerror}'); return
        failures_before = len(failed)
        if stat.S_ISDIR(found.st_mode):
            try: names = os.listdir(path)
            except OSError as error: failed.append(f'{path}: {error.strerror}'); return
            if '.git' in names: names[names.index('.git')] = self._set_aside_git(path, found)
            for name in names: self._remove(os.path.join(path, name), failed)
        self._unlink(path, found, failed, part_failed=len(failed) > failures_before)

    def _set_aside_git(self, path, found):
        """Renames `.git` in one step, so that a checkout part removed is no checkout with uncommitted changes, which would be kept for good: the next run finishes it."""
        try:
            os.rename(os.path.join(path, '.git'), os.path.join(path, GIT_GOING))
            os.utime(path, ns=(found.st_atime_ns, found.st_mtime_ns))
        except OSError: return '.git'
        return GIT_GOING

    def _unlink(self, path, found, failed, part_failed):
        """One entry. The folder it is in keeps its time of change, so that a folder part removed is as old as before and is finished next time."""
        if self.files >= BATCH_FILES or self.batch_bytes >= BATCH_BYTES:
            self.sleep(PAUSE_S)
            self._wait()
            self.files, self.batch_bytes = 0, 0
        else: self._check_time()
        parent = os.path.dirname(path)
        try:
            before = os.lstat(parent)
            if stat.S_ISDIR(found.st_mode): os.rmdir(path)
            else: os.remove(path)
            os.utime(parent, ns=(before.st_atime_ns, before.st_mtime_ns))
        except OSError as error:
            if not part_failed: failed.append(f'{path}: {error.strerror}')      # a folder left because a part of it was is said once, by the part
            return
        self.files += 1
        self.batch_bytes += found.st_blocks * 512
        self.bytes += found.st_blocks * 512
