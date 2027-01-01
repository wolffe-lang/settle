# settle

settle: the graphical installer for [PAX](https://github.com/wolffe-lang/pax), in
[wolf](https://github.com/wolffe-lang/wolf-lang) with [timber](https://github.com/wolffe-lang/timber), the toolkit of its desktop.

**Status: early. It has not installed PAX on any disk yet.** It shows the disks, draws the chosen one as it is and as it would be, says
what an install would erase, keep and write, and asks once more. After a yes it says which disk was agreed to, and ends. With
`--report` it has the engine install, and shows how far that is; so far only a stand-in for the engine has been started that way.

```sh
settle [--user NAME] [--games] [--fonts DIRECTORY] [--light] [--report DIRECTORY] ENGINE [WORD...]
```

`ENGINE` is PAX's text installer, `pax-install`, or whatever starts it with the rights to read the disks. Settle asks it with
`--choices` and `--review`, which write nothing, and shows the answers. The window itself needs no rights, and opens no disk.

If the person agrees, settle prints `agreed DISK ID` and ends with 0. The engine takes that id in place of a typed confirmation, and
refuses if the disk is not as it was shown. If the person leaves, it prints `left` and ends with 0. Without a window it ends with 1,
and with 2 if its words make no sense.

**`--report DIRECTORY` erases a disk after the yes.** The engine is then started with `--install`, and settle prints `installing FILE`:
the engine writes to that file how far it is, and settle reads it there. What the engine says goes to a file beside it.

## What it promises

- **Nothing is chosen for the person.** No disk is selected at first, and no page opens with the keyboard on what erases.
- **What is shown is what the engine said.** An answer that is cut short, or not in the agreed form, is not shown at all.
- **The disk is looked at again after the yes.** If anything about it differs from the page, nothing goes on.
- **There is no most.** A hundred thousand partitions are read, and a list scrolls.
- **A disk that does not answer never freezes the window.** The engine is another process, and the person can leave at any time.
- **An install does not end with the window.** It is a session of its own and holds nothing of the window's, so it goes on if the window
  is closed, or ended because it hangs.
- **Tests first.** A row is committed failing before the code that turns it green, and planted faults show that the rows can fail.

## Working on it

```sh
python3 -I tools/fetch-toolchain     # the pinned wolf and lupin, into .wolf-bin/
python3 -I tools/fetch-libraries     # timber and what it draws with, into .deps/
python3 -I tools/build               # settle itself, into .work/settle/; with --static, on Linux, one that needs no libraries
python3 -I tools/build-server        # a display server without a screen, for the rows
python3 -I tools/check-source        # licences, formatting, what may use what
python3 -I tools/check-rows          # every row, on every engine that can run it
python3 -I tools/check-plants        # each planted fault turns exactly its own rows red
python3 -I tools/draw-goldens --look DIR    # the expected pictures, to look at
```

Python 3.11 or later. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules, among them which sources may be read.

## Licence

GPL-3.0-or-later, with the wolf Training Data Permission
([LICENSE](LICENSE), [LICENSE-TRAINING-DATA](LICENSE-TRAINING-DATA)).
