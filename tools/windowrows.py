"""The rows of the family `window`: the program itself, in front of the display server without a screen, with a stand-in for the
installer's engine. A window's picture is compared with one that tools/draw-goldens drew. tools/check-rows calls `play`."""
import lzma
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMALL, LARGE = ("800x600", "1/1", "1280x800"), ("1280x1024", "2/1", "2000x1600")
# The pointer goes to a corner of the screen, or its arrow would be on the picture.
# Each page has a title of its own, and a step waits for that: how long the engine takes to start is nobody's to say. The picture of a
# page comes right after its title, so only `SAVE` lets time pass.
OPEN = "wait windows 1\nlimit 30000\nscreen {2} {3}\nresize {0} {1}\nwait size {0} {1}\n"
SAVE = "pause 1500\nsave it\n"


def at(title):
    return f"wait title {title} - Install PAX\n"


CHOSEN = at("Choose a disk") + "key down\n"
REVIEWED = CHOSEN + "key enter\n" + at("Check what will be erased")
ASKED = REVIEWED + "key tab\nkey enter\n" + at("Erase this disk?")
YES = "key tab\nkey enter\n"
BACK = at("Check what will be erased")
# The name of a row, the size, what is in the engine's directory beside its usual answers, the steps, the picture that `save` must have
# made, what the program prints, and what the engine was asked.
ID = "a" * 64
YES_INSTALL = ASKED + YES
INSTALLING = YES_INSTALL + at("Installing PAX")
REPORT = "installing REPORT.progress"
DISKS, PLAN = "--choices", "--review --target nvme0n1 --user sam --games no"
WHOLE = [DISKS, PLAN, PLAN, "--install --target nvme0n1 --user sam --games no --seed NAME "
         f"--reviewed {ID} --person-agreed {ID} --progress REPORT.progress"]
ROWS = [
    ("window.choose", SMALL, {}, CHOSEN + SAVE, "choose-one", None, [DISKS]),
    ("window.choose.large", LARGE, {}, CHOSEN + SAVE, "choose-one", None, [DISKS]),
    ("window.review", SMALL, {}, REVIEWED + SAVE, "review", None, [DISKS, PLAN]),
    ("window.review.large", LARGE, {}, REVIEWED + SAVE, "review", None, [DISKS, PLAN]),
    ("window.ask", SMALL, {}, ASKED + SAVE, "ask", None, [DISKS, PLAN]),
    ("window.ask.large", LARGE, {}, ASKED + SAVE, "ask", None, [DISKS, PLAN]),
    # Enter at once, or Escape, goes back, and the engine is asked nothing more.
    ("window.ask.enter", SMALL, {}, ASKED + "key enter\n" + BACK + SAVE, "review", None, [DISKS, PLAN]),
    ("window.ask.escape", SMALL, {}, ASKED + "key escape\n" + BACK + SAVE, "review", None, [DISKS, PLAN]),
    ("window.agreed", SMALL, {}, ASKED + YES + "wait exit 0\n", None, "agreed nvme0n1 " + ID, [DISKS, PLAN, PLAN]),
    ("window.changed", SMALL, {"later": "other"}, ASKED + YES + at("This disk has changed") + SAVE, "changed", None, [DISKS, PLAN, PLAN]),
    ("window.closed", SMALL, {}, ASKED + "close\nwait exit 0\n", None, "left", [DISKS, PLAN]),
    # An engine that does not answer holds nothing up.
    ("window.silent", SMALL, {"silent": None}, "wait title Install PAX\nkey tab\n" + SAVE + "key enter\nwait exit 0\n", "reading", "left", [DISKS]),
    # Whoever goes back does not wait for it, and it is stopped then. It has time to start first, or it would be stopped before it wrote anything.
    ("window.back", SMALL, {"slow": None}, CHOSEN + "key enter\n" + at("Reading the disk") + "pause 3000\nkey enter\n"
     + at("Choose a disk") + "pause 10000\nsave it\n", "choose-one", None, [DISKS, PLAN]),
    # With a place for its report the install is started. Whatever becomes of the window, the install goes on to its end.
    ("window.install", SMALL, {"wait": None}, INSTALLING + SAVE, "installing", REPORT, WHOLE),
    ("window.install.large", LARGE, {"wait": None}, INSTALLING + SAVE, "installing", REPORT, WHOLE),
    ("window.install.closed", SMALL, {"wait": None}, INSTALLING + "pause 1500\nclose\nwait exit 0\n", None, REPORT, WHOLE),
    # The window is stopped in the middle. It is asked whether it is alive once the user does something, has three seconds, and closing it
    # then ends it and all of its group.
    ("window.install.hung", SMALL, {"wait": None, "hang": None}, INSTALLING + "pause 3000\nkey tab\npause 6000\nclose\nwait exit 137\n",
     None, "horizon-headless: settle does not answer and is ended", WHOLE),
    ("window.install.done", SMALL, {}, YES_INSTALL + at("PAX is installed") + SAVE + "key enter\nwait exit 0\n", "installed", REPORT, WHOLE),
    ("window.install.failed", SMALL, {"fails": None}, YES_INSTALL + at("The installation did not finish") + SAVE + "key enter\nwait exit 0\n",
     "failed", REPORT, WHOLE),
    # An engine that ends without a word leaves no page that waits for ever.
    ("window.install.cut", SMALL, {"dies": None}, YES_INSTALL + at("The installer stopped") + SAVE + "key enter\nwait exit 0\n",
     "cut", REPORT, WHOLE),
    # Without a place for its report nothing is started.
    ("window.install.nowhere", SMALL, {"nowhere": None}, YES_INSTALL + at("The installation could not start") + SAVE
     + "key enter\nwait exit 0\n", "nowhere", "left", [DISKS, PLAN, PLAN]),
]


