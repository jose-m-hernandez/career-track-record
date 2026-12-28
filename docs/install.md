# Install

You need Python 3.9 or later and the career-track-record folder. Nothing else: no git, no virtual environment, no Poppler and no browser. Your AI app can do every step below for you; ask it to "set up career-track-record from docs/install.md".

1. **Python.** On a Mac, open Terminal and type `python3 --version`; if a box offers to install the command line developer tools, accept it. On Windows, install Python from https://www.python.org/downloads/ and tick "Add python.exe to PATH" on the first screen. Most Linux systems already have it.
2. **The folder.** Open https://github.com/jose-m-hernandez/career-track-record/releases/latest, click Source code (zip) under Assets, and unzip it into a folder you choose. Use the folder that holds `README.md` (on Windows, Extract All can put it inside a second folder of the same name). You can delete the zip afterwards. To get a newer version later, download the zip again into a new folder, and keep the old folder: unless you chose another place for your record folder, your files are in `my-record` inside the old folder, and the new version goes on using them there. If your record folder is from an earlier version, [setup](guides/setup.md#what-it-writes) says how `track-record upgrade` moves it to the current layout. `track-record setup --show` shows where your record folder is.
3. **Run it.** Open that folder in your AI app, or open a terminal in it, and run:

        ./track-record --help

    On Windows, run `track-record.cmd --help` instead.

That is the whole install. Nothing is copied anywhere else, and there is no environment to switch on in each new terminal: run `./track-record` from this folder each time, or give its full path. The guides and the program's messages write `track-record`; read that as `./track-record` from this folder.

Next: [make a résumé and cover letter for one posting](guides/start.md), or run the [quick check on invented files](../README.md#see-it-catch-a-line) in the README.

## If something goes wrong

- **A command stops on a file named `.writing-…` with `Permission denied` or `Operation not permitted`, or `git clone` fails on `config.lock`.** The folder lets commands make files but not rename or delete them. If your AI app asks for permission to do that, allow it for this folder. After a failed clone, first delete the partial folder it left. Then run the step again.
- **Permission denied.** Run `python3 track-record --help` (on Windows, `py track-record --help`).
- **`track-record` is not found.** Type `./track-record` from the folder (on Windows, `track-record.cmd`), or give its full path.
- **`cannot tell the company from the posting`.** Add `--company "Company Name"` or `--role "Job Title"` to `start`, as the message says.
- **Your résumé is a PDF and `start` cannot read it.** `pdftotext`, from Poppler, is optional. With it, every PDF check reads any PDF; without it, the checks read only the PDFs this project writes. Give `start` the Word file, or copy the text into a `.txt` file.

## Choose where your files are kept

`start` makes a record folder the first time you use it. To set up your record folder without being asked questions, run `track-record setup --folder PATH`, with PATH replaced by the folder you keep your files in. In a terminal, `track-record setup` alone asks you for it. The [setup guide](guides/setup.md) says what it writes.

## What was tried

These steps were run in a Linux shell with Python 3.13, without `pdftotext` and without a browser, from the folder alone. They were not tried on macOS or Windows, and not inside a desktop AI app.

## For developers

The older install still works and puts a `track-record` command on your `PATH` inside a virtual environment:

    python3 -m venv .venv
    .venv/bin/python -m pip install .
    . .venv/bin/activate

With git, `git clone https://github.com/jose-m-hernandez/career-track-record.git` gets the same files as the zip.

Installing from source needs setuptools 70.1 or later, which provides the `bdist_wheel` step that pip builds with. With no network, `python -m pip install --no-build-isolation .` works only in an environment that already has it. A stock Python 3.9 virtual environment does not: whichever 3.9 release made it, the pip it comes with varies, but its setuptools is older than 70.1 and it has no `wheel` package, so nothing there provides `bdist_wheel` and the offline install fails. On a stock Python 3.9 with no network, run `python3 track-record` from the folder instead; it needs nothing but Python, and it is the supported way there.

To change the code, start with [CONTRIBUTING.md](../CONTRIBUTING.md).
