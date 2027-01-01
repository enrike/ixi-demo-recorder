# ixi audio – General tutorial: common features

A general, practical tutorial for the native ixi instruments, not another promotional demo. The first implementation uses **Lauki v0.5.0** and **Clinamen 0.1.1 (15a3c66)**. They are visual examples, not the subjects of the tutorial: every chapter explains shared ixi workflows, with exceptions for instrument-specific controls. The opening five-second title identifies the general tutorial. It is independent of every normal demo and portrait profile.

Target: around seven to eight minutes, with deliberate, eased mouse movements and short listening pauses only after sonic changes. Actual chapter lengths follow the measured natural-speed English speech and native actions; unchanged screens do not get a fixed listening tail. A larger cursor plus temporary amber halo marks each movement/click; unobtrusive corner brackets frame the active cards and controls. The annotations are generated from the actual interaction log and timed during montage before landscape scaling. The production script and EN/ES/IS/EU translations live in `apps/tutorial_text.py`.

| Take | Chapter / visible action |
|---|---|
| Lauki | Introduction to the instrument field and inspector |
| Lauki | Master transport and level; hear loops stop and resume |
| Lauki | Fold/unfold inspector cards |
| Lauki | Load two audio samples, assign them to pads |
| Lauki | Edit the sample region and reverse playback |
| Lauki | Move pads, change Pitch Range and Pitch Grid |
| Lauki | Select output in Sampling, record a new sample and play it |
| Lauki | Save a session, move a pad, re-import the saved session |
| Lauki | Load a simple original graphic score, adjust visibility and hide guides |
| Lauki (additional take) | Shared workflow overview; common keyboard shortcuts and recording locations |
| Lauki (additional take) | Real external audio-file drag; item and empty-field context menus; right-drag copy sound and Shift-right-drag copy all |
| Lauki (additional take) | Mute and Lock; relative group volume |
| Lauki (additional take) | Rearrange cards using the native grip |
| Lauki (additional take) | The four common presets, preserving sample library |
| Lauki (additional take) | Reselect session, remove from list, reset and new session |
| Lauki (additional take) | Limiter in Settings (leave enabled, do not force clipping) |
| Lauki (additional take) | Native audio settings; DAW audio and automation explained |
| Clinamen | Introduction; the same UI conventions in a different instrument |
| Clinamen | Select one pad, Shift-click another, rectangle selection, volume, clear selection |
| Clinamen | Open the item context menu |
| Clinamen | Use Rec WAV and verify an audible stereo recording |
| Clinamen | Hide/restore panel, show Help |
| Closing | Original ixi logo and flat black URL |

The full-screen shortcut is mentioned but not independently demonstrated; the context menu is opened without executing destructive actions. Full-screen changes the capture window dimensions, so we keep a fixed-size landscape capture. These can be expanded after checking the actual first render.

## Run

```sh
./record-demo.sh ixi-tutorial --self-test
./record-demo.sh ixi-tutorial
```

The two native apps are resolved using the ordinary config and isolated Xvfb/JACK setup. The takes are retained separately in the generated timestamped directory. Only a complete, audible take with all expected scene boundaries can be used in the montage. A failed take is preserved as diagnostics.

```sh
./record-demo.sh ixi-tutorial --resume outputs/ixi-tutorial/<run>
./record-demo.sh ixi-tutorial --montage outputs/ixi-tutorial/<run>
./record-demo.sh ixi-tutorial --revise-narration latest
./record-demo.sh ixi-tutorial --extend latest
```

Resume only records missing/incomplete takes. Montage requires all three completed takes, and never starts an instrument. Narration revision creates a new run from the latest completed extended tutorial takes (or an explicitly selected run), with unchanged measured scene timings and retained markers. None overwrites a finished tutorial. To obtain the slower gestures and tracked annotations from this revision, make a fresh run instead of reusing old takes. The finished output and the four selectable SRTs are also staged together in `outputs/publication/ixi-tutorial/`. No automatic upload.

Offline checks cannot prove the screen positions or application state on a new local build. Inspect the first complete video and each chapter's diagnostic screenshots before publishing. The recorder verifies the Lauki sample imports/assignment, region and reverse, actual resampling and exported session; it also checks the Clinamen stereo Rec WAV recording.

The extension reuses the original Lauki and Clinamen takes and captures the additional Lauki block only. The tiny GTK source supplies a real file URI for the drag; its result and both copies are verified through a native saved session. Requires system GTK 3. The native gesture and dialog coordinates need a local rehearsal on the actual binary.
