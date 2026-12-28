# filetidy

A safe, zero-dependency Python CLI that organizes messy folders by file type (or date) — with **dry-run** mode and an **undo manifest** so you can roll back any run.

## Why
Downloads and desktop folders pile up fast. iletidy sorts files into tidy subfolders without guessing: you see exactly what will happen before it happens, and every move is recorded so you can undo it.

## Features
- **Dry-run by default** – preview the plan before moving anything
- **Undo** – every real run writes a manifest; iletidy undo restores files
- **Rule-based** – group by extension category (images, docs, audio, video, archives, code, other) or by modified date (YYYY-MM)
- **Safe** – never overwrites; conflicts get a numeric suffix
- **No dependencies** – pure Python 3.9+

## Install
`ash
# clone and run directly
git clone https://github.com/<your-username>/filetidy.git
cd filetidy
python -m filetidy --help
`

Or install locally:
`ash
pip install .
filetidy --help
`

## Usage
Preview how a folder would be organized (default: by type):
`ash
python -m filetidy plan ~/Downloads
`

Actually organize it:
`ash
python -m filetidy run ~/Downloads
`

Organize by modified month instead:
`ash
python -m filetidy run ~/Downloads --by date
`

Undo the last run in that folder:
`ash
python -m filetidy undo ~/Downloads
`

Use a custom manifest location:
`ash
python -m filetidy run ~/Downloads --manifest ~/Downloads/.filetidy-manifest.json
`

## Example
`
$ python -m filetidy plan ~/Downloads
PLAN (dry-run) — 5 file(s) would be moved:
  photo.jpg        -> Images/photo.jpg
  report.pdf       -> Documents/report.pdf
  song.mp3         -> Audio/song.mp3
  archive.zip      -> Archives/archive.zip
  notes.txt        -> Documents/notes.txt
No files were moved. Re-run with 'run' to apply.
`

## How undo works
A real un writes a JSON manifest (.filetidy-manifest.json in the target folder) listing every move (rom -> 	o). iletidy undo <folder> reads that manifest and moves files back. The manifest is removed after a successful undo.

## Development
`ash
python -m unittest discover -s tests -v
`

## License
MIT