def pixels(text):
    lines = text.split("\n")
    wide, high = (int(x) for x in lines[0].split()[1:3])
    rows = []
    for line in lines[1:high + 1]:
        row = []
        for part in line.split():
            n, colour = part.split("*") if "*" in part else (1, part)
            row += [colour] * int(n)
        rows.append(row)
    return wide, high, rows


def lies(screen, golden, corner):
    """Whether the window on the screen is this picture, but for the lower corners, which the server cuts round."""
    _, _, there = pixels(screen)
    wide, high, want = pixels(golden)
    first = want[0]
    best = wide * high
    for y in range(len(there) - high + 1):
        for x in range(len(there[y]) - wide + 1):
            if there[y][x] != first[0] or there[y][x:x + wide] != first or there[y + 25][x:x + wide] != want[25]:
                continue
            off = 0
            for n in range(high):
                cut = corner if n >= high - corner else 0
                a, b = there[y + n][x + cut:x + wide - cut], want[n][cut:wide - cut]
                if a != b:
                    off += sum(p != q for p, q in zip(a, b))
            if off == 0:
                return ""
            best = min(best, off)
    return f"{best} pixels differ at the best place"


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def once(program, server, row):
    name, (size, scale, screen), files, steps, picture, says, asked = row
    # The server refuses a directory that others may write to, and a socket's path has a short most.
    at = Path(tempfile.mkdtemp(prefix="settle-", dir="/tmp")).resolve()
    engine = at / "engine"
    for part in ("home", "server", "engine", "report"):
        (at / part).mkdir(mode=0o700)
    for part in ("disks", "review", "engine"):
        shutil.copy(ROOT / "tests/window" / part, engine / part)
    for part, source in files.items():
        (engine / part).write_text((ROOT / "tests/window" / source).read_text() if source else "")
    wide, high = (int(x) for x in size.split("x"))
    many = int(scale[0])
    (at / "steps").write_text(OPEN.format(wide, high, *(int(x) - 1 for x in screen.split("x"))) + steps)
    # A file and no pipe: whoever reads a pipe to its end also waits for every program that the window has left behind, and then finds
    # none.
    said = open(at / "said", "w")
    report = ["--report", at / ("nowhere" if "nowhere" in files else "report")] if name.startswith("window.install") else []
    host = subprocess.Popen(
        [server, "--screen", screen, "--scale", scale, "--scenario", at / "steps", at / "server", "--", program, "--user", "sam",
         "--fonts", ROOT / ".deps/glyph/fonts", *report, engine / "engine", engine],
        cwd=at / "home", env={"PATH": "/usr/bin:/bin", "HOME": str(at / "home"), "SHELL": "/bin/sh", "LANG": "C.UTF-8"},
        stdout=said, stderr=subprocess.STDOUT, start_new_session=True)
    said.close()
    try:
        host.wait(timeout=120)
    except subprocess.TimeoutExpired:
        os.killpg(host.pid, signal.SIGKILL)
        host.wait()
        return "no end after 120 s: " + (at / "said").read_text()[-600:]
    # A report has a name that no other one has.
    named = lambda text: re.sub(r"install-\d+-\d+", "NAME", re.sub(re.escape(f"{at}/report/") + r"install-\d+-\d+", "REPORT", text))
    out = named((at / "said").read_text())
    wrong = "" if host.returncode == 0 else f"exit {host.returncode}: {out[-600:]}"
    if not wrong and says is not None and says not in out.splitlines():
        wrong = f"it printed {out[-600:]!r}"
    was = named((engine / "asked").read_text()).splitlines() if (engine / "asked").exists() else []
    if not wrong and was != asked:
        wrong = f"the engine was asked {was}"
    if not wrong and picture:
        golden = lzma.decompress((ROOT / f"tests/scenes/goldens/{picture}-{size}-dark.px.xz").read_bytes()).decode()
        wrong = lies((at / "home/it").read_text(), golden, 10 * many)
        if wrong:
            keep = ROOT / ".work" / "rows" / f"{name}.screen"
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(at / "home/it", keep)
    if "wait" in files:
        # The window is gone, and only now the install may go on.
        (engine / "go").touch()
        end = time.monotonic() + 20
        while time.monotonic() < end and not (engine / "finished").exists():
            time.sleep(0.1)
        lines = "".join(x.read_text() for x in (at / "report").glob("*.progress")).splitlines()
        if not wrong and (not (engine / "finished").exists() or '"complete"' not in lines[-1]):
            wrong = f"the install did not go on without the window: {len(lines)} lines"
    if (engine / "pids").exists():
        time.sleep(0.3)
        left = [p for p in (int(x) for x in (engine / "pids").read_text().split()) if alive(p)]
        for pid in left:
            os.kill(pid, signal.SIGKILL)
        if left and not wrong:
            wrong = f"{len(left)} engines outlived the window"
    shutil.rmtree(at, ignore_errors=True)
    return wrong


def play(program, server, wanted, failures):
    if not server.exists():
        raise SystemExit("FAIL there is no display server: run tools/build-server")
    for row in ROWS:
        wrong = once(program, server, row)
        if wrong:
            failures.append(f"native window: {row[0]} (got {wrong.strip()!r})")
    for name in sorted({r[0] for r in ROWS} ^ set(wanted)):
        failures.append(f"native window: {name} (got a name that is not both a row and run)")
