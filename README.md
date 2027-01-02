# ixi demo recorder

Local, repeatable recordings of ixi audio's native Linux standalone and browser applications. The repository contains only code, storyboards, translations and instructions. It does not contain videos or audio recordings. Recording never uploads or publishes anything; a separate, optional local YouTube uploader is explicitly invoked by the user.

## Editorial approach: the personality of each instrument

Treat each demo as a short musical performance, not an exhaustive interface tutorial.
Show what makes the instrument distinctive: its sound processes, characteristic gestures,
musical possibilities and the textures or patterns it can produce. Choose a few clear
examples that let the listener hear meaningful transformations and contrasts, with
unhurried passages of listening between gestures. Explain only the controls necessary
to understand what is heard. Do not enumerate features simply because they exist, and
avoid distracting technical operations, redundant captions and unnecessary dialogs.

Adapt this approach to each instrument and its current source code rather than imposing
the same sequence of features on every app. Real interface and stereo sound, the common
multilingual captions, introduction, outro and final fade remain required.

## Applications

| Profile | Native release | Status |
| --- | --- | --- |
| `lauki` | [Lauki current main](https://github.com/enrike/Lauki) | [Spatial performance storyboard](storyboards/lauki-current.md); offline-tested, local rehearsal pending |
| `slicer` | [Slicer current main](https://github.com/enrike/Slicer) | [Performance storyboard](storyboards/slicer-current.md); offline-tested, local rehearsal pending |
| `spindrum` | [SpinDrum 0.3.0 source](https://github.com/enrike/SpinDrum) | Performance-first polyrhythms, pitch, phase and resampling; offline-tested, native rehearsal pending |
| `stocksynth` | [StockSynth v0.3.0 / current source](https://github.com/enrike/StockSynth) | Spatial microphone performance; offline-tested, local capture pending |
| `grainbox` | [GrainBox current main](https://github.com/enrike/GrainBox) | [Performance storyboard](storyboards/grainbox-current.md); offline-tested, local rehearsal pending |
| `fishtank` | [FishTank 3.0 online](https://enrike.ixi-audio.net/FishTank/) | Desktop browser; live capture pending |
| `clinamen` | [Clinamen JUCE current main](https://github.com/enrike/Clinamen) | [Proximity and trajectories storyboard](storyboards/clinamen-native.md); offline-tested, local capture pending |
| `clinamen-web` | Former Clinamen HTML interface | Legacy [19-scene storyboard](storyboards/clinamen.md); separate from both batches |
| `circles` | Former Circles interface | Legacy profile and recovery of earlier recordings |
| `ixilang` | [ixi lang web](https://www.ixi-audio.net/ixilang/ixi-lang-web.html) | [Live coding storyboard](storyboards/ixilang.md), horizontal and portrait; offline-tested |
| `txalaparta` | [Txalaparta online](https://enrike.ixi-audio.net/Txalaparta/) | Portrait touch emulation, instrument-only sound and four selectable landscape captions |

The native release versions matter: UI coordinates and session schemas are specific to those binaries. This is a recording tool, not a simulator or reimplementation of the applications.

## Install on Ubuntu Studio / Ubuntu

```sh
git clone https://github.com/enrike/ixi-demo-recorder.git
cd ixi-demo-recorder
```

Check any missing packages first. **Do not proceed if APT proposes removing any part of your existing audio stack.**

```sh
apt -s install xvfb xauth xdotool x11-utils x11-xserver-utils openbox zenity dbus-x11 \
  jackd2 libjack-jackd2-0 ffmpeg imagemagick fonts-dejavu-core
```

If safe, install missing packages using `sudo apt install`. The scripts must never be run as root. The existing PipeWire/JACK configuration is not changed. The capture uses its own named JACK2 dummy server; a system-wide PipeWire-JACK replacement may need local troubleshooting rather than changing the audio stack.

## Optional: install the web recorder

Use the existing Ubuntu Studio PulseAudio-compatible server (PipeWire-Pulse
or PulseAudio), not a new audio server. Install missing utilities only:

```sh
sudo apt install python3-venv pulseaudio-utils
python3 -m venv .venv
source .venv/bin/activate
pip install playwright
python -m playwright install chromium
```

With the virtual environment active, verify `pactl info` works as your
regular user. The web recorder uses Chromium in Xvfb, a temporary stereo
null sink, and its monitor through FFmpeg. It does not change the default
sink or capture the physical microphone. It removes its temporary sink
when finished; the native JACK path is unchanged.

## General tutorial: common features of the native ixi instruments

```sh
./record-demo.sh ixi-tutorial --self-test
./record-demo.sh ixi-tutorial
```

A practical family-wide tutorial (target around seven to eight minutes) on common
controls and workflows, with Lauki 0.5.0 and Clinamen 0.1.1 as visual examples.
The opening title, narration and all four subtitles emphasize features shared
across ixi instruments, qualifying controls that vary by instrument. It automatically resolves both executables from the normal
config, records three landscape takes with real stereo sound, and assembles
English narration, four selectable SRTs and YouTube chapters. Mouse travel is eased, with a larger cursor, a temporary amber halo and unobtrusive corner brackets over the active controls. Scene lengths follow actual speech and actions, with brief listening pauses only when sound changes. A completed
run can be staged for manual upload without affecting any demo. If recording
or rendering fails, use `./record-demo.sh ixi-tutorial --resume <run-directory>`
to reuse complete takes, or `--montage <run-directory>` to render from both
completed captures without launching the applications. To update the narration,
subtitles and opening title of the most recent complete tutorial without recording again:

```sh
./record-demo.sh ixi-tutorial --revise-narration latest
```

This creates a separate timestamped edit, retaining the original stereo capture
and annotations. You may substitute a specific run directory for `latest`.
To extend a completed earlier two-take tutorial with the additional common-features scenes:

```sh
./record-demo.sh ixi-tutorial --extend latest
```

Only the new Lauki common-features take is recorded. The other two takes and their
annotations are retained. The real X11 file drag uses system GTK 3 (install
`sudo apt install python3-gi gir1.2-gtk-3.0` if missing). Use `--resume <new-run-directory>`
if interrupted. For earlier failed common takes with a complete timeline and an
outro-silence error, resume first checks the real stereo sound of the musical
demonstrations and recovers the retained capture if valid. Quiet technical settings
chapters are allowed; partial actions or missing demo audio are not. Old failed
takes may have no additional cursor annotation log. Narration revision alone
requires all three takes.

To get the revised gestures and highlights, record a fresh run; older takes have no annotation log. See the
[storyboard and rehearsal limitations](storyboards/ixi-tutorial.md).

## WIRESAMPLER performance demo

The [2:05 performance storyboard](storyboards/shell-demo.md) uses the supplied
guitar recording and session and includes English narration and four subtitle
tracks. WIRESAMPLER is the new public name; the musical gestures are independent
of naming. This is a separate native performance, not a tutorial edit.

```sh
./record-demo.sh wiresampler --self-test
./record-demo.sh wiresampler --input-audio /path/to/guitar.wav --session /path/to/wiresampler-session.json
```

The same local inputs and executable discovery as the tutorial apply. To use
a different public name, add `--name "New name"`. This changes the opening
title, narration, subtitles and YouTube metadata, not the native executable,
session schema or JACK port names. Actual app renames may require updating
native binary/window/port discovery. Retain the completed native take in
`outputs/wiresampler/<timestamp>/diagnostics/`; the separate upload package is
`outputs/publication/wiresampler/`. Retry a failed montage without recording again:

```sh
./record-demo.sh wiresampler --montage outputs/wiresampler/<timestamp>
```

An optional `--name` on an unfinished montage regenerates narration and
captions for the new public name, preserving the capture (including whatever
name the actual app window displays). Native rehearsal remains necessary.
The old `shell` and `shell-tutorial` commands are aliases for the new profiles. Existing outputs are untouched; record a fresh take to show the renamed native window.
The demo is intentionally not added to the existing batch commands.

## Instrument-specific tutorials

Seven separate practical teaching scripts build on the general tutorial: Lauki,
Slicer, SpinDrum, StockSynth, GrainBox, Clinamen and WIRESAMPLER. Each uses real instrument
actions, English narration and four explicitly labelled subtitle tracks (EN,
ES, IS, EU). See the [tutorial series and all seven scripts](storyboards/tutorials/README.md).
All seven native recording profiles are separate from the promotional demos and
general tutorial. Run one at a time for the first rehearsal:

```sh
./record-demo.sh clinamen-tutorial
./record-demo.sh lauki-tutorial
./record-demo.sh slicer-tutorial
./record-demo.sh spindrum-tutorial
./record-demo.sh stocksynth-tutorial
./record-demo.sh grainbox-tutorial
./record-demo.sh wiresampler-tutorial --input-audio /path/to/guitar.wav --session /path/to/wiresampler-session.json
```

As with the other profiles, activate the existing Python virtual environment
first and use the usual native executable discovery (or supply a binary as the
second argument). Each profile supports `--self-test` for offline storyboard
checks. Outputs are separated into `outputs/<app>-tutorial/<timestamp>/`
and `outputs/publication/<app>-tutorial/`. No upload is performed. If rendering
fails after a complete capture, use
`./record-demo.sh <app>-tutorial --montage <run-directory>` to reuse it;
`--resume <run-directory>` retries recording only if no complete take exists.
The exact English voice clips used for measuring the capture are retained in
diagnostics and reused for the mix. Four selectable sentence-level SRTs share
the actual speech times. Native stereo audio is checked by chapter, including the
end-card source; the last six seconds show the logo and URL with real audio fading.

Reference native builds: Clinamen 0.1.1 (15a3c66), Lauki 0.5.0, Slicer
common-batch-3, SpinDrum 0.4.0, StockSynth 0.3.0, GrainBox item-menu and WIRESAMPLER 0.1.0 development (grouped Shape card, no Scenes card). WIRESAMPLER uses the same executable discovery via `apps_root`, optional `wiresampler` config key or `IXI_WIRESAMPLER_BIN`. Use the current build without the Scenes card; the older inspector is not supported by this tutorial. Use `./record-demo.sh wiresampler-tutorial --binary-status` to check the resolved standalone.
Offline checks do not replace a real native rehearsal on the user's Linux machine.

### WIRESAMPLER: live file input with a saved arrangement

Supply the original local audio recording and saved WIRESAMPLER or legacy SHELL session. The
recorder creates a temporary copy of the session with empty buffers, preserving
its shapes, colours, pitch scale, tempo and sequence. The isolated JACK player
feeds the actual app input; it does not mix the original audio into the video.
During the tutorial the sequence first runs in beats to fill all eight buffers
quickly, and later demonstrates bars and output resampling. The source remains
local and neither original file is modified. With no `--input-start` argument
the player chooses the strongest contiguous twelve-second passage to avoid
leading silence. To override that, supply `--input-start 29` (seconds).
The JACK file player uses the existing libjack runtime and FFmpeg; no additional
Python package is required. If a failed take must be retried with `--resume`,
repeat the two input paths. The original eight referenced buffer WAV files are
not needed, because WIRESAMPLER records replacements during capture.


## Record

Point the recorder at the standalone binary from the appropriate release:

```sh
./record-demo.sh lauki /path/to/Standalone/Lauki
./record-demo.sh slicer /path/to/Standalone/Slicer
./record-demo.sh spindrum /path/to/Standalone/SpinDrum
./record-demo.sh stocksynth /path/to/Standalone/StockSynth
./record-demo.sh grainbox /path/to/Standalone/GrainBox
./record-demo.sh clinamen /path/to/Standalone/Clinamen
```

Or create an ignored local `config.local.json` with paths to your standalone binaries **or their containing directories**, using `config.example.json` as a template. For example, keep this configuration even when new release subdirectories are extracted:

```json
{
  "lauki": "/home/tall/desktop/ixi/lauki",
  "clinamen": "/home/tall/desktop/ixi/clinamen"
}
```

Alternatively, set `"apps_root": "/home/tall/desktop/ixi"` once for all native apps. Per-app entries override this shared directory; web URLs are unaffected. Paths supplied on the command line override environment variables (`IXI_<APP>_BIN`), then per-app JSON entries, then `apps_root`, then the default `executables/<App>`.

The recorder searches recursively for an executable with the exact native name (e.g. `Lauki`), ignores plug-in bundles, chooses the most recently modified executable even if it is in an unversioned development directory. Only if timestamps are identical does it prefer `Standalone` directories, then the highest numeric release version. It prints the chosen file before starting. This is path discovery, not a check that a release's interface matches the recorder; pin an exact executable when necessary. Explicit compatibility profiles only discover matching version directories (or accept an exact executable path).

Check all six native paths without launching or recording:

```sh
./record-demo.sh --binary-status
./record-demo.sh lauki --binary-status
```

Then just run:

```sh
./record-demo.sh lauki
./record-demo.sh slicer
./record-demo.sh spindrum
./record-demo.sh stocksynth
./record-demo.sh grainbox
./record-demo.sh clinamen
```

Lauki now targets the current main interface (Ctrl-drag, Gate/Loop/Reverse, Gap, Detune and folded inspector); its CMake version still reads 0.3.2. For the older published 0.3.2 binary, use `./record-demo.sh lauki-v032 /path/to/old/Lauki`. The compatibility profile is excluded from `all`.

SpinDrum now targets the 0.3.0 development source and its redesigned inspector. The performance ends before the optional session proof, so portal/save errors do not prevent rendering the complete video. If a previous run stopped before the outro, record again; the incomplete raw capture remains in diagnostics.
For an older 0.2.0 standalone use `./record-demo.sh spindrum-v02 /path/to/old/SpinDrum` (not part of `all`). See [the updated four-language storyboard](storyboards/spindrum-v03.md).

StockSynth now targets v0.3.0 (folding Sessions inspector and the two current sound modes). The landscape and portrait profiles use the current geometry. For an older v0.2.1 executable, run `./record-demo.sh stocksynth-v021 /path/to/old/StockSynth` (add `--vertical` for portrait). The compatibility profile is excluded from `all`. If session import fails, inspect `diagnostics/00-import-controls.png` in the output folder.

Slicer and GrainBox now target the current main/source interfaces, including the folding inspector and Sampling Gain. They focus on their sound processes, not a complete overview of controls. For binaries from the older published tags, run `./record-demo.sh slicer-v041 /path/to/old/Slicer` or `./record-demo.sh grainbox-v01 /path/to/old/GrainBox`. These compatibility profiles are not included in `all`.

### Online applications

```sh
source .venv/bin/activate
./record-demo.sh fishtank
./record-demo.sh txalaparta
./record-demo.sh ixilang
```

FishTank records the actual desktop browser canvas (1280×720) and Web Audio
as objects, motion, colour, trails, resonance and shared situations change.
Txalaparta uses a 390×844 portrait viewport with touch emulation, captured as an exact crop inside a larger Xvfb screen to accommodate Chromium's minimum outer-window width, the app in
Euskara, and the application's own virtual player in direct mode rather
than an actual microphone. It demonstrates tempo, varied phrases, imitation,
intention and learned phrase memory. Both export a centered 1920×1080 video
with original stereo sound, final fade, four SRTs and YouTube metadata.
Txalaparta has only the original stereo instrument sound, without voiceover;
FishTank and native apps use English narration. All landscape captions are optional. Web demos end with their online URL
in the spoken script, not a native plug-in availability claim. This is browser emulation, not an actual
Android/iOS device test. The browser uses a clean temporary profile.

An optional URL may be supplied as the second argument, configured in
`config.local.json`, or set via `IXI_FISHTANK_URL` / `IXI_TXALAPARTA_URL`.

### ixi lang (web live coding)

```sh
source .venv/bin/activate
./record-demo.sh ixilang
./record-demo.sh ixilang --vertical
```

The [live coding storyboard](storyboards/ixilang.md) uses the actual online
editor and its original Web Audio playback. It types original short scores
and evaluates them using Ctrl+Enter: independent sample rhythms, melodic and
concrete scores, transformations, effects and scheduled operations. Playback
continues until the final fade. The landscape version has English narration
and four optional SRTs; the separate portrait performance crops the real
editor and agent activity to 1080×1920, with branding only and five detail
photos. Use `IXI_IXILANG_URL` or the `ixilang` config key to override the
default online URL. Included in `all-web`, not `all`.

### Clinamen (native standalone)

Use the JUCE standalone from the current Clinamen repository (CMake 0.1.0).
No browser or Python web environment is required:

```sh
./record-demo.sh clinamen /path/to/Standalone/Clinamen
./record-demo.sh clinamen /path/to/Standalone/Clinamen --vertical
```

Set `IXI_CLINAMEN_BIN`, put the executable in `executables/Clinamen`, or set
the `clinamen` entry in `config.local.json` to the **executable or its containing directory**, not the
old HTML file. Then `./record-demo.sh clinamen`, `./record-demo.sh all`
and their `--vertical` variants work without supplying the path each time.

The [new storyboard](storyboards/clinamen-native.md) starts with a quiet
six-pad synthetic scene, performs real circle-proximity and spatial gestures,
changes trajectory handles and plate resonance, and releases the frozen
circles into an evolving composition. The portrait edit follows the actual
gestures with a full-height crop and exports Instagram detail images.
The common JACK path captures the real stereo sound; the horizontal
version has English narration and four optional SRTs. Native capture still
needs its first local GUI/audio rehearsal.

For the former HTML interface, use the separate compatibility profile:

```sh
./record-demo.sh clinamen-web /path/to/Clinamen/web/index.html
./record-demo.sh clinamen-web /path/to/Clinamen/web/index.html --vertical
```

Configure `IXI_CLINAMEN_WEB_URL` or `clinamen-web` in the local config if desired.
An older completed HTML capture can still be recovered using
`./record-demo.sh clinamen-web --recover /path/to/old/run` (add `--vertical`
for portrait runs). The historical HTML output was stored in `outputs/clinamen/`;
new HTML recordings use `outputs/clinamen-web/`. The compatibility profile
and Circles are excluded from both batches.

### Circles (legacy profile, separate recording)

Activate the same virtual environment used for FishTank and Txalaparta, then:

```sh
./record-demo.sh circles /path/to/Circles/web/index.html
```

If Circles is checked out next to this recorder, as `../Circles/web/index.html`,
the path is discovered automatically:

```sh
./record-demo.sh circles
```

Optionally configure the local path in `config.local.json` or set
`IXI_CIRCLES_URL` (an HTML file path or a URL). The file is opened directly
by Chromium; the original Circles repository remains unchanged. The profile
uses the built-in Calm, Rhythm and Melody situations, actual controls, actual
stereo audio, and checks output resampling and native session export.
It generates the shared MP4, four SRTs, YouTube metadata and thumbnail
under `outputs/circles/`. Excluded from both `all` and `all-web`.
The first complete capture reached all 16 scenes on Ubuntu Studio, but hit
a final caption timing bug. The common recorder now uses the actual media
duration for the closing subtitle. For a saved recording that completed
every scene and failed only in the final rendering phase:

```sh
./record-demo.sh circles --recover
```

This selects the newest saved partial recording in `outputs/circles/`.
Alternatively specify the exact run directory after `--recover`. The
original capture remains in diagnostics, and the same encoder validates
the audio and four captions without re-recording the application.

To record all configured or available **native standalone applications only** sequentially:

```sh
./record-demo.sh all
```

Set each executable path or parent directory once in `config.local.json` (see
`config.example.json`), use the existing `IXI_<APP>_BIN` environment
variables, or place executable binaries under `executables/`.
This batch runs each configured native executable in its own Xvfb/D-Bus/JACK session. FishTank, Txalaparta and ixi lang are excluded, even when web dependencies are installed. To record the three online instruments in separate browser sessions, activate the virtual environment and run:

```sh
./record-demo.sh all-web
```

Both batch commands accept `--output`.
Unavailable executable paths are reported as skipped; a failed capture does
not stop the remaining apps. A final summary lists results and output
directories. The command exits nonzero if any attempted recording fails
or none succeeds. Optional: `./record-demo.sh all --output /path/to/outputs`.

Results go to `outputs/<application>/<timestamp>/` on your computer. Each new run has a separate folder. For a different destination, add `--output /path/to/new-directory`.

The launcher starts Xvfb first and then an isolated D-Bus session so the file chooser appears **inside the virtual desktop**. The app runs with a disposable HOME and a private named JACK server. Do not interact with its file dialogs manually; the script generates original sounds and handles the interaction.

## ixi audio historical documentary

The separate `ixi-history` profile records the actual ixi website, its
historical news archives, the original instrument pages, the two founders'
artistic and research trajectories, David Bausola's early contribution, and the 2026 revival. English narration and optional EN/ES/IS/EU SRTs are exported. This is not included in
either `all` or `all-web`.

The history recorder supports the modern frameless ixi site and its older
frameset layout. It detects the content container, navigates directly to the
modern archive and instrument pages, and scrolls the actual content area.
The intro homepage cache is refreshed as `ixi-home-site-v2.mp4` after the
site migration; other valid cached app clips are reused. Temporary network
errors retry twice with bounded waits. The final two scenes reuse actual
browser screenshots saved during the earlier homepage and software visits,
so the closing does not depend on fresh network requests.

```sh
source .venv/bin/activate
./record-demo.sh ixi-history
# Optional explicit opt-in for a different version with background music:
./record-demo.sh ixi-history --soundtrack /path/to/your-music.wav
```

The history opens on the site for the first spoken sentence, then cuts rapidly through the available instrument details until around 30 seconds. It gives precedence to footage of active applications over long static website views, especially in the pauses between phrases. Real footage comes from the latest completed narrated horizontal app demos (full views and interface details), if available. To edit a new music-free narrated documentary without another capture:

```sh
./record-demo.sh ixi-history --montage
```

This produces a new upload-ready run in `outputs/ixi-history/` with four synchronized optional SRTs and updated YouTube metadata. Older music-free masters automatically receive the revised workshop and OSC sentences, the Txalaparta pronunciation correction where needed, and the David Bausola credit immediately after the founders sentence. Only the new sentence is synthesized for an already up-to-date 21-chapter master. Its measured duration is inserted at a quiet boundary, all later captions in EN/ES/IS/EU shift by the same integral frame count, and the old app footage and narration are reused. The new David Bausola credit shows real moving browser footage of the Digital Research Unit's [2002 residency archive](https://www.druh.co.uk/current.html), scrolling from its residency announcement to the original ixi illustrations and performance photograph. No separate title card is displayed, even for an already-expanded master that contains the former card. The DRU website capture is cached independently, picture only, and is the only new capture required when classic-app recording is disabled. If the DRU page cannot be captured, the montage refuses to reuse the former card. The source is not overwritten, and a master with this credit is never expanded twice. For an edit that uses only existing classic recordings, without launching any new capture, run:

```sh
IXI_CAPTURE_CLASSICS=0 ./record-demo.sh ixi-history --montage
```

This still requires the retained narration-only master, the existing clean modern-app clips and the local English Piper voice. The old website and recordings need not be recreated. A new documentary recorded from scratch includes the same credit, and its montage shows the original DRU website.

The running time is shortened by removing silent website-only returns entirely between application clips, trimming silent lead-ins and tails of narrated website sections, and keeping meaningful website views readable (at least 2.5 seconds where possible). Instruments enter just before their spoken chapter, and brief gaps between them are bridged with genuine footage. Short retained website views hold a real captured frame to prevent internal navigation flashes. The original narration, instrument footage and closing URL are preserved. After the opening sentence, individual instrument shots run roughly five to eleven seconds, with no repeated source footage and a much denser early instrument sequence. The historical focus is on classic SpinDrum, Lauki, grainBox, Slicer, Picker and Connector, with a moving excerpt from the original ixiQuarks video archive (not a simulation). Experimental diversions such as FunBoxes, Worms, Crystals, Viruses and micWorld are interspersed in shorter shots; then the modern 2026 instruments appear. Picker uses the port's own optional sonification; the ixiQuarks archival video contributes picture only. The owner-supplied Threnoscope illustration is shown when the instrument is mentioned, followed by the real published Sonic Writing book cover at its title. Thor's actual personal homepage at Sussex is shown in the following research chapter. The Threnoscope image is stored at `assets/history/threnoscope.webp` and is rendered locally even with online classic capture disabled; the entire image is centered on a matching white widescreen background without distortion or cropping. The first run captures missing classic footage locally using the same Xvfb/Chromium/Pulse stereo recorder, caching clips under `outputs/history-classics-windowed-v1/`. FishTank appears only in the Backyard/netlabel chapter, using its actual animated desktop demo (prefer the proximity-resonance listening scene before Share), not as background music; other Backyard experiments remain when the chapter allows. Modern Lauki appears once, with its classic version in the early sections. Modern clips prefer the newest recording with an audible clean `diagnostics/app-audio.m4a` (saved automatically with new landscape demos), or its own retained, duration-matched raw `capture.mkv`. If the newest picture has no usable clean sound, an older complete picture/audio pair is preferred. Instagram/Shorts portrait videos are excluded entirely; dedicated new short history clips have priority and retain the full landscape viewport (only Txalaparta has a verified mobile viewport). A final explicitly requested montage refuses missing or silent modern-instrument audio, instead of silently publishing picture-only scenes. Never mix audio from a narrated demo, even in a nominal SRT gap. Shots prefer actual audible passages; genuine stereo sound is mixed at an RMS target of -17 dBFS (peak capped at -5 dBFS), ducked by only 5 dB during the documentary's voice, with short fades and a modest 1.5 dB lift of the combined mix before its peak limiter. The website-only master contains no background soundtrack; actual instrument audio is the only sound besides narration. Missing clips are skipped and silent source audio is not replaced with fake sound. `IXI_HISTORY_DEMOS_ROOT` can point to another directory of existing demo runs. To use a local clone of the classic web ports rather than the online pages, set `IXI_CLASSIC_WEB_ROOT=/path/to/ixiaudio.github.io` (or its `classic-web-port` directory). Set `IXI_CAPTURE_CLASSICS=0` to reuse existing clips without fetching the classic pages. New history recordings also automatically use the montage when matching demos are available. History and classic web capture now use calibrated real browser viewports in normal windows rather than Chromium fullscreen, so browser ESC notifications are outside the recording. The older `outputs/history-classics/` cache is left untouched but not selected for new montages. The montage replaces the opening sentence's picture with a fresh Chromium page-compositor screenshot of the real homepage (browser chrome cannot appear in it), while retaining the original narration/audio. This repairs a prompt already baked into the first seconds of an older master without re-recording the history. SoundCrystals and Viruses populate real objects before recording and reject silent captures. SoundCrystals uses six separated, contrasting rotating crystals, a full-stage shot, and validates actual stage pixels twice per second across the captured clip (the coloured selector panel is excluded). Blank or obscured clips are not cached or used. Classic Lauki uses the original mixed `display1` pattern (ordered grid, displaced cluster and smaller blocks) with active sounds in both regions, never a fully aligned or randomized field. The modern Lauki cut prefers an earlier performance passage. Classic Slicer now captures targeted drags of the actual control nodes and individual boxes (`slicer-gestures-v2.mp4`); modern Slicer selects the timed grey/white-node gesture. Older cache files are retained but not selected. Chapter 8 is now ixi lang, not GrainBox; the latter is shown in relevant instrument chapters. The platform/formats sentence and website URL are reserved for the end of the freshly narrated documentary. Rerun `./record-demo.sh ixi-history --montage` with classic capture enabled to rebuild the edit from the retained master. If a clip cannot pass validation it is omitted rather than replaced by the old one. Each new history run and subsequent edit retains the unedited narrated master at `diagnostics/history-website-only.mp4` (normally a space-saving hard link) and the original four caption tracks at `diagnostics/history-base-*.srt`. The shortened delivery picture, audio and SRTs share a frame-accurate edit decision list; further montages always use the full-length master and its original subtitle timing. `--montage` selects that master or an older untouched documentary and can follow the source of a previous montage. You can also pass a specific original or a previous run directory: `./record-demo.sh ixi-history --montage /path/to/run`. If older automatic montages replaced their only original and no completed raw capture remains, record `./record-demo.sh ixi-history` once; subsequent montages can reuse the saved master. Never feed an already mixed montage back into the editor.

### Repair silent instrument excerpts and update the documentary

The documentary now explicitly mentions the many workshops at universities
and art institutions, and the OSC libraries/tools for Python, Pure Data
and SuperCollider that supported sonic and visual experiments. On a
music-free saved website master, `--montage` replaces **only those two
spoken sentences** (and the scene mentioning Txalaparta if its pronunciation
has not yet been corrected) with the established English Piper voice and adjusts
the four subtitle tracks. It does not record the website again or change
the other narration. If the new sentences cannot fit the original
intervals, the command explains that a fresh history master is needed.

```sh
source .venv/bin/activate
./record-demo.sh ixi-history --audio-status
./record-demo.sh ixi-history --refresh-audio
./record-demo.sh ixi-history --montage
```

The audio-status command checks the local sources before rendering. The
refresh command re-records **only** instruments which lack an audible,
verified clean source, using their short performance profiles and real
stereo capture, without narration or another finished social video.
These dedicated takes keep the full actual native window/browser viewport
in `outputs/history-clips/<app>/<run>/diagnostics/history-source.mkv`
and take priority in later edits. They do not overwrite existing demos.
To explicitly replace the source for any instrument, for example:

```sh
./record-demo.sh txalaparta --history-clip
./record-demo.sh slicer --history-clip
```

A configured executable or web URL is still required. Instagram/Shorts videos are exclusively for social use and are never selected.
If no clean landscape source exists, record a dedicated full-window take;
Txalaparta alone must be a verified mobile touch capture. No
narrated audio is imported from an app demo. Missing or silent modern
cutaways make an explicit montage fail with the required recapture
commands, rather than silently deliver picture-only shots.

`diagnostics/history-montage.json` reports the cut times, audio status and
mixed RMS of each instrument. Site/book shots and video-only archival
ixiQuarks are intentionally picture-only. The actual source sounds are
a little louder: -17 dBFS target RMS, -5 dBFS peak cap, 5 dB ducking
during speech, a 1.5 dB lift of the combined mix and a final peak limiter.
There is no background soundtrack. The documentary ends on the original
orange/white ixi logo against white with a flat black centred URL
(no outline, shadow or website), for the final spoken URL scene and at
least five seconds. The logo card does not require network access or a
fresh website capture. Other demo and portrait layouts are unchanged.

### Updated history narration and archival picture assets

The English synthesizer speaks the name Enrike as `En-dee-keh`; written
captions keep the actual spelling. The 21-scene script now puts the
availability/platform sentence immediately before the final URL. These
are changes to the narrated master, so **record once with the new script**
rather than just using `--montage`, which deliberately preserves the
existing speech and its original order:

```sh
source .venv/bin/activate
python -m pip install yt-dlp    # optional, only for the owner's ixiQuarks video-only archive
IXI_CAPTURE_CLASSICS=1 ./record-demo.sh ixi-history
```

### Record the real ixiQuarks in SuperCollider

If the original ixiQuarks is running locally, prefer a new 25–40 second
performance showing moving instruments and their genuine stereo sound.
Arrange the windows, then on X11 run:

```sh
./record-ixiquarks.sh
```

Select a region if `slop` is installed; otherwise the script records the
whole X11 desktop. It captures the current default Pulse/PipeWire output
monitor (not the microphone). Minimize the terminal during the five-second
countdown. The recording is saved locally in `outputs/history-ixiquarks-local/`.
A silent capture is retained as a diagnostic but not selected automatically.
Use `IXI_IXIQUARKS_AUDIO_SOURCE` to select a different output monitor if needed;
`./record-ixiquarks.sh --help` gives the optional capture rectangle setting.

On Wayland, or if you prefer OBS, record the same clean stereo performance
and save the MKV/MP4 in that directory. Alternatively supply it explicitly:

```sh
IXI_HISTORY_IXIQUARKS_VIDEO=/path/to/your/ixiquarks-video.mkv ./record-demo.sh ixi-history --montage
```

For the default recording directory, simply run
`./record-demo.sh ixi-history --montage`. The newest local recording is
automatically prepared and takes priority over the YouTube archive; the
same source picture and clean stereo audio are used in sync. The cache
`ixiquarks-local-performance-v1.mp4` is refreshed whenever the source changes.
Only genuine moving and audible sections are selected. Do not speak or
play unrelated desktop audio during the local recording. A source without
an audio stream can still be imported as picture-only, with an explicit
warning.

Without local footage, the real [ixiQuarks demo archive](https://www.ixi-audio.net/content/download/ixiquarks/videos.html)
(Predators or Gridder) is the fallback, using strictly video-only formats
from the owner's uploads; audio is never downloaded from YouTube.
All recordings preserve the display aspect ratio, with a neutral 1080p
matte and maximum 2x enlargement. Source and display dimensions are logged.

The actual Sonic Writing cover
is fetched as a still; `IXI_HISTORY_SONIC_COVER=/path/to/cover.jpg` supplies
an authorized local copy if needed. No invented footage or still
ixiQuarks screenshot substitutes for a failed moving-video capture.
The caches `ixiquarks-motion-inset-v3.mp4`, `sonic-writing-cover.mp4` and
`slicer-gestures-v2.mp4` replace only the respective affected shots, and
the first two carry source/timing JSON alongside them. The updated archive
framing needs only `IXI_CAPTURE_CLASSICS=1 ./record-demo.sh ixi-history --montage`
with an existing completed master; it does not regenerate the speech. If you want to
replace an already prepared book cover with your local version, move its cache
file aside first; new local ixiQuarks recordings refresh automatically. When a soundtrack is chosen from a completed narrated
demo, the documentary uses its clean `diagnostics/app-audio.m4a` or
rejects it; it cannot replay that demo's closing voice.

By default the documentary has **no background soundtrack**. The website-only
master discards browser audio and contains only the synthesized narration;
the montage mixes genuine app sound from the matching clean recordings.
Quiet website passages and a silent tail after the spoken URL are intentional.
The final spoken URL is still independently checked for audible narration.
No FishTank ambient audio is created or selected automatically. An explicit
`--soundtrack /path/to/local.wav` is an opt-in for a different version only;
the old `IXI_HISTORY_SOUNDTRACK` environment variable is no longer inherited.
The separate `fishtank-ambient` profile and other applications are unchanged.

The old narrated website masters already contain the previous soundtrack
and the desktop Txalaparta browser shot. Record **one new** history master:
`IXI_CAPTURE_CLASSICS=1 ./record-demo.sh ixi-history`. Future `--montage`
runs reuse this music-free master without recording the website again.
The actual Txalaparta app appears only in a verified portrait, touch-enabled
mobile-browser clip; if that clip is missing, record `./record-demo.sh txalaparta`.
The historical research page, which is not the live desktop app, remains in
the biography section. Historical sources are listed in the YouTube description.

## Output

- `<App>-demo-hybrid.mp4`: 1080p video, actual stereo output, English narration over the full-height app image (except Txalaparta, which has no narration) and real stereo instrument audio. No explanatory subtitles are burned into horizontal videos. A visible www.ixi-audio.net URL appears for the final five seconds. The whole interface is kept at its original aspect ratio.
- `<App>-demo-en.srt`, `-es.srt`, `-is.srt`, `-eu.srt`: selectable subtitles in English, Spanish, Icelandic and Basque with shared timestamps.
- `YouTube.txt`: title and description.
- `thumbnail-preview.jpg`: real frame from the video.
- `diagnostics/`: scene screenshots, media checks, logs and native session proof. If a late scene fails, existing real footage is retained as `diagnostics/partial-capture.mkv` and the traceback as `diagnostics/error.txt`. A partial capture is not the final MP4 and has no fixed captions. Do not upload it. An encoded video that fails validation stays in `diagnostics/unvalidated-hybrid.mp4` instead of receiving the final delivery name. The `scene-audio.json` (or `scene-audio-partial.json` on failed captures) lists measured mean and peak dBFS per caption/scene for locating audible or silent sections.

Upload only the hybrid MP4, the selected language tracks and optional thumbnail to your own YouTube channel, initially Private (or Unlisted when uploading manually). The visible closing URL, narration mix and non-silent outro audio are checked automatically; review the video, stereo sound and translations before publishing. The exact positioning of player subtitles depends on the viewer's selected font size and position.

To convert an earlier clean video from the initial Lauki recorder without recording again:

```sh
./record-demo.sh --hybrid-from /path/to/Lauki-demo.mp4
```

Keep the original SRT files next to it. Audio is copied unchanged, the original video is retained, and the hybrid output is saved alongside it.

## Experimental full-height landscape subtitles

Try the alternative layout on a completed horizontal recording, without
recording the instrument again:

```sh
./record-demo.sh clinamen --overlay-preview
# Or choose an exact previously rendered hybrid MP4:
./record-demo.sh clinamen --overlay-preview /path/to/Clinamen-demo-hybrid.mp4
```

The preview removes the original dark caption band, enlarges the actual
recorded app from 854 to 1080 pixels tall (26% taller), and overlays the same
permanent subtitles with white outlined text over the picture. Side margins
remain where required by the app's aspect ratio. There is no separate bottom
strip. The four original SRTs still match the full video's times. No crop
of a wider-than-16:9 interface is accepted by this test. Audio is copied
bit-for-bit, preserving the original loudness and ending fade. The existing
video is not overwritten; the result is named `<App>-demo-overlay-preview.mp4`
and is not automatically selected by the YouTube uploader. This is a
second-generation preview of the already encoded image, not a fresh master.
Historical preview commands remain available for old band-layout sources. New landscape recordings use the narrated layout below; portrait formats are unchanged.

For **one subtitle language at a time**, use the selectable version instead:

```sh
./record-demo.sh clinamen --overlay-selectable
```

This produces `<App>-demo-overlay-selectable.mp4` from the same existing
hybrid master, without recording again or burning in any caption. It embeds
English, Spanish, Icelandic and Basque as separate MP4 subtitle tracks
(default English, Basque for Txalaparta). Select one track or disable all
in VLC. Player settings may override the default and control the appearance.
The original SRTs are preserved for uploading as separate YouTube captions.
Neither preview is automatically selected for upload. Use the selectable
version if viewers should see only their chosen translation; the permanent
English version cannot hide captions when another language is enabled.

For a preview of the earlier separated layout from an old recording, use `./record-demo.sh clinamen --overlay-separated`.
It produces `<App>-demo-overlay-separated.mp4` with permanent English (or
Euskara for Txalaparta) raised to 204 pixels above the bottom of the full-height
1080p picture. This leaves the lower area of the actual app available for
player translations, with no opaque band. This spacing targets ordinary
two-line YouTube captions; unusually large or repositioned player captions
may still overlap. The original four SRTs are preserved. No upload occurs; the normal new-recording default now uses the narrated layout.

## Upgrade existing landscape recordings without capturing again

The commands in this section convert the older band layout to the historical separated-caption layout. They do not produce the current narrated, caption-free master.
The original raw footage is fitted inside 1920×1080 without distortion or
cropping, and the permanent primary subtitles are drawn over the interface.
Vertical videos are unchanged.

To convert earlier completed band-layout videos, keeping every original file:

```sh
./record-demo.sh clinamen --upgrade-layout
./record-demo.sh all --upgrade-layout
./record-demo.sh all-web --upgrade-layout
# Or specify a particular old original hybrid MP4:
./record-demo.sh slicer --upgrade-layout /path/to/Slicer-demo-hybrid.mp4
```

This produces a new timestamped `-upgraded` run with a canonical hybrid MP4,
four SRTs, YouTube metadata, a new thumbnail and the layout diagnostic marker.
The old audio stream is copied bit-for-bit; the earlier video and upload
receipts are retained. The second-generation image cannot recover the detail
lost by the earlier 854px encode; fresh capture gives best quality. Older
videos that would require cropping interface content are rejected. The
batch skips missing or already-upgraded runs. No video is uploaded by this
command. The uploader can select the new completed run; if the old version
was already uploaded, uploading this new file creates a separate video.
Always use `--dry-run` first and review it before uploading.

The original primary-language SRT remains available locally, even though
that language is already visible. For a permanent-caption video, choose
only the three translations when manually adding optional YouTube tracks
if you want to avoid showing the same language twice. For new and upgraded
landscape runs, the uploader does this automatically (the four local SRTs
are still mandatory). Old runs and portrait uploads keep their existing behavior.

## Optional: upload a finished demo to YouTube

The uploader is entirely separate from recording. It is never invoked by
`record-demo.sh`, `all`, `all-web`, or recovery. It **only uploads private
videos**, never changes their visibility, and never notifies subscribers.
You review and publish them yourself in YouTube Studio.

### One-time OAuth configuration (on your computer)

1. In [Google Cloud Console](https://console.cloud.google.com/), create a
   project and enable the
   [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com).
2. In Google Auth Platform, configure the OAuth consent screen (Branding,
   Audience, Data Access). For an external app in testing, add the Google
   account that manages the ixi audio channel as a test user. The uploader
   requests the `youtube.force-ssl` scope, which YouTube requires for uploading
   captions and playlist changes. Do not share the credentials.
3. Create an OAuth client ID of type **Desktop app** (not Web application),
   download the JSON file, and save it locally as
   `~/.config/ixi-demo-recorder/youtube/client_secret.json`:

   ```sh
   mkdir -p ~/.config/ixi-demo-recorder/youtube
   chmod 700 ~/.config/ixi-demo-recorder/youtube
   # Copy the downloaded file to this exact name (adjust the source path):
   cp ~/Downloads/client_secret_XXXX.json ~/.config/ixi-demo-recorder/youtube/client_secret.json
   chmod 600 ~/.config/ixi-demo-recorder/youtube/client_secret.json
   ```

   If `XDG_CONFIG_HOME` is set, the uploader uses that directory instead of
   `~/.config`; override with `--config-dir` if needed.

4. Activate the existing web recorder virtual environment (or create one
   if needed) and install the optional dependencies:

   ```sh
   python3 -m venv .venv   # only if it does not exist
   source .venv/bin/activate
   python -m pip install -r requirements-youtube.txt
   ```

5. The first upload opens the Google OAuth consent page in your normal
   browser. Select the **ixi audio channel**. The terminal prints the
   authorized channel name and ID and requires explicit confirmation.
   The channel ID is then pinned to prevent subsequent accidental uploads
   to a personal or different channel. The token is stored locally with
   restricted permissions and refreshed when possible. A Google testing
   OAuth configuration may require renewed consent periodically.

### Local publication packages (manual upload)

For new completed horizontal recordings, recovered recordings, layout upgrades
and history montages, the recorder automatically creates a separate package in
`outputs/publication/<application>/`. Use **only this directory** when manually
uploading that version to YouTube:

- the final horizontal MP4, its four EN/ES/IS/EU SRTs, thumbnail and `YouTube.txt`
- `render.json` with the original run path, duration and SHA-256 file hashes

Each update replaces the complete generated package, not individual files.
The original timestamped runs and their diagnostics remain untouched.
The script checks video dimensions, stereo audio, caption bounds and identical
timings across all four languages. Missing or invalid files prevent replacement;
there is no fallback to another render's subtitles. Portrait/Instagram, raw
history clips, and narration/overlay previews are never staged automatically.
A custom `--output` recording also stages its package in the project's
`outputs/publication/`.

Prepare existing recordings without re-recording, OAuth or network access:

```sh
python3 prepare_publication.py
# One app, latest completed render:
python3 prepare_publication.py slicer
# If YouTube actually has an older version, choose the exact matching run:
python3 prepare_publication.py slicer --run 20261228-070352
```

The default command prepares the nine current instrument demos and the history
documentary. An incomplete or missing app is reported without replacing its
previous package. Keep this folder for generated files only; any additional files
prevent automatic replacement. Never use a package as evidence that its video
or SRTs were actually published on YouTube. This process does not upload or
change anything on YouTube.

### Compare local subtitle versions (no account access)

```sh
python3 audit_subtitles.py
```

This read-only audit checks the four SRTs adjacent to every completed horizontal application demo in `outputs/`. It excludes the history documentary, raw history clips and social portrait videos. It reports exact subtitle matches, changed text or segmentation, and the maximum start/end timing shift in each language, along with render folder names and MP4 durations. The newest run is the comparison reference, not a claim that it was the video uploaded on YouTube. Once the actual published render is identified, use `python3 audit_subtitles.py --app lauki --reference lauki=RUN_FOLDER` to compare with that exact run. The report never connects to YouTube, asks for credentials, modifies files, or uploads anything.

### Use

To check the latest completed horizontal recording without any network,
OAuth, or upload:

```sh
./upload-youtube.sh clinamen --dry-run
```

When the plan is correct:

```sh
./upload-youtube.sh clinamen
./upload-youtube.sh clinamen --vertical
./upload-youtube.sh ixilang
```

Use the specific run folder (including old/custom output locations) instead
of the latest recording if desired:

```sh
./upload-youtube.sh clinamen --folder /path/to/finished/run --dry-run
./upload-youtube.sh clinamen --folder /path/to/finished/run
```

For unattended invocation, `--yes` skips the confirmation only after the
channel has been confirmed and pinned. No bulk upload or publication is
triggered by the recording batches.

The script validates the final MP4 dimensions and stereo audio and reads
the title/description from `YouTube.txt`, the JPEG thumbnail, and the four
SRTs alongside the horizontal MP4 (or Txalaparta portrait). Standard shorts
have no subtitle uploads. It assigns category Music, English (Euskara for
Txalaparta), and marks the general-audience instrument demos not made for
kids. The caption language and track names are set automatically.

### Using another channel

Keep the original OAuth config separate. Create a second private directory containing a copy of the existing `client_secret.json`, but no token or pinned channel configuration, then use `--config-dir /path/to/second/config`. On the first upload select the new channel and verify its name/ID before confirming. For a recording already uploaded to a different channel, use a separate copy of the run directory without its old channel-specific `youtube-upload.json` receipt; retain the original receipt and upload ledger. Uploads remain private.

### Playlist and retries

Create a playlist once in Studio, and copy its ID (the `list=` value from
its URL). Pass `--playlist PLAYLIST_ID` or add
`"playlist_id": "PLAYLIST_ID"` to the local
`~/.config/ixi-demo-recorder/youtube/config.json` (preserve its existing
`channel_id`). Without a playlist configured the uploader skips that step.
It verifies that the playlist belongs to the authorized channel and never
adds the same video twice.

Before a new upload it also checks the most recent 150 channel uploads for
matching titles (use `--allow-same-title` only for an intentional new version).
The uploader keeps an atomic local SHA-256/channel ledger and a
`youtube-upload.json` receipt in each recording folder. Rerunning the same
command after metadata failure uses the existing YouTube ID, skips existing
caption languages and playlist entries, and retries unfinished metadata.
Shorts thumbnails may require YouTube to finish processing; if they are
not ready after two minutes, rerun later. The script prints the Studio edit
URL. If a video has already been made public or unlisted manually, the
uploader leaves it unchanged.

If interrupted before receiving a video ID, the upload is marked pending.
**Check Studio first**: if the private video exists, run the same command
with `--adopt-video-id VIDEO_ID`; if you confirmed it does not exist, use
`--retry-pending` and confirm again. The script never blindly resends an
uncertain upload. You can also adopt a private manually uploaded video with
matching title and channel to complete its remaining metadata.

Credentials, tokens, receipts and media stay on your machine, never in Git.
No credentials are required for `--dry-run`. The optional uploader tests
are offline: `python3 -m unittest discover -s tests -p 'test_upload_youtube.py'`.


## Audio loudness

Fresh videos are automatically measured in a first FFmpeg pass (after the
1.5-second final fade), then encoded in a second pass with a constant gain
applied equally to both channels. The target is **-16 LUFS integrated**, with
a verified maximum of **-1 dBTP** in the encoded audio. No limiter,
compression or channel balancing is applied. The gain is constrained by
-2 dBTP pre-encode headroom and +24 dB maximum boost; high-crest-factor or
very quiet recordings may therefore finish below the target. Native audio
and the outro are checked for silence and possible clipping before gain
is applied. The final AAC is measured again, and a true-peak failure prevents
delivery. See `diagnostics/loudness.json` for the before/after LUFS, dBTP,
loudness range and gain.

If you already recorded a finished MP4, you do not need to record again:

```sh
./record-demo.sh --normalize-video /path/to/SpinDrum-demo-hybrid.mp4
```

This saves a separate `SpinDrum-demo-hybrid-normalized.mp4` beside the
original, plus its loudness report. It copies the video stream unchanged
(including the fixed English captions), retains the existing audio fade
and SRTs, and only re-encodes the stereo audio. The original MP4 is never
overwritten. The separate `--hybrid-from` conversion continues to
copy audio unchanged by design; normalize that result afterward if needed.

## Structure

```
record-demo.sh           Linux launcher
record_demo.py           Command line and profile registry
engine/util.py           Commands, timeouts, generated test samples
engine/recorder.py       Shared virtual desktop, JACK, GUI input, capture, checks
engine/captions.py       UTF-8 SRT, fixed English, hybrid video encoding
engine/audio.py          Two-pass loudness measurement, fixed gain and verification
apps/lauki_current.py     Updated spatial performance profile
apps/lauki.py            Original Lauki scenes, controls, translations
apps/slicer.py           Slicer scenes, controls, translations
apps/spindrum_v03.py     SpinDrum 0.3.0 scenes, controls, translations
apps/spindrum.py         SpinDrum 0.2.0 compatibility profile and sample fixtures
apps/stocksynth_current.py StockSynth current spatial microphone performance
apps/stocksynth.py       StockSynth v0.2.1 compatibility profile and sample fixtures
apps/grainbox.py         GrainBox two-space granular performance
apps/_native.py          Shared native session/audio proof helpers for the new profiles
storyboards/            Multilingual editorial storyboards
config.example.json      Template for local executable paths
```

Add new applications as independent profiles using the shared Recorder class and register them in record_demo.py. Each provides descriptive translations, geometry, sample/session setup and a storyboard. Keep all app-specific positions in the profile. A new app or updated UI requires a local native rehearsal and validation, even if the offline tests pass.

```sh
./record-demo.sh --self-test
./record-demo.sh slicer --self-test
```

The tests cover deterministic sample generation, native session schemas, control bounds, translated scene coverage, synchronized SRT files and English caption generation. They do not prove that the native GUI interaction or audio capture works. No recording is made by the tests.



## Short portrait demos (Instagram Reels / YouTube Shorts)

Use the same executables, local configuration and optional web environment as
the full demo, with the additional flag `--vertical`:

```sh
./record-demo.sh lauki --vertical
./record-demo.sh spindrum /path/to/SpinDrum --vertical
./record-demo.sh all --vertical
./record-demo.sh all-web --vertical
./record-demo.sh ixilang --vertical
./record-demo.sh clinamen /path/to/Standalone/Clinamen --vertical
./record-demo.sh --vertical --self-test
```

The native batch includes Lauki, Slicer, SpinDrum, StockSynth, GrainBox and
Clinamen. The web batch includes FishTank, Txalaparta and ixi lang. The HTML
`clinamen-web` portrait profile is available separately. Other legacy
versions, the history documentary and the ambient soundtrack do not have portrait profiles.

Each short profile performs a different, characteristic musical gesture in
roughly 30–45 seconds (actual times depend on the app and machine).
The sound begins with the performance, not with a separate introductory title
card. Capture still uses the real GUI and stereo JACK or the browser's
isolated Pulse/PipeWire sink.

The other portrait videos use an exact 9:16 crop of the original captured pixels,
filling the entire 1080×1920 image without margins, bands or stretching.
The camera pans across the field and follows real control gestures; the
capture itself is not altered. The horizontal sides of landscape interfaces
may be intentionally cropped. Txalaparta instead uses a 390×650 mobile viewport, scaled to 1080×1800
without cropping, leaving only 120px for the permanent Basque subtitles. Camera keyframes are saved in
diagnostics and reused during recovery.

For the other instruments, only the original ixi audio logo and instrument name are overlaid at the
start and end; the website appears in the final four seconds. No explanatory
subtitles are burned into Reels/Shorts, and no SRTs are delivered alongside
them. The four internal timed scene tracks remain in diagnostics for
recovery. Txalaparta is the exception: it is a more explanatory mobile
demo (around one minute) with short Basque subtitles in the bottom strip
and four optional SRTs. Its original interface already contains the
ixi logo; no extra title is placed over the controls. The landscape videos
retain their original permanent and selectable subtitles.

Outputs default to `outputs/vertical/APP/TIMESTAMP/`, separately from the
normal horizontal recordings. Each run produces a 1080×1920 MP4 named
`APP-vertical.mp4`, social caption in `Instagram.txt`, Shorts metadata in
`YouTube.txt`, and a portrait `thumbnail-preview.jpg`.
The common loudness/true-peak checks, stereo verification and 1.5-second
audio fade are retained. The short format does not open file/session dialogs
during recording. No assets are uploaded or published.

To recover a complete portrait capture from a render failure:

```sh
./record-demo.sh lauki --vertical --recover
```

The normal horizontal command, directory and recovery remain unchanged.
The new code lives in `apps/vertical.py` and `engine/vertical.py`. The
offline self-tests check samples, internal cues and branding without subtitle overlays;
a live rehearsal on Ubuntu Studio is still necessary.




### Instagram photo carousels

Every new vertical recording also exports 4–5 curated detail photographs
as high-quality 1080×1350 (4:5) JPEGs in its `instagram-stills/` folder.
Photo selections are instrument-specific and follow the recorded camera
and actual control gestures. They use the original clean captured frames,
without added logo, subtitles or text, before the raw recording is removed.
The video itself is unchanged.

To make a carousel from an existing full-screen vertical video without
recording again (for example a previously recorded FishTank):

```sh
./record-demo.sh fishtank --stills-from
./record-demo.sh lauki --stills-from /path/to/Lauki-vertical.mp4
```

This fallback uses the finished video together with its original diagnostics
and avoids the first/last branding scenes (or removes Txalaparta’s lower
subtitle strip). It cannot recover parts of the
interface already cropped out of that MP4. Images will be saved alongside
the video; existing carousels are not overwritten. New recordings produce
the wider, clean-source photo crops automatically.

### Original full-interface screenshots (ZIP)

For press, social posts or the website, export the original lossless PNG
scene screenshots instead of thumbnails or frames from the compressed MP4.
This works with existing completed recordings; it does not start the apps,
synthesize speech or render video:

```sh
python3 export_screenshots.py
# Optional: select apps or use a custom recording directory
python3 export_screenshots.py --apps lauki slicer clinamen
python3 export_screenshots.py --root /path/to/outputs --output /path/to/ixi-screenshots.zip
```

The default ZIP is timestamped in `outputs/` and contains up to four curated
screenshots per current instrument (six native and three web), organized by
app, plus a manifest with the source run, original resolution and crop.
It considers both landscape and portrait recordings, prioritizing those
with the most selected scenes, then the newest. The whole interface is
preserved, without video branding, caption overlays, a JPEG conversion or
artificial enlargement. Exact duplicate PNGs are omitted. New recordings
store the exact native window/browser viewport rectangle; older mobile
captures use their saved calibration. Older native captures without
geometry keep their original X11 desktop PNGs (possibly with margins)
rather than guessing or cutting off controls. Resolution is limited to the
actual recorded display; the script cannot recover detail not present in
the original PNG. Missing apps are reported (nonzero exit status), while
available apps still form a ZIP. Review the selected images visually.
The ZIP and all source media remain local; existing ZIPs are never overwritten.



For Txalaparta's portrait demo, the recorder reserves 12 dB of constant
headroom at the combined browser playback output before recording (the
virtual player is independent of the app's visible Vol control). This
preserves the relative player/machine levels and detector behaviour;
normalization and the normal clipping checks remain active.


## Optional voice narration experiment

This standalone command does not change the regular recorder, short videos or YouTube uploader. Install Piper in your existing Python virtual environment (free local synthesis, initial voice download requires the internet):

```sh
python -m pip install piper-tts
mkdir -p "$HOME/.local/share/ixi-demo-recorder/voices"
python -m piper_tts.download_voices --data-dir "$HOME/.local/share/ixi-demo-recorder/voices" en_GB-alba-medium
./narrate-demo.sh clinamen
```

If using an older Piper release, use `python -m piper.download_voices` instead of `piper_tts.download_voices`. See [Piper CLI docs](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md).
The first command to render selects the latest completed horizontal hybrid and its English SRT. The result `Clinamen-demo-voice-preview.mp4` retains the exact video stream, mixes centered speech and stereo instrument audio, and ducks the instrument by 6 dB only around spoken cues (100 ms attack, 350 ms recovery). The final existing audio fade is retained. The source MP4, all SRTs, and upload receipts are untouched. The preview is never chosen automatically by the uploader.

Select a specific hybrid or permanent-caption overlay-preview file, another voice, or a more conservative attenuation using `--video`, `--model`, `--duck-db 4`, and `--output`. For Txalaparta the default is HiTZ StyleTTS2 Maider; for another language provide a suitable local model explicitly with `--model` and `--language`. Speech is started in each recorded cue, tempo-adjusted only when necessary (default maximum 1.35×); if a phrase cannot fit, the conversion stops rather than truncating it. Test voice pronunciation, mix and pacing before adopting it.


### Recover a completed music-free ixi-history capture

If a complete new history capture reached the rendering phase but failed,
or the internet disconnected during scene 20 or 21 after the first 19 were
completed, run:

```sh
./record-demo.sh ixi-history --recover
```

This reuses the saved picture and timing without re-recording; browser or
previous soundtrack audio is discarded by default. For a late network
failure it preserves the first 19 recorded chapters and reconstructs only
the closing two from stills of the real software page and homepage in
chapters 15 and 14. It requires the exact recorded timing diagnostics
(partial SRT, partial-cues JSON or scene-audio-partial JSON) and the music-free
capture policy. The original partial MKV is never overwritten; the recovered
raw video and provenance report are saved under diagnostics. A silent website tail
after the last spoken URL is intentional, but the final spoken words must
be audible. Pre-policy captures must be recorded once again because they
may include the desktop Txalaparta app. The original raw capture stays intact.


## Current horizontal format: selectable subtitles, narration except Txalaparta

All new landscape demos (including ixi-history) use Alba (`en_GB-alba-medium`) in English, **except Txalaparta**, which uses only its real stereo instrument sound. No explanatory text is burned into the video. Only the canonical URL `www.ixi-audio.net` appears over the final five seconds. Four translated SRTs follow the actual voice for narrated demos and the recorded scenes for Txalaparta. All are optional tracks. Vertical demos, including Txalaparta's existing short, are unchanged.

Install the English voice once in your existing virtual environment:

```sh
python -m pip install piper-tts huggingface_hub
./setup-voices.sh --english-only
```

This downloads models outside the repository; local inference subsequently uses no API. Alba can be overridden with `IXI_ENGLISH_VOICE_MODEL`. No Basque speech model is required for recording Txalaparta.

```sh
./record-demo.sh all
./record-demo.sh all-web
./record-demo.sh ixi-history
```

For narrated demos, the recorder synthesizes the script before starting capture, then extends a scene if it is too short for natural-speed speech. The voice is mixed after capture with smooth instrument ducking. Source stereo sound, final fade, four SRTs and metadata are retained. The final SRTs follow the spoken intervals for narrated apps; Txalaparta retains the scene timings. The scene timings remain in diagnostics if recovery is needed. A previously burned subtitle cannot be cleanly removed from full-height video: record again for this format. Historical overlay previews/conversions remain separate and do not provide this new format. No upload is performed automatically.

### Txalaparta: remove voiceover from an existing recording

```sh
./record-demo.sh txalaparta --no-voiceover
```

This reuses the latest completed landscape video, copies its exact encoded
picture, and replaces the mixed soundtrack with the same run's verified clean
`diagnostics/app-audio.m4a` or retained duration-matched raw capture. It restores
the original scene subtitle intervals if the matching scene diagnostics exist;
otherwise the existing synchronized delivery SRTs are retained. The original
run stays intact and a new package appears in `outputs/publication/txalaparta/`.
No new capture, voice synthesis or automatic upload is performed. If the clean
sound was not retained, the command refuses to use the narrated mix; record
one new demo instead:

```sh
./record-demo.sh txalaparta
```

The existing Basque voice tools (`setup-styletts.sh`, `styletts-demo.sh`,
`export_txalaparta_voice.py`, or explicit `narrate-demo.sh txalaparta` previews)
are still available for experimentation, but production recording and recovery
no longer invoke them.
