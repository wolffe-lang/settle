# Contributing

## Sources

settle is written from its own design. **Do not read the source of another installer or toolkit**, whatever its licence, while working
on this one. The organization's own repositories may be read. What the engine says is described in PAX, in `docs/INSTALL-REVIEW.md`.

## Tests come first

1. Write the row. Run it and see it fail, for the reason you expect.
2. Commit it failing. Then make it pass, in another commit.

`tests/rows.txt` names every row. A test that has never failed proves nothing, so every kind of mistake we guard against also has a
planted fault in `tests/plants.toml`, and `tools/check-plants` demands that it turns exactly the rows it names red.

The pictures of `tests/scenes/goldens` are drawn by `tools/draw-goldens`, which reads a description written by hand and uses no part of
settle, and of timber only its own second drawer. They are never copied from what settle drew. A commit that changes one says why the
pixels should change.

## The code

- `settle.lu` is the program: the window, and what happens in it.
- `review/` reads what the engine says. It refuses what is not in the agreed form.
- `words/` has every sentence of the pages. It decides nothing.
- `bar/` lays a disk out as a strip, as it is and as it would be: which pieces, in which order, how much of the whole.
- `steps/` reads how far an install is, from the file that the engine writes. It never takes what it cannot read for a success or a failure.
- `flow/` says which page the person is at and what the engine is asked next. It knows no window, program or clock.
- `pages/` says what stands on each page. Lengths are in points.
- `engine/` asks the engine what it only reads, hears it, and never waits for it.
- `apply/` starts an install so that it outlives the window, and reads its report. It cannot stop one.

`tools/check-source` holds what may use what.

## Style

`wolf fmt` decides the layout. Words on the screen use American spelling. Commits are small, imperative and one line. Text here is
public: plain words, no private names.
