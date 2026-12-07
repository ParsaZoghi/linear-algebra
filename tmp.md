The build script hard-codes the font folder to Microsoft PowerPoint's location on a Mac. That breaks the text-fit check on any other machine, so I'll fix that first and then write the guide.

I'm adding a case-insensitive font finder that checks the standard Mac, Windows and Linux font folders, plus a verifier that skips only the font-metric checks with a warning when Calibri or Consolas is missing.

Now the dependency list. It pins only what the build needs, at the versions tested here; the transcription packages stay out because the build never imports them.

Gate facts: supersedes nothing (no requirements file exists); referenced from the setup guide in my reply; user instruction: "provide a step by step guide on what dependencies i should install, etc."

Verifying two paths: a build in a brand-new virtual environment installed only from `requirements.txt`, and a simulated machine with no Calibri or Consolas.

I had to change two things before the guide would work on another machine. The build script only looked for fonts inside Microsoft PowerPoint's folder on a Mac. It now also searches the usual Mac, Windows and Linux font folders, plus any folder you name in a `LA_FONT_DIR` setting. I also added `requirements.txt`, which lists the Python packages the build needs, pinned to the versions I tested.

I checked both cases. A brand-new environment installed only from `requirements.txt` built the deck and passed its checks. With the fonts hidden, the build still finished and passed, after printing a warning.

## Step-by-step on a new machine

**1. Get the project files.** If you clone from git, make sure these are committed (none of the project files are committed yet):
- `build_presentation.py`
- `requirements.txt`
- `notes/slide_outline.md`

You don't need the videos, `transcripts/` or `figures/`; the build recreates `figures/` and the `.pptx`.

**2. Install Python 3.12** (3.10 or newer should also work) from python.org, or with Homebrew, apt or winget.

**3. Create a virtual environment in the project folder.**

macOS / Linux:
~~~bash
python3 -m venv .venv
~~~
~~~bash
source .venv/bin/activate
~~~

Windows (PowerShell):
~~~bash
py -3.12 -m venv .venv
~~~
~~~bash
.venv\Scripts\Activate.ps1
~~~

**4. Install the dependencies:**
~~~bash
python -m pip install -r requirements.txt
~~~
That installs python-pptx, matplotlib, numpy, pillow, lxml and fonttools. You don't need ffmpeg, faster-whisper or LibreOffice to rebuild the deck.

**5. Make sure Calibri and Consolas are available.** They're used for the diagram labels and for checking that slide text fits its box.
- **Mac with Microsoft Office, or Windows:** nothing to do; they're found automatically.
- **Linux, or a Mac without Office:** copy `Calibri.ttf`, `Calibrib.ttf`, `Consola.ttf` and `Consolab.ttf` into a folder and point the build at it:
  ~~~bash
  export LA_FONT_DIR=~/fonts
  ~~~
- **No fonts at all:** the build still works. The diagrams fall back to a default font, and the text-fit and missing-character checks are skipped with a warning. PowerPoint will still show the slides in Calibri if the presenting machine has it.

**6. Edit `notes/slide_outline.md`.** Keep the structure the script reads:
- Each slide starts with a heading like `## Slide N — Title`.
- Keep the labels `Kicker:`, `Visual:`, `Formula:`, `Refs:`, `Bullets:` and `Notes:`.
- Bullets are lines starting with `- `.
- On slides 12 and 13, each bullet's columns are separated by `|`.
- Don't change a slide's `Visual:` value unless you're also adding a matching diagram in the script.

**7. Build:**
~~~bash
python build_presentation.py
~~~
It ends with `RESULT: PASS` or a list of `ISSUE:` lines, and in that case exits with an error. The checks most likely to fire after you edit text:
- speaker notes outside 100–130 words per slide
- text that no longer fits its box
- more than 14 slides

The `.pptx` is saved even when checks fail, so you can still open it.

**8. Optional: preview without PowerPoint.** If LibreOffice is installed, you can convert the deck to PDF:
~~~bash
soffice --headless --convert-to pdf linear_algebra_in_gamedev.pptx
~~~

To re-run the transcription on the other machine as well, install the two commented-out lines at the bottom of `requirements.txt`. Keep `av` at 15.1.0, because newer versions break faster-whisper's audio decoding.