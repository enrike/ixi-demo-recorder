# ixi demo recorder — handoff (2026-12-23)

## Goal and constraints

Make authentic native standalone application demos on the user's Ubuntu Studio
computer, recording the real GUI and real stereo sound. Keep the application
source repositories unchanged. This common repository stores recorder code,
documentation, storyboards and translations only. Generated captures, samples,
diagnostic files, local executable paths and videos stay local; do not publish
anything to YouTube automatically. The user may explicitly invoke the separate private-upload helper and reviews/publishes results to @ixiaudio manually.

The deliverable for each demo is a 1920x1080 hybrid MP4 with permanent English
subtitles below the app and room below that for optional YouTube captions.
Provide matching UTF-8 SRT tracks in English, Spanish, Icelandic, and Basque,
a title/description, and a real thumbnail preview. Start with an explanation
of ixi audio; close with Windows, macOS and Linux availability as standalone
and plug-ins (VST3, LV2, AU on macOS; formats vary by platform), and the ixi URL.
Keep the audio playing through the outro with the short final fade.

## Editorial direction (2026-12-26)

The owner explicitly prefers musical demonstrations over exhaustive interface tours.
Follow the [editorial approach in README.md](README.md#editorial-approach-the-personality-of-each-instrument) for new and revised storyboards: foreground each instrument's unique sonic personality and musical possibilities, allow time to listen, and demonstrate only controls that meaningfully support those examples. This is a general instruction, not limited to Slicer and GrainBox.

## Current state

- Lauki v0.3.2: original recorder was run successfully by the user. Recheck
  the migrated common recorder eventually.
- Slicer v0.4.1: first local capture (binary from code-review-fixes) ran to
  the save-session scene at ~1:45 and failed its assertion. Saved JSON showed
  layerCount=1, not the intended 6. The three control nodes moved, reverse
  was enabled, region changed, and rec-001.wav was added and active. The
  user reported silence towards the end. The file partial-capture.mkv is
  the intermediate capture from the failed run, not the subtitled final MP4.
  The JUCE popup does not support Home as a reliable first-item command.
  The recorder now tries mouse selection based on the actual X11 popup bounds,
  with closed-combo keyboard navigation as fallback. It records screenshots
  of the menus and checks the resampled WAV's peak, so a silent resample
  fails explicitly. This correction still needs a native local run.
- SpinDrum v0.2.0: new profile, offline tested, not yet native tested.
  The user specifically wants non-square, strange polyrhythms: 3 hits over 4
  beats, 5 over 3 changing to 5 over 6, 7 over 5, phase shifts, pitch and stereo
  movement, reversed regions, resampling, then 4 over 7. Use original generated
  percussive sounds. The new combo selector is used for turn and sampling source.
- Common engine: Xvfb then isolated D-Bus (order important for chooser),
  named dummy JACK server, native JUCE GUI via xdotool, FFmpeg video and stereo
  JACK audio. Audio stack is not reconfigured. All five profiles pass offline
  tests; synthetic encoding verified fixed English caption pixels. A finished
  video has a successful caption check and non-silent outro check.
  Native capture is the remaining verification, not implied by offline tests.
- Failed runs retain diagnostics/partial-capture.mkv, SRTs, scene screenshots,
  logs and error.txt. Unvalidated encoded MP4s stay in diagnostics/ until all
  checks pass. Per-scene audio levels (mean/peak dBFS) are recorded in
  scene-audio.json or scene-audio-partial.json, useful for identifying the
  onset of silence. Offline tests and synthetic FFmpeg silence detection and
  a mocked delivery gate passed; no new native recordings were run.
  Do not deliver a failed capture as a final demo.

- Audio normalization: new captures measure final-faded source audio and
  apply a single stereo gain in the encode pass, targeting -16 LUFS and
  maximum -1 dBTP after AAC. Pre-encode peak headroom and maximum +24 dB
  gain protect the original dynamics; no compressor or limiter. Raw audio
  checks guard against normalizing a silent/clipped capture. The existing
  `--normalize-video` mode can correct finished MP4s without re-encoding
  the video; original files and SRTs remain untouched. Tested on synthetic
  stereo media (-35.3 to -16.0 LUFS, -13.5 dBTP), with final fade, baked
  captions and stereo confirmed; the existing-video path preserved its
  video bitstream. Native audio still requires the user's rehearsal.

- StockSynth v0.2.1 and GrainBox v0.1.0: implemented independent native
  profiles, calibrated against those exact source tags. StockSynth imports
  sixteen sound boxes with four original textures, loads a fifth sample
  on-screen, explores microphone movement, range, modes, harmonic grid,
  auto movement and output resampling. GrainBox imports two source sounds
  and performs granular position/duration/density/rate, random modulation,
  stereo and reverb, then two-space output resampling. Each verifies native
  saved session structure, assigned recorded sample, control movement and
  non-silent stereo Rec WAV. All five profiles pass offline tests, including
  all four caption tracks. The storyboards now include restored full caption
  text and the executable profile links. StockSynth native recording succeeded on the user's Ubuntu Studio on
  2026-12-22 after changing session export to accept the native suggested
  filename. Grid/source menus selected, non-silent resampled peak -21.1 dB,
  native saved-session assertions and stereo Rec WAV checks passed; fixed
  English caption pixels verified. Finished hybrid and four SRTs generated.
  Recorded audio normalized from -33.1 to -17.9 LUFS, true peak -2.0 dBTP,
  +15.2 dB fixed gain, limited by peak headroom. The user found the earlier
  partial audio good; review the finished video before publication. D-Bus
  and portal warnings did not prevent successful export. GrainBox's native
  recording remains pending.

- Common closing caption now names the three platforms and all plug-in
  formats, with matching Spanish, Icelandic and Basque translations. The
  format scene holds seven seconds. Existing baked MP4s are not changed.
- `./record-demo.sh all` processes all configured executable profiles
  sequentially, skips missing binaries, continues after failures and prints
  a result summary. Five offline tests and mocked batch sequencing passed;
  the new two-line caption fits in the rendered English band. Native batch
  capture remains to be tested on the user's machine.

## Next steps

1. On user's computer, inside this repo, run `git pull --ff-only` and
   `./record-demo.sh --self-test`.
2. Run `./record-demo.sh slicer /path/to/Standalone/Slicer`. The user can set
   config.local.json for shorter commands. If it fails, get error.txt and
   relevant diagnostics: saved-session.json, menu-layers.png,
   menu-layers-selected.png, menu-source.png, menu-source-selected.png,
   resample-volume.txt, scene-audio-partial.json, 99-failure.png, ffmpeg-capture.log. Do not remove
   checks just to claim success; inspect the actual state. The mouse popup
   selector is source-informed but needs native verification. If the sampling
   source was wrong, correct it; do not replace actual audio with fake music.
3. Review the final Slicer hybrid MP4's picture, audio and captions. If all
   good, do the first SpinDrum local run:
   `./record-demo.sh spindrum /path/to/Standalone/SpinDrum`. Verify real spins
   have the different turn lengths and the resampled sound, and audio is
   present. Adjust scene controls against the actual native version as needed.
4. Review the completed StockSynth video. Run
   `./record-demo.sh grainbox /path/to/Standalone/GrainBox` with the tagged
   version listed above. Inspect diagnostics/ if any native action fails.
   Check saved-session.json, resample-volume.txt, performance-wav-volume.txt,
   scene-audio.json, loudness.json and screenshots. Review music and captions.
5. Continue by adding independent native profiles to apps/ with the shared
   engine; keep source-tag-specific geometry and verify native interaction.

## Web demos (2026-12-23)

- FishTank: actual online site, 1280×720 desktop viewport; scripted population,
  motion, colour, trails, proximity resonances, Share URL/code, Random, Morph into a saved situation, Load, and random Morph; restore an audible situation before the outro (hidden audio controls omitted). Permanent English.
- Txalaparta: actual online site, 390×844 portrait touch emulation, Basque UI and
  permanent Euskara captions; English, Spanish, Icelandic and Basque SRTs.
  Uses the built-in virtual player in direct mode, not physical microphone input.
  Checks that real human/virtual-player and machine hits appear in the app log.
- Both use the shared hybrid encoder, normalization, stereo/outro checks and metadata;
  web capture uses isolated temporary Pulse/PipeWire null sink and FFmpeg monitor.
  Close with the online URL rather than native plug-in formats. No app repository edited.
- Optional Playwright Chromium dependencies; see README. The separate `all-web` batch records both web profiles; `all` remains native-only.
- First live captures remain to be tested on Ubuntu Studio.

- Txalaparta mobile capture: the reported Chromium outer window was 510×929
  for the intended 390×844 viewport; fullscreen timed out. Use a larger
  900×1050 Xvfb desktop, then measure the exact mobile viewport origin with
  a removable calibration rectangle before recording the cropped X11 region.
  Synthetic crop-location tests passed; the first real mobile capture remains pending.

## ixi audio historical documentary (2026-12-23)

- Independent `ixi-history` profile, outside both batches. Records the actual
  classic frameset pages and selected related public sites, with four-language
  captions and the common 1080p hybrid delivery. Founding in London in 2000,
  first instruments from 2001, workshops, ixiQuarks/ixi lang, both founders'
  subsequent trajectories, and the 2026 revival. Historical references in metadata.
- Since the website is silent, use a local soundtrack, default latest FishTank
  hybrid, or explicit --soundtrack. Repeats with crossfades if necessary and
  uses the common loudness and final fade. No recordings uploaded.
- Offline caption tests and synthetic soundtrack mux/loop passed; live website
  navigation, sound choice and final video need local review.

- Historical documentary soundtrack revised: default separate FishTank-ambient
  WAV (auto-created if absent), not the energetic FishTank demo. 16 slow objects,
  18% density, event rate 1/s, 4 encounter voices, 5 s decay, 65–1800 Hz range.
  History normalization alone targets -23 LUFS and -6 dBTP. Both batches remain
  unchanged. Live sparse soundtrack needs local listening review.

## Circles (2026-12-24)

- [Multilingual demo storyboard](storyboards/circles.md) and separate `circles` web recorder implemented for the current interface. Uses the user's local `Circles/web/index.html` (or supplied URL), real GUI and stereo audio, including resampling and session export. Four translated caption tracks and common encoder. Not included in either batch. Offline caption, path and batch checks passed; first complete capture pending on Ubuntu Studio. Run `./record-demo.sh circles ../Circles/web/index.html` with the web recorder virtual environment active.

- First user Circles run reached scene 16 at 209.91 s and failed while writing its zero-duration closing caption, not during capture. Common finalization now seals that cue to the actual media duration. `./record-demo.sh circles --recover` reuses completed footage and the diagnostic SRTs, preserving the original and running the common final checks. Offline timing and recovery-path tests passed; the user must verify the recovered MP4.

## Clinamen (2026-12-26)

- The original Circles repository was renamed to [Clinamen](https://github.com/enrike/Clinamen). User confirmed the earlier Circles recording looked OK after recovery. Keep the legacy `circles` profile intact for its earlier app and saved timings.
- New [19-scene storyboard](storyboards/clinamen.md) and `clinamen` profile use the 26 Dec reference interface. Revised plate readout, logarithmic Reach, throwing, source-dependent pad symbols, Solo, Damp/Size/Ring, independent BPMs, Vectors, foldable/reorderable cards, resampling, session export and field-only outro. Four languages, real stereo and common encoder, no implementation claims in captions. Separate from both batches. Offline tests for captions, path resolution and legacy profile passed; actual capture not yet run. Command: `./record-demo.sh clinamen ../Clinamen/web/index.html`.

## SpinDrum 0.3.0 demo update

The default `spindrum` profile now follows the 0.3.0 development source: foldable inspector cards, four built-in presets, Scale/Harmonic pitch grid, ALL SPINS volume, five-/seven-hit cycles, E hold and Q restart, sample region/reverse and right-button sound copy, resampling with gain, native session and stereo WAV export. The source-calibrated storyboard has 20 scenes with EN/ES/IS/EU captions and uninterrupted native sound through the outro. Offline cue/layout/sample checks passed for both versions; actual GUI/JACK capture still needs rehearsal on the user's 0.3.0 standalone. The 0.2.0 profile remains `spindrum-v02`, excluded from `all`. No application repository or generated video was changed.

## Slicer and GrainBox refreshed demos (2026-12-26)

- Default `slicer` and `grainbox` profiles follow current main source; their CMake version numbers still read 0.4.1 and 0.1.0 respectively (not evidence of an old UI). The old tag-compatible profiles remain `slicer-v041` and `grainbox-v01`, excluded from `all`.
- At the owner's request, both are now performances rather than exhaustive UI tutorials. New four-language storyboards: [Slicer](storyboards/slicer-current.md), [GrainBox](storyboards/grainbox-current.md). Slicer transforms a single source into layered loops, pitch textures, moving boxes and resampling; GrainBox explores the two independent granular clouds, changing density, pitch, randomness, stereo and reverb, then resamples the combined output. Updated geometry and real fold controls; no presets, image setup or WAV export scenes. Sound continues through the captions and outro.
- Do not let a native session save/portal failure discard completed footage: both new profiles attempt session diagnostics **after** stopping the screen recording; a failure is reported in `diagnostics/session-proof-warning.txt` and does not suppress the normal audio/video validation. Slicer retains the six-layer and active-resample checks. Offline self-tests passed for current and compatibility profiles; no actual native capture performed here. The original source repositories are unchanged.

## SpinDrum session export timeout fix

The owner reported `RuntimeError: Timed out: native session file` in `spindrum_v03.py` after the resampling scene. The fixed path `Documents/Demo-performance.json` was an unnecessary strict assumption; JUCE may save under the suggested filename. The prior run is incomplete (no outro), so `--recover` deliberately refuses it. The revised 15-scene performance-first demo removes presets, copy/group controls, session save and Rec WAV scenes. It ends the actual capture before optional native session proof; uses the common default-name/fallback chooser plus changed-file fingerprinting; any session timeout is reported in `diagnostics/session-proof-warning.txt`, not a fatal error. Native four-spin, phase, sample and region proof is still attempted. Overall audio, final audio and video/caption checks remain mandatory. Offline tests for source scenes and timeout regression pass; actual Ubuntu recording needs retry.

## Lauki current-main performance demo

- Source inspected: Lauki `main` 8683261 (merged SP-303-style Gate/Loop/Reverse, independent Gap and Detune controls, common pitch grid, Ctrl/middle-drag movement replacing Move mode, folding inspector, new Play/Stop and icon buttons). CMake still reads 0.3.2; the current main binary, not the old release, is needed. The default `lauki` profile uses the new controls; `lauki-v032` preserves the old release-compatible automation outside `all`.
- [13-scene four-language storyboard](storyboards/lauki-current.md): independent loops, spatial gestures, unequal loop gaps, changing detune, sample-region/reverse, one-shot and held performance, Pelog tuning, actual output resampling into another pad, long uninterrupted listening. Uses the earlier recorder's local sample fixtures, not the development built-in test sound. No presets, file loading, external music or save/export scenes.
- Shared native proof after capture checks pads/gaps/detune/region/gate/grid and resample assignment; portal/session errors are warnings only. Offline geometry, fixtures, subtitle and compatibility tests passed. Actual Ubuntu Studio capture remains to be tested. No original application source was altered.


## Portrait social demos

- Added `--vertical` for current native instruments, FishTank, Txalaparta and
  Clinamen. Separate 30–45 s performance-first scripts; same native/browser
  capture routes, shared audio normalization and 1.5 s fade, 1080×1920
  compositor with geometry-based native field close-ups, multilingual SRTs
  and burned EN (EU for Txalaparta). Text and cover image generated locally
  for Reels / Shorts. Separate default output directory and recover option.
- SpinDrum starts with three independent 3-, 5- and 7-hit cycles of 4, 3 and
  5 beats per turn, then performs phase shifts, pitch/pan and cycle changes
  instead of a fixed drum pattern. FishTank uses a restrained population
  and movement; Txalaparta uses its real mobile viewport and virtual player.
- All eight portrait offline profile checks passed. FFmpeg smoke test using
  test pattern and non-musical synthetic noise verified portrait resolution,
  full/field switching, stereo, burned captions and loudness. Live capture
  and artistic review on Ubuntu Studio remain pending. No app repository
  changed and no videos uploaded.


## FishTank immersive portrait pilot

- Full-width 1080×1560 real-image crop with a lower 360px caption/branding
  band; no side borders or oversized title area. Smooth horizontal camera
  moves between left and right regions of the moving objects; real DOM
  control positions guide the camera during the motion/rotation/trails
  gestures. Camera keyframes are saved in diagnostics for render recovery.
  No application source changes, no change to stereo audio, four languages,
  or horizontal capture. Other instruments still use the previous vertical
  layout until the owner reviews this pilot.
- Offline FishTank horizontal and vertical profile checks passed. FFmpeg
  test pattern confirmed 1080×1920 stereo export, actual left-to-right pan,
  visible captions and loudness verification. Local live capture pending.


## Full-screen social format (supersedes FishTank pilot and previous portrait layout)

- All eight current portrait profiles now deliver full-bleed 1080×1920
  visuals: an exact 9:16 moving crop, no borders or subtitle band. Native
  camera movements follow real drags and control actions; scene-specific
  pans highlight each instrument's sound field. FishTank keeps its
  DOM-measured control framing. Clinamen pans between the moving field and
  inspector; Txalaparta uses an exact 450×800 mobile viewport.
- Only the original ixi logo (website asset, stored in the renderer for
  offline use) and instrument name at the opening and closing, plus URL
  in the last four seconds. Internal multilingual cues stay in diagnostics
  for recovery, not in the published video or its delivery folder.
  Horizontal output, all batching rules, audio checks, fades and metadata
  remain unchanged.
- All eight portrait offline profile checks passed. FFmpeg smoke test with
  synthetic colour pattern and non-musical noise verified left-to-right
  camera movement, pixels filling the bottom of the frame, original logo
  present only at opening/closing, 1080×1920 video and stereo audio.
  Live rehearsal and visual assessment on the owner's Ubuntu Studio remain
  pending. No original application source or published video changed.


## Instagram detail photographs

- Each portrait profile now selects 4–5 distinct scene/detail moments for
  a 1080×1350 JPEG carousel. The photos are extracted from the real clean
  capture using its camera path and per-image crop, separate from the
  full-screen video; no added subtitle, logo or branding. No video or
  horizontal recording settings changed.
- `APP --stills-from [latest or path]` supports existing subtitle-free
  full-screen portrait videos with their diagnostic cue tracks, without
  rerendering the performance. It excludes the intro/outro branding.
- All eight plan/cue offline checks passed; FFmpeg test-pattern extraction
  verified the 4:5 dimensions and actual left/right camera positions.
  Actual photo selection still requires visual review on Ubuntu Studio.


## Txalaparta explanatory portrait demo

- Txalaparta is the sole exception to the subtitle-free short social edit:
  true 390×650 touch viewport, enlarged to 1080×1800 with no crop or
  browser chrome, and 120px bottom strip with compact permanent Basque
  subtitles. Optional EN/ES/IS/EU SRTs retained. No extra logo on the UI.
- Revised performance shows the virtual player/microphone distinction,
  red/blue score and its zoom, tempo, irregular phrasing, imitation,
  intention, and learned memory. Smooth real browser scrolling exposes
  controls before returning to the score; the virtual player remains
  audible and performance proof checks actual hits and machine replies.
- Offline profile, translation and FFmpeg portrait/subtitle tests passed.
  Chromium binary was unavailable in the test environment, so actual
  mobile layout and sound still need the owner's local rehearsal.
  All other profiles, original app repositories and landscape demos are
  unchanged. Photo carousel extraction excludes the subtitle strip.


## Txalaparta portrait raw peak fix

The owner reported a complete vertical performance rejected by
`check_raw_audio()` for a possible clipped raw peak. In current Txalaparta
source, the virtual player uses a separate speaker bus independent of Vol,
so lowering the visible machine volume alone is insufficient and changes
the balance. Before pressing Start, the recorder now inserts one fixed
0.25 gain (-12.0 dB) at the common Web Audio playback destination for
the isolated capture page. All real player/machine samples and both
channels are attenuated equally, before the hardware/PCM boundary;
the virtual-player detector input, phrase response, app UI and original
repositories are unchanged. The capture checks the three destination
connections and writes `diagnostics/browser-headroom.json`.
Raw clipping, silence and final loudness/true-peak validation remain
mandatory. Offline profile and mocked Web Audio routing checks passed;
the user must repeat the actual capture. Existing potentially clipped
PCM is not treated as repaired by normalization.

## Clinamen JUCE native recording (2026-12-27)

- The default `clinamen` profile now targets the actual native JUCE standalone
  (current main, CMake 0.1.0), not Chromium. Both landscape and portrait use
  the same shared Xvfb/JACK/FFmpeg engine as the other native instruments.
  Included in `all` and `all --vertical`; `all-web` remains FishTank and
  Txalaparta. The old HTML automation remains `clinamen-web` (both formats,
  explicitly excluded from batches); Circles is unchanged.
- [Native storyboard](storyboards/clinamen-native.md): six built-in synth pads
  with a deterministic schema-2 session, circles initially frozen but sounding,
  proximity and pitch/stereo gestures, direction/speed handles, plate resonance,
  then continuous autonomous motion, bounce/wrap and listening. Portrait
  follows native gestures, then pans across the moving field, full-screen
  branding without explanatory captions and five Instagram stills. No external
  soundtrack, no file/export dialogs during the recorded performance.
- Update the local `clinamen` config value to the native executable (or
  supply its path explicitly); a legacy HTML value cannot run as a native app.
  Both native and both legacy Clinamen offline self-tests passed. Live GUI,
  audio and artistic validation are pending on the user's Ubuntu Studio
  machine; no original app repository or generated video was changed.

## ixi lang web demo (2026-12-27)

- Added `ixilang` and `ixilang --vertical` targeting the online ixi lang
  web 0.1 page with the original editor and sample bank. Native batch
  unchanged; the web batch now also includes ixi lang in both formats.
- [Storyboard](storyboards/ixilang.md): original sparse, unequal sample
  rhythms, melodic and concrete scores, live score transformations,
  pitch, stereo, reverb/delay, sleeping/waking and future commands.
  The recorder types into the real textarea, evaluates with Ctrl+Enter
  and verifies the site's engine accepted commands and changed state.
  No external soundtrack or modifications to the original app.
- Portrait: 900×720 real browser viewport; full-bleed 9:16 close-ups
  alternate the editor and agent activity; five detail images and
  normal social metadata, no explanatory subtitles. Landscape uses the
  usual permanent English captions and four SRTs. Both use common
  stereo capture, audio checks, normalization and final fade.
- Offline caption/layout/metadata tests passed; the actual published
  parser and language runtime accepted all commands in an isolated
  command-only test (audio mocked, no browser/GUI capture). Complete
  live capture and musical/visual checks remain pending on Ubuntu Studio.

## Optional private YouTube upload helper

Added a separate `upload-youtube.sh` / `upload_youtube.py` command, optional
Google API dependencies, OAuth Desktop flow and local configuration
instructions. It selects a completed landscape or portrait output, validates
its dimensions and stereo stream, uses generated YouTube metadata, uploads
as PRIVATE with subscribers not notified, adds available language tracks,
thumbnail and optional existing channel playlist. The recording path and
batches remain untouched. Channel pinning, per-file SHA-256 receipts and
atomic pending/complete state prevent accidental duplicate re-uploads;
metadata steps can be resumed. Offline mock and dry-run tests only; require
the owner's Google Cloud OAuth client and real channel consent to perform
the first upload. No media or credentials have been uploaded or committed.

## Experimental full-height landscape subtitles

Added `APP --overlay-preview [original hybrid MP4]` to test reclaiming the
854→1080px app height from a completed landscape demo. The actual recorded
picture is magnified without aspect distortion; permanent English (Euskara
for Txalaparta) captions overlay the picture in white with a black outline.
Checks the known original lower band and lateral margins. Exact original
audio stream is copied and its SHA-256 verified; four SRTs and original
video retained. Separate preview filename excluded from YouTube uploads.
Offline FFmpeg test on a non-musical test pattern passed; real Clinamen
layout awaits owner review. The normal renderer and Shorts are unchanged.


## StockSynth current source (v0.3.0)

The previous recorder targeted v0.2.1 and clicked an obsolete session-import coordinate.
The current StockSynth source (cc160f73689f) starts with Sampling and Sessions folded;
updated geometry explicitly opens Sessions before importing the native layout and loads
real samples in the application. Playback uses the native Space shortcut. The default
landscape and portrait profiles use this geometry, with the old recorder available as
`stocksynth-v021` (not in `all`). The landscape script explores microphone movement,
proximity, pitch/pan, range, Stutter, Loop and autonomous movement; no export dialog
interrupts the take. Import diagnostic screenshots are saved. Offline tests cover both
profiles and orientations; live JUCE/JACK capture on Ubuntu Studio remains pending.


## Selectable full-height subtitle preview

Added `APP --overlay-selectable [original hybrid MP4]` alongside the existing
permanent-English overlay preview. The app fills the same height, but the
English from the old lower band is cropped out and no subtitles are burned
into the new picture. Four timed MP4 text tracks are embedded with one
primary default (English, or Euskara for Txalaparta), so VLC can display
one language at a time. The original audio stream is preserved bit-for-bit;
source video and SRTs remain intact. Neither preview is selected by the
YouTube uploader. No change to normal recording defaults.


## Separated subtitle overlay experiment

Added `APP --overlay-separated` to compare a full-height picture with permanent
primary captions raised to a 204px bottom margin, leaving the ordinary player
caption area below them. Same original audio and SRTs, independent preview,
no uploader changes. The spacing is approximate: viewer caption size and
position can vary. Actual YouTube appearance awaits owner review.


## Adopted full-height landscape layout

The owner approved the separated overlay. The common landscape encoder now
fits actual captured footage inside 1920×1080 with no reserved subtitle band,
no crop or distortion, and raised permanent primary-language captions
(204px bottom margin; Euskara on Txalaparta). The old band pixel-presence
check has been replaced by glyph/outline validation against an ASS reference
mask on representative rendered frames. Vertical renderers are unchanged.
`APP --upgrade-layout` and the `all`/`all-web` equivalents convert existing
old-band videos to independent, upload-ready timestamped runs with copied
stereo audio, four SRTs, metadata and regenerated thumbnail. No old files or
upload receipts are overwritten, no uploads happen. Fresh capture avoids
the second-generation scaling loss. Offline FFmpeg checks only; visual
review on the owner's actual recordings remains necessary.
The uploader now omits the already permanent primary language for new-layout
runs only, so selecting optional captions will not repeat the primary language.
All four local SRT files are still generated and validated.


## Optional local narration proof

Added `narrate-demo.sh clinamen` for a separate, non-uploadable preview from a completed landscape video and its timed SRT. Piper is optional, installed in the owner's virtualenv, and its model files are kept outside the repository. Synthetic speech is centered over real stereo output; fixed-depth 6 dB ducking moves smoothly into and out of speech, combined peaks are limited, the original video stream is copied and verified, and the original audio video and all SRTs stay untouched. Tight cues fail without clipping words. Offline tests mock the synthesizer; actual Piper voice quality and mix remain to be heard locally. No normal recording or Shorts defaults change.

The owner selected `en_GB-alba-medium` as the default English narration voice.


## Documentary outro recovery

The complete history capture could fail the raw-outro check because the soundtrack offset search stopped after 24 seconds and silently fell back to zero. Replaced with a full-cycle stereo PCM energy scan, checking the pre-fade six seconds and final two seconds and maintaining the sparse original dynamics. Removed unconditional pre-attenuation; conservative constant gain preserves headroom. `ixi-history --recover` rebuilds the soundtrack using the original diagnostic path or an explicit local WAV and reuses the saved completed footage, without modifying it. Genuine silence still fails validation. Offline regression fixture has resonance only after 34 seconds; real recording awaits owner verification.


## Adopted narrated landscape format

All normal horizontal captures now pre-synthesize the actual script using Piper Alba (English) or Aholab/HiTZ VITS Maider (Euskara, provisional; Antton selectable) and extend short scenes to fit speech before recording. `setup-voices.sh` installs user-local models outside the repository. The shared renderer burns only the canonical ixi website URL for the final five seconds, mixes real stereo instrumental sound with centered narration, applies the original audio fade and preserves picture quality. The four optional SRTs are aligned with spoken timings and all four are selected by the uploader, since no explanatory text is permanently visible. The vertical workflow is unchanged. Earlier caption/overlay tests remain for their historical layouts. Voice demos and live JUCE/browser capture still need review locally. No video uploaded or published.


- Optional experimental HiTZ StyleTTS2 Basque backend: isolated CPU environment,
  Maider/Antton audition WAVs, opt-in for horizontal Txalaparta only. Default
  Aholab VITS and Alba unchanged. Offline integration tested; real model
  installation and voice synthesis still need verification on Ubuntu Studio.

- Maider (HiTZ StyleTTS2) selected as the default for horizontal Txalaparta narration after user audition. Existing explicit VITS/Piper configurations remain supported, and English Alba and vertical demos are unchanged. Actual local model synthesis and recording still need verification.

- Fixed StyleTTS2 installation after a successful dependency install: the actual published Hugging Face YAML filename differs from the model card; download the verified filename and keep the local upstream path. Existing installations resume at the model downloads, sharing cached weights via hard links where possible.

- Added exact-text pre-generated StyleTTS2 cue support and a Txalaparta voice export command so users on slow connections can download only matched speech WAVs. The upstream checkout does not contain its documented reference WAVs; use the official samples from the model repository as speaker references. Basque punctuation and the web URL are adapted for the phonemizer without changing displayed subtitles.

- Desktop web capture now waits ten seconds after the final fullscreen geometry check, before starting FFmpeg or narration, to keep Chromium’s temporary Esc-to-exit hint out of ixi-history and other desktop web demos. Mobile viewport recordings are unchanged. Offline checks pass; live browser capture still needs local review.

- ixi-history documentary now intercuts local finished app demos (full views plus real interface crops). Existing narrated history can be edited with `--montage` without capturing again; a new run retains audio bit-for-bit, exact subtitle timings and metadata. No source videos are changed and no videos uploaded. Missing clips leave the real website visible.

- Fixed a one-frame-short final montage segment reported from the first real ixi-history montage: bounded two-frame end padding with exact requested frame counts, exact concat segment durations and final frame count validation. Audio stream hash and original duration remain checked; no source is overwritten.

- Revised history montage pacing after owner feedback: keep the actual website during the first spoken sentence, then nine short interface details (when available) until around 30s. More active app footage in instrument sections and additional context-labeled app cuts in post-speech gaps of archive/biography chapters. No change to narration, music, subtitle timing or closing URL.

- History montage now uses genuine classic HTML captures in the early chapters, contemporary native demos from the revival onward, no FishTank inserts and only one Lauki insert. Actual stereo instrument audio is aligned to the corresponding picture, with short fades and ducking under the history narration; modern source narration is excluded via separate clean audio or SRT gaps. Original documentary soundtrack and subtitle timings remain; new recording no longer visits the FishTank page. Classic capture and local listening require owner verification; offline FFmpeg and timeline/audio tests passed. No source repositories or published videos changed.

- Historical montage hierarchy revised after owner feedback: prioritize original SpinDrum, Lauki, grainBox, Slicer, Picker, Connector and ixiQuarks. The first six use the real HTML ports with instrument-specific interactions; ixiQuarks is the original archived screenshot, visibly identified and without a fabricated soundtrack. Other experimental apps appear as brief contrasts. Classic clips already cached are reused; only missing planned clips are recorded. The documentary's original narration and four SRTs are preserved. Offline tests passed; the live browser capture still requires the owner's local review.

- Fixed `ixi-history --montage` on runs automatically montaged at recording time: save the narrated website-only master independently before replacing the render candidate; keep it in every subsequent montage run. Latest and explicit run selections can resolve older report references, including after moving a run. Edited videos are never remixed as originals. If an earlier version discarded its only original, a new history recording (or recovery of a complete failed capture) is required once. Original app demos are not re-recorded. Regression tests cover retained master, relocated run, old report reference and missing-master error.

- Chromium ESC fullscreen notification reported again. History and its classic instrument recordings now use a normal Chromium window on a larger isolated Xvfb screen, calibrating and recording only the actual content rectangle before navigating to the live website. Validate invariant window/viewport geometry, including after history navigation and before each classic capture. Older fullscreen classic cache is kept but excluded; refreshed clips use the versioned windowed cache. A prompt embedded in an existing history master needs a new recording. Offline geometry and FFmpeg montage tests passed; the actual capture requires local verification.

- Documentary pacing revised: each actual source clip is used at most once, typically 5–11 seconds, with a much denser historical instrument sequence across the early chapters. Website-only gaps are shortened on frame boundaries; app shots, original narration and closing fade are preserved, and all four SRTs are retimed. Original timing tracks accompany the retained full website master, so repeated edits never compound deletions. The real Thor Magnusson personal research homepage is captured separately in the existing normal-window browser cache and inserted in the biography alongside Enrike's site; no fake website sound. FFmpeg tests validate exact compacted video length, stereo and safe speech/subtitle timing, uniqueness and early coverage. Local capture/visual review remains required.

- Reported ESC banner in the first two seconds of a reused history master: the first sentence now uses a fresh real homepage screenshot from Chromium's page compositor (no browser interface), without replacing its audio or retiming speech. Only the intro still and updated populated SoundCrystals/Viruses clips need capture; the older cache files are preserved but no longer selected. Both classic apps create real visible moving objects via their UI and silent performances are rejected. Offline montage tests passed; the actual local browser capture still needs visual/listening verification.

- Owner reported an empty SoundCrystals shot again and requested a visually mixed Lauki scene (neither all aligned nor all moved). SoundCrystals now uses six separated, individually coloured crystals and restrained real orbits, with full-stage framing and a decoded-pixel gate at 2 fps over the actual canvas, excluding the selector panel; silence and any sampled empty/obscured frame reject the capture. Classic Lauki loads recovered display1 (240 grid positions, 121 displaced positions), starts actual sounds in both regions and keeps that composition. Modern Lauki prefers an earlier passage. Both affected classic cache filenames are versioned again; other cached clips and original applications are unchanged. Offline FFmpeg regressions and montage tests passed; the local Chromium executable was unavailable, so live browser capture/visual and listening checks remain pending on Ubuntu Studio. Rerun `./record-demo.sh ixi-history --montage` with classic capture enabled.

- Owner requested six documentary revisions: ixi lang imagery was incorrectly assigned GrainBox; chapter 8 now uses the real ixi lang demo and the actual site first in the new master. Classic GrainBox is moved into the earlier graphic-instrument chapter; modern GrainBox into the revival. Slicer targets actual classic control/slice drags and the modern grey/white-node gesture from its SRT. The static ixiQuarks screenshot is no longer selected; a local original or video-only representation of the owner's Predators/Gridder uploads is checked for sustained motion, with no imported audio. The real Sonic Writing cover is prepared separately and displayed during the latter half of Thor's spoken sentence. English speech maps only the name Enrike to the requested En-dee-keh; spelling in captions is unchanged. The platform/format sentence has moved to the penultimate scene, with the original URL sentence last. Older narrated masters still work with their original scene order but require one fresh history recording for the new voice text and order. To prevent the reported quieter foreign outro in mid-documentary, modern cutaways now use only a verified clean stereo app stem (otherwise picture-only); an explicit narrated-demo soundtrack likewise requires its clean stem. No published videos were modified. Offline montage, timing, pixel and motion checks passed (24 tests); local synthetic visual-only archive and cover renders also validated 1920x1080 with no audio. Actual YouTube video-only availability, live browser capture, cover availability and Piper pronunciation/mix require the owner's local review.
- 2026-12-29: Fixed the history recorder's startup timeout caused by the live ixi website migrating from frames to modern HTML. The main capture and the independent intro screenshot capture now detect either `main.ixi-main` or the legacy `body` frame. Navigation uses direct modern archive and instrument pages (legacy wrappers remain supported), with scrolling and highlighting scoped to the real content container and explicit news-page navigation for biography highlights. The homepage-only cache is versioned to refresh the old site image; valid app clips are reused. The live site routes and content container were checked against the website repository. All 29 offline navigation, asset, classic capture and history montage regressions pass; full local Chromium capture remains to be verified by the owner.
- 2026-12-29: Owner noted that the decades-old moving ixiQuarks video looked heavily pixelated when enlarged. Retain the genuine moving archival footage at its original display aspect ratio, using a centered dark matte and at most 2x magnification rather than filling 1080p. The original source dimensions and exact display rectangle are logged in the archive JSON. Motion validation now crops to the inset picture so the matte cannot dilute the motion measurement. The former full-height cache is preserved but excluded (new `ixiquarks-motion-inset-v3.mp4`); `--montage` refreshes only this shot from the original archive without rerendering narration. All 20 offline asset and montage tests passed, including synthetic decoded-pixel and motion/geometry checks; the actual historical source and appearance still require owner review.
- 2026-12-29: Owner reports little or no modern instrument sound around minute three, wants actual app sound whenever an instrument is shown, gently below narration. Earlier demos without a private clean stem were picture-only to prevent replaying their secondary narrator; previous bed was attenuated 12 dB during speech. Prefer newest audible same-run clean stereo stem (or duration-matched retained pre-narration raw capture); if missing, look for an older complete picture/audio pair. Scan real stereo audio for active cutaways; never import a finished narrated mix. Raise bed to -19 dBFS RMS target with -7 dBFS peak cap, 6 dB ducking, fades, final limiter, and per-cut mix measurements. Report missing/inaudible app sources and expose `ixi-history --audio-status` to suggest only required demo rerecordings; site/book/ixiQuarks video-only picture intentionally does not import sound. Closing history URL moved down 54 px (150px reserved bottom margin for CC); existing masters can replace the last five seconds with clean real homepage and new overlay while keeping voice/audio/caption timing, fresh masters use the new margin directly. Ordinary demos and portrait layout unchanged. All 20 offline level, timing, layout and montage tests passed; actual local stem inventory and final listening/visual review remain pending.
- 2026-12-29: Owner requested removal of background soundtrack and desktop browser Txalaparta. The history default now discards the raw website audio and encodes an explicitly silent stereo picture with the closing URL, then adds narration and genuine app cutaways only. No implicit FishTank soundtrack is selected, generated, or inherited from the environment; an explicit local `--soundtrack` remains an opt-in for a different version. Other recorders retain strict raw and outro audio checks. Music-free history permits a silent homepage tail but independently validates the actual last spoken URL. The desktop Txalaparta URL is no longer opened in the web-ports chapter; only the real mobile demo cutaway is accepted, with portrait touch viewport diagnostics required. The historical research webpage is retained. The capture policy is recorded alongside the master, copied into future montage runs, and prevents reusing old masters already mixed with ambient music or containing the desktop app. One fresh history capture is required; valid app recordings and classic caches are reused. Recovery of a new policy-marked raw capture also defaults to no soundtrack. All 30 offline asset, narration and montage tests passed; FFmpeg tests verify zero audio in website base and narration-only gaps; actual local appearance and mix remain to be reviewed by owner.
- 2026-12-29: Owner's music-free history reached scene 20 at 294.8s before Playwright reported `ERR_INTERNET_DISCONNECTED`. Real navigation now retries bounded transient network failures (two retries, 2/4s backoff). The last two scenes no longer make network requests: actual viewport images from the earlier successful homepage and software visits are retained and displayed offline. `ixi-history --recover` now also recognizes late network interruption during chapter 20 or 21, requires the current mobile-only/music-free capture policy and matching exact first 19 recorded cue timings, trims the incomplete error-page tail, and builds only the two missing closing scenes using real frames sampled inside chapters 15 and 14. The reconstruction validates its frame count, keeps the original partial MKV unchanged, writes provenance, and goes through the normal narration, closing URL and montage pipeline with no background music. New failures record raw cue JSON before attempting SRT output; earlier runs can use their saved SRT or scene-audio diagnostics. All 22 offline navigation, asset and actual FFmpeg recovery regression tests passed; the owner's actual partial file and final appearance/audio still require local verification.
- 2026-12-29: Owner reports near-instantaneous website flashes at 0:28, 2:05, 3:15, 3:32 and 3:46. Montage now bridges gaps shorter than 2.5s using adjacent genuine footage with adjusted, synchronized source/audio offsets; if both sources lack headroom, widen the website hold rather than freeze a fabricated continuation. Pause removals preserve at least 2.5s of contiguous source footage on either side, retaining speech intact. Exact website intervals and the pacing threshold are recorded in the montage report. This can leave slightly more website time than the previous overly compressed edit. Owner also has ixiQuarks running in SuperCollider again: added an optional X11 manual performance capture helper `record-ixiquarks.sh` (default 35s, actual stereo output monitor, optional region) and automatic latest local MKV/MP4 import from `outputs/history-ixiquarks-local/`, or explicit `IXI_HISTORY_IXIQUARKS_VIDEO`. Local moving, audible footage is framed without excessive enlargement and its own stereo audio is mixed in sync; the local cache refreshes with the source fingerprint and takes precedence over the existing video-only YouTube archive. No external audio is fetched; output stays local. User may also use OBS. All 30 offline asset and montage tests passed, including decoded local video/audio and minimum website hold regressions. Live capture/audio routing and the final visual pacing still require owner review.
- 2026-12-29: Owner reports unnecessary silent returns to the website and further brief cuts at 1:30, 1:48 and 2:06. The previous minimum-hold rule could retain an entirely silent four-second website gap. Montage now enters each application slightly before the spoken chapter, removes completely speech-free website gaps between instruments, trims silent lead-ins/tails of narrated web sections, and retains readable footage around internal pause edits. Short retained website views use a real captured page frame rather than displaying a transient navigation cut. The source narration, matched instrument audio, closing URL and four synchronized subtitle tracks remain intact; the diagnostic website-shot list now includes spoken/unspoken seconds. All 47 offline history regression and FFmpeg montage checks pass; exact timestamps and the user's rendered visual result require local review. Rerun `./record-demo.sh ixi-history --montage` from the saved master.
- 2026-12-29: Owner supplied a Threnoscope image (`assets/history/threnoscope.webp`, original 2001×1980 WebP). Chapter 12 now shows that exact illustration during its mention, then the actual Sonic Writing cover; Thor's personal research homepage moves to chapter 13. The short silent illustration is prepared offline as a 1920×1080 uncropped white-matte hold, not an invented animation, even if online classic capture is disabled. Local picture/duration/stream and cue-plan regressions pass; the actual published documentary remains subject to local review.

- 2026-12-29: Owner requested high-quality full-app screenshots for Instagram after finding the video thumbnails inadequate. Added `python3 export_screenshots.py` to bundle curated original lossless scene PNGs from completed local landscape/portrait demos across all nine current instruments. It does not decode video or use thumbnail JPEGs. Exact recorded capture geometry is saved for future native and web runs; existing mobile calibration supports exact lossless cropping, and older native root screenshots without geometry are retained unchanged, potentially including margins. ZIP contains per-app folders and source/dimension manifest; missing apps and identical images are reported, sources are untouched. Three offline ZIP/PNG regressions and full landscape offline profile self-test pass. Actual existing screenshots and their artistic selection need owner's local visual review; no media is committed or uploaded.
- 2026-12-29: Owner requested FishTank in the Backyard section of the history documentary. Scene 9 now prioritizes one full-view cut from the actual completed FishTank demo, preferably its uninterrupted proximity-resonance listening scene before Share. Other Backyard clips remain if time permits; if FishTank is absent the existing classic shots remain. Uses the same-run clean stereo stem when available, never the demo narrator or a background soundtrack. No speech or capture script changes; rerun `./record-demo.sh ixi-history --montage`. Offline planning and montage regressions pass; actual local appearance and mix require review.

- 2026-12-29: Owner requested mention of the many workshops at universities/art institutions and the OSC libraries/tools for Python, Pure Data and SuperCollider, audible new instruments (reported 2:24–3:02) and mobile Txalaparta (3:23–3:34), a slightly louder mix, and a final ixi logo/black URL instead of the website. Current 21-scene narration and all four translations updated in chapters 6 and 9; when re-editing an older music-free master, synthesize only those new sentences in their original chapter intervals, retain the exact video stream and unchanged speech, and retime all language tracks. If speech cannot fit, require a fresh capture. For actual sound, prefer dedicated raw `--history-clip` performances, then verified horizontal same-run audio, then complete un-narrated portrait performances with their own picture; retain mobile-only Txalaparta, and never reuse a narrated mix. `ixi-history --refresh-audio` records short authentic full-interface takes only for missing sources. Explicit montage rejects missing or inaudible modern audio instead of quietly delivering silent scenes. Also raise instrument RMS target to -17 dBFS, peak cap to -5 dBFS, 5 dB ducking and 1.5 dB overall mix lift with output limiter. The final URL scene now holds the original pixel logo on white and plain centered black text, independent of the homepage cache. Offline history montage (26), narration revision (1), narration (4), history and portrait profile self-tests passed, including a decoded synthetic mobile clip/stereo and visual inspection of the rendered card. Actual instruments, Piper delivery and new mix require the owner's local recording/listening review. No media or external application source committed or uploaded.

- 2026-12-29: Owner reports that the English voice pronounces txalaparta as Tixalaparta. Apply the spoken English alias chalaparta (case-insensitive), keeping txalaparta in all captions/metadata and leaving Basque synthesis unchanged. On the existing music-free history master, replace only chapter 10 if that pronunciation has not been corrected; retain the exact video stream, other speech and the original written text with synchronized timings. A diagnostic marker prevents repeated replacement. Offline narration/timing tests pass; actual Piper pronunciation requires local listening.

- 2026-12-29: Owner explicitly rejects social portrait videos in the documentary. Remove the portrait fallback entirely (also for Txalaparta); demand clean landscape recordings or original dedicated short full-window takes with stereo sound. Only the actual verified touch-mobile Txalaparta viewport can be portrait, centered in a horizontal documentary frame. Short desktop browser takes use the normal 1280×720 viewport; prior non-landscape raw captures are rejected. Instagram/Shorts exports are unchanged. Offline selection, rendering and narration regression tests pass. Actual local capture and listening review are pending.


- 2026-12-31: Owner approved a new early narration credit to David Bausola, distinguishing ixi's original founders (Enrike Hurtado and Thor Magnusson) from David's subsequent role in its identity, website, promotion and first three-month artistic residency at The Media Centre in Huddersfield in 2002. The old 21-chapter narration-only master is extended at a quiet frame boundary immediately after the founders sentence; only the additional credit is synthesized, and the unchanged voice and picture content is retained around it. The measured insertion shifts the four subtitle tracks in sync, protects the new credit from unrelated opening cutaways, retains the existing established chapter mapping, and updates YouTube metadata. The 22-cue master can be re-edited without a duplicate credit. The insert shows the actual DRU archive performance photograph and micWorld screenshot at at most 2× enlargement, with attribution; the original images are tiny, and no identities of people in the photo are asserted. Sources: https://www.druh.co.uk/current.html and https://www.ixi-audio.net/content/archive/2001_2004.html . `IXI_CAPTURE_CLASSICS=0 ./record-demo.sh ixi-history --montage` reuses existing local captures; no new application recording is requested. Real Piper pronunciation, final local video/audio and the permission to reuse the archival DRU photographs in the published documentary remain for the owner to verify. No video has been rendered from the owner's actual recordings here or uploaded to YouTube.

- 2026-12-31: Owner rejected the standalone Huddersfield card entirely and requested navigation on the DRU website instead. The credit now uses real browser-compositor frames of the 2002 residency page and a controlled scroll to the original ixi performance photo and applications. The silent site source is cached independently of classic instrument captures; `IXI_CAPTURE_CLASSICS=0` still allows this one webpage capture. The montage checks frame coverage of the full credit/padding so an already-expanded master cannot accidentally show the old card. The separate still assets were removed; a new expanded master uses only a genuine pre-existing website frame as its temporary picture. No changes to script, cue timings, app sources or voice. The real DRU page must be accessible on the local machine; if unavailable the previous video is retained and the edit reports an error instead of showing the card.
 The 22-cue planning, insertion and offline history profile tests passed. HTML of the live DRU page was checked, including the actual photo selector; this workspace lacks the Chromium executable, so browser capture/playback still needs the owner’s local verification.

- 2026-12-31: Added `python3 audit_subtitles.py` at the owner’s request to audit all completed horizontal app demonstrations without YouTube OAuth. It compares all four local SRTs across local render runs (normalized text, precise millisecond timing, missing/invalid files), prints video durations and a per-app review summary. Excludes documentary/portrait/raw captures; an explicit reference run can be selected. Two offline fixture tests pass; the actual published videos and owner’s local renders remain to be matched manually. No network, uploads, modifications to local renderings or account actions.

- 2026-12-31: Added automatic local publication packages in `outputs/publication/<app>/` for finalized horizontal recordings, recovery, layout upgrades and history montages. Each package copies only the exact same-run MP4, four synchronized SRTs, thumbnail and YouTube metadata, with a render path/duration/hash manifest. Validate the entire package before replacing the previous one; never modify original render runs or stage portrait, raw or preview outputs. `python3 prepare_publication.py` prepares existing current app demos and history without re-rendering; one app and an explicit `--run` can select an older matching published version. No YouTube access or upload. Offline tests use generated picture/silent-audio fixtures; the owner still needs to run the preparation against their actual recordings.

- 2026-12-31: Owner requested an exception to narrated landscape demos: Txalaparta now exports its original normalized/faded stereo instrument sound alone, with four optional scene-timed EN/ES/IS/EU SRTs. No Basque TTS is initialized for a fresh recording or recovery. Other apps, documentary narration, and the existing Instagram portrait profile are unchanged. `./record-demo.sh txalaparta --no-voiceover` creates a new run by copying the exact picture and replacing the mixed audio with its duration-matched same-run clean stereo stem (or normalized retained raw capture); it restores original scene timings if the diagnostics match and otherwise keeps the synchronized source captions. If no trustworthy clean source remains, a new Txalaparta capture is required. The publication package updates normally and the original run remains intact. History source selection accepts the new instrument-only layout while retaining its mobile-viewport and clean audio checks. Four FFmpeg/recorder fixture regressions and both Txalaparta profile self-tests passed; actual local stem availability and playback still need owner verification. No video or subtitle track was uploaded or modified on YouTube.

- 2027-01-01: Native binary discovery accepts a per-app parent directory or shared `apps_root` in config.local.json, plus directory values on the CLI and IXI_*_BIN. Searches standalone executables by exact native name, excludes plug-in bundles, ranks release versions numerically, prints the selected path, and provides `--binary-status` without launching any apps. Exact paths remain supported; older profiles are version-restricted when scanning directories.

- 2027-01-01: Changed automatic native binary discovery to prioritize the executable modification timestamp over directory naming and release numbering. Unversioned development builds can now supersede older numbered releases. Standalone and version preferences are tie-breakers; explicit older compatibility profiles retain their version filter.

- 2027-01-01: Added first independent `ixi-tutorial` profile, calibrated from Lauki v0.5.0 and Clinamen 15a3c66 source. Uses two fresh native captures, measured scene timing, original app sound, one English narration mix, four SRTs, chapter metadata and ixi logo/URL ending. Includes resumable takes and montage-only mode; normal demos untouched. Four timing/geometry/FFmpeg tests and tutorial self-test passed. Actual local GUI rehearsal still pending; see storyboards/ixi-tutorial.md for boundaries of first implementation.

- 2027-01-01: Fixed tutorial action dispatch on first local Lauki rehearsal (cards and sampling IDs mismatched the method names). All actions are now resolved before capture and covered by the offline self-test and a full storyboard dispatch regression.

- 2027-01-01: Tutorial-only pacing and attention revision after owner feedback. Smooth ease-in/out cursor travel and slower drags, brief pre-click pause, XCURSOR_SIZE=48; actual pointer/click events and source-calibrated active-card bounds logged into tutorial-marks.json, rendered as temporary amber ring and corner brackets in the montage. Removed fixed listening tails; scene timing follows actual English TTS length and native actions, with short listening holds after sonic changes and unchanged recording intervals for Sampling/Rec WAV. New captures required for revised gestures and annotations. Eight offline dispatch/timing/FFmpeg tests pass, including pixel checks for overlays and their disappearance. Native visual review still pending.

- 2027-01-01: General tutorial editorial revision: family-wide language in all 14 chapters and all four translations, clear opening title, revised YouTube metadata. Lauki and Clinamen remain examples. Use `./record-demo.sh ixi-tutorial --revise-narration latest` to regenerate the edit, retaining both raw captures, measured scene timings and markers, without launching either app. The original run is preserved. Local listening review of the revised narration remains necessary.

- 2027-01-01: Extended the tutorial storyboard with ten common-workflow chapters (file drop, copy sound/all, mute/lock, card reordering, presets, session reload/remove/reset/new, limiter, audio settings and plugin context). `--extend latest` retains both old takes and records just the new Lauki block. Real drag source requires system GTK 3. New native actions need local rehearsal.

- 2027-01-01: The first additional Lauki block completed its actions but the generic musical-demo outro test rejected the quiet audio settings ending. Common tutorial validation now checks overall stereo audio/clipping and the audible demonstrations instead of requiring sound during the technical outro. Resume can recover the exact retained partial video and cue timings after that specific late error when validation passes; previous failed takes may lack annotation events. Future annotation logs are saved before the audio check. Ordinary demo validation unchanged.

- 2027-01-01: Reviewed all 24 tutorial English cues. Corrected the Mute/Lock chapter, whose two English sentences were mistakenly Spanish; also corrected the mixed Basque/Spanish opening of its Spanish translation. Exact prior cue text is recognized when reusing the completed extended capture, so `--revise-narration latest` regenerates the corrected English voice and four SRTs with the original footage.

- 2027-01-01: Drafted the six instrument-specific tutorials (Lauki, Slicer, SpinDrum, StockSynth, GrainBox, Clinamen); excluded SHELL, ixi lang, FishTank and Txalaparta as requested. Each storyboard pairs measured-duration targets and real visible actions with explicit EN/ES/IS/EU language labels. Checked against native documentation, not the old web prototypes; capture automation and local rehearsal still pending. See storyboards/tutorials/README.md.


### Clinamen instrument tutorial — first native profile (2027-01-01)

- `./record-demo.sh clinamen-tutorial` is separate from `clinamen` and
  `ixi-tutorial`. The latter two remain unchanged in behavior.
- Reads the labelled storyboard directly; 32 sentence-level EN/ES/IS/EU
  cues mapped to native actions, with exact pre-synthesized English WAVs
  retained for natural-speed narration, cursor/focus overlays and measured
  chapter audio. The reference native interface labels the isolation control
  **Solo**, not Isolate; all four scripts for this tutorial now name it Solo.
- Uses the real JUCE app and a locally generated neutral sample, no soundtrack.
  Finishes with six seconds of flat logo/URL and actual native audio fade.
- Offline action, language, geometry and render tests passed. No native binary,
  Xvfb or JACK available in this workspace: first user-side rehearsal needed.
  Do not claim the recording was visually or aurally verified yet.
- Other five specific tutorials remain script-only until this pilot is reviewed.

### All six instrument tutorials (2027-01-01)

- Implemented independent native profiles for Lauki, Slicer, SpinDrum,
  StockSynth and GrainBox, sharing the capture and render pipeline with Clinamen.
- Each storyboard sentence has its own action, EN voice and aligned EN/ES/IS/EU
  subtitles, visible cursor/focus, real stereo source and short listening holds.
- Reference builds match the owner's binary discovery report: Lauki 0.5.0,
  Slicer common-batch-3, SpinDrum 0.4.0, StockSynth 0.3.0, GrainBox item-menu,
  Clinamen 0.1.1 (15a3c66). Slicer axis-lock explanation now distinguishes control
  nodes from box scrambling.
- Separate `<app>-tutorial` commands, output directories, resume/montage and
  publication packages. No changes to the general tutorial or promotional demos.
- Offline action, caption and render regressions pass; actual native gesture,
  audible results and timings still require one Linux rehearsal per app.

- Tutorial gesture refinement: use native Escape deselection in Lauki, SpinDrum
  and Clinamen rather than repeatedly clicking the same field corner. GrainBox
  background toggles and Slicer field-focus clicks choose nearby, clear points
  away from recent clicks. General Lauki tutorial uses the same shortcut.
  Promotional demos and existing renders remain unchanged; new gesture capture
  is required to see the revision.

- English TTS now says Rec WAV as “reck wave” and WAV as “wave” while
  retaining original labels in all subtitles. The extra Lauki common-workflows
  take now demonstrates item and empty-field right-click menus before copying.
  Old common-workflows captures are intentionally not reused for this new
  visual demonstration; `ixi-tutorial --extend latest` can reuse the two
  original takes and record only the revised common section.

- Lauki instrument tutorial: first native take reached the final chapter but
  failed real-audio validation. The 0.5.0 Model source confirms Sampling with
  Into selected pad off arms the next clicked pad. Stop source loops via
  transport rather than clicking A/B, then assign/start the recording on F.
  Give F less extra attenuation and start previously unused looping pad H for
  the final performance. Keep the chapter and end-card audio checks strict;
  diagnostic screenshots mark resampled and final playing states.

### SHELL instrument tutorial (2027-01-01)

- Added `./record-demo.sh shell-tutorial`: an independent horizontal native
  tutorial with English speech, EN/ES/IS/EU selectable subtitles, real stereo
  sound, and the same publication, montage and resume workflow as the others.
- Source-calibrated against the SHELL 0.1.0 development UI. Eight sample
  buffers, independent looping and spatial controls, delayed points, recorded
  motion, sampling sequence, protected buffers and output resampling. Scenes
  is folded before capture and omitted from every spoken/captioned action.
- Synthetic short test sounds only; protected original buffers continue
  playing during the sampling demonstration and the final logo. The general
  tutorial and existing demos are unchanged. Offline checks passed; actual
  standalone capture and listening review are pending on the owner's machine.

### SHELL tutorial — revised inspector and current help (2027-01-01)

- Owner reports the Scenes card is no longer present in the installed binary.
  The take no longer attempts to fold it; Sessions import and the reordered
  Shape controls are calibrated for Sampling / Shape / Sessions / Settings.
- Reviewed the current native HelpOverlay: point delays follow the loop's
  beat ruler, rather than a fixed two-beat limit. Updated all four languages,
  aligned the point gestures to the fixture's beat grid, and added Chance,
  Fill, Forward/Reverse/Mirror, Free/Beat/Bar and beat/bar slot demonstrations, plus an Overdub explanation. Target 4:25.
- Current public Shell source still contains Scenes, so the no-Scenes layout
  is based on the owner's installed-build report; actual capture remains to
  be tested. The input-audio redesign awaits the owner's recording.

### SHELL tutorial — owner-supplied guitar and session (2027-01-01)

- Replaced the synthetic preparation with explicit `--input-audio` and
  `--session` local arguments. A temporary copy of the supplied arrangement
  clears external buffer references, disables host sync, gives the master
  6 dB headroom and retains the shapes, scale, colours, points and sequence.
  The original files stay untouched and are not added to GitHub.
- The dedicated JACK file player decodes the WAV once and feeds SHELL's input
  ports only. It starts during the filmed sampling demonstration and stops
  feeding after the buffers are filled. All captured audio is SHELL output.
- Verified owner files: mono 48 kHz audio, 54.730 seconds, strongest
  twelve-second passage begins at 29 seconds; eight-shape 140 BPM
  minor-pentatonic session with 28 slot beats in beat mode (12 seconds).
  First chapter captures the guitar into all eight buffers, later six are
  protected during resampling. Revised EN/ES/IS/EU and geometry/actions for
  the supplied arrangement; target 4:45. Offline tests passed. Native JACK
  playback and actual UI capture still require the owner's Linux build.

### SHELL tutorial — edit recorded paths (2027-01-01)

- Expanded the movement chapter: record a path away from the points editor,
  show Edit Paths (E), highlight the solid starting control point, drag it
  to a new position while motion continues, and exit path editing. The
  explanation distinguishes path geometry from timing; Speed and Clear
  movement remain covered. Revised all four languages and target to 4:58.
- Uses the same supplied guitar and session, with native audio and no Scenes.
  The actual edited path is marked by before/after diagnostic screenshots.
  Native capture still needs verification on the installed Shell build.

### Tutorial montage — stalled FFmpeg (2027-01-01)

- Owner's completed Shell take was retained; parallel montage attempts
  showed a suspended loudness analysis and a non-progressing video encoder.
- Disable stdin for loudness measurements and tutorial encoding. Encode
  annotated video and the logo first using a local movie filter for the
  still image, then mux bounded normalized stereo audio. Avoid the
  simultaneous frame limit and unbounded audio padding in the old graph.
- Display FFmpeg frame/time/speed progress and stage messages. Keeps exact
  frame count, stereo, logo and existing cue timing; use --montage on the
  original completed take. Native FFmpeg version still needs a local retry.

### SHELL performance demo — storyboard (2027-01-01)

- Added the separate 2:05 landscape performance script in
  storyboards/shell-demo.md, with explicitly labelled EN/ES/IS/EU text.
  Live sampling of the supplied guitar, independent loops, spatial playing,
  delayed voices, playback direction, recorded and edited trajectories,
  resampling and a music-only ending. No Scenes card or technical tutorial
  digressions. Name is provisional and isolated in the publication/title
  fields and one spoken cue per language.
- Storyboard only: dedicated demo automation and native rehearsal pending;
  existing tutorial and its render pipeline are unchanged.

### SHELL performance demo — native recording profile (2027-01-01)

- Implemented `./record-demo.sh shell --input-audio WAV --session JSON`
  using the same real native Shell input and supplied session as the
  tutorial, with an independent, shorter performance take. Eight narrated
  scenes, music-only finale and real stereo fade under the end card.
- Optional `--name` controls public branding in the storyboard, voice,
  opening title, captions and YouTube metadata. Native discovery remains
  Shell until the underlying application changes name. Separate output and
  publication folders, `--montage`, `--resume`, and `--self-test`;
  no change to existing recordings, batches or the tutorial gestures.
- Native capture starts sampling during the opening; technical preparation
  is off camera. Keep actual audio checks, natural-rate Piper and matching
  selectable subtitle timing. The FFmpeg montage uses the updated finite
  video/audio pipeline; native rehearsal on the owner's installed build
  remains necessary.

### WIRESAMPLER rename (2027-01-02)

- SHELL is now WIRESAMPLER. The dedicated demo and instrument tutorial use
  the new title, all four localizations, metadata, filenames and output
  directories. English speech uses "wire sampler". Old command names remain
  aliases; previous recordings and user session/audio files are untouched.
- Discover WireSampler/WIRESAMPLER standalone executables using the new
  wiresampler config key or IXI_WIRESAMPLER_BIN; legacy config directories
  may still locate renamed builds. Case-tolerant native window and JACK
  client matching. Old Shell session markers are migrated in a temporary
  JSON, while renamed sessions retain their own marker.
- The renamed instrument source/build was unavailable for inspection;
  the migration assumes the existing eight-buffer schema and grouped UI.
  A local rehearsal with the new binary is required. Fresh capture is
  necessary to show the renamed application itself.
