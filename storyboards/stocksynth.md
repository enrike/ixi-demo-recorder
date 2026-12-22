# StockSynth — demo storyboard

**Status:** editorial storyboard, ready for automation; not yet implemented as a native recorder profile. Timings are targets only; final SRT timestamps must be measured by the common recorder against actual actions. Source: [StockSynth native application README](https://github.com/enrike/StockSynth/blob/main/README.md). Pin the actual release and verify its session schema, control geometry and behavior before implementing.

## Musical direction

A spatial composition rather than a conventional synthesizer demonstration: start with a calm acoustic landscape, move a listening point through competing sounds, then let autonomous motion create a changing collage. Avoid regular metronomic rhythms. Allow the changes to be audible before moving to the next control.

**Initial material:** four different original sound types in the 16 boxes, with varied positions and levels: soft metallic bell/wood tones, low uneven pulses, airy noise and short irregular crackles. Use samples with different durations and enough complexity for all three playback modes; stagger shapes and positions so a wide microphone circle overlaps several sources while a narrow circle isolates one. Use a conservative master setting and audible, non-clipped output. Load the field and source library into disposable native session before recording; choose one fresh sample on-screen to demonstrate the loading workflow. Keep one or more sources audible during the final sampling and outro.

**YouTube title:** StockSynth — A Spatial Sound Instrument | ixi audio demo

**Description:** StockSynth is a spatial sound instrument by ixi audio. Move a virtual microphone through a field of sixteen sound boxes, explore pitch and stereo position, change playback modes, let the microphone wander autonomously and resample the resulting sound. A native recreation of an ixi audio instrument first made in 2004. Available as Standalone, VST3, LV2 and AU (macOS). Download: https://github.com/enrike/StockSynth/releases — https://www.ixi-audio.net/

**Thumbnail:** a real frame from scene 11, with the microphone circle overlapping multiple visibly sounding coloured boxes; avoid modal file dialogs.

## Scenes and English subtitles

| ID | Target interval | Native actions and listening directions | Permanent English subtitle |
|---|---|---|---|
| 01 | 00:00–00:06 | Open native GUI with prepared field and the microphone resting near a low, gently pulsing sound. Start playback at the opening or before capture; keep audible material under the intro. | ixi audio is an experimental music software and artistic research project. |
| 02 | 00:06–00:15 | Show full field of 16 boxes and the virtual microphone circle, without moving yet. Load a short bell-like sample into one selected box using the native file chooser. | S |
| 03 | 00:15–00:27 | Pick up the microphone; trace a slow irregular curve across two groups. Pause briefly over single boxes and then at the overlap of groups. Drop it on empty ground. | M |
| 04 | 00:27–00:37 | Move the microphone towards a box and gradually away towards the circle edge, keeping another box audible. Show the smooth change in volume. | T |
| 05 | 00:37–00:49 | With microphone fixed, drag an audible box left to right, then vertically; keep it within the circle. Let each change settle. Optionally select two nearby boxes and move together. | H |
| 06 | 00:49–00:58 | Sweep Range from a small circle to a wider one, bringing more sources into the audible mix without clipping. | C |
| 07 | 00:58–01:08 | Switch to Stutter (1). Hold for several seconds; move the microphone slowly over metal and crackle boxes to hear the rapid restarts. | S |
| 08 | 01:08–01:18 | Switch to Gap loop (2); keep the same region audible to expose the short gaps and asynchronous patterns. | G |
| 09 | 01:18–01:28 | Switch to Loop (3), contrasting the more continuous layered sound. Right-click a sounding box to mute and restore it. | L |
| 10 | 01:28–01:39 | Enable Harmonic pitch grid, drag two pitched boxes up and down slowly. Contrast free pitch against grid only if time permits; retain other textures. | A |
| 11 | 01:39–01:55 | Increase range enough to cover the populated field along the autonomous route; enable Auto move (A). Allow music to develop without mouse intervention. Turn Auto move off and put microphone near the cluster centre if it wanders into an empty area. | A |
| 12 | 01:55–02:10 | Select one box only; choose internal output as Sampling source, record about 6 seconds of the evolving mix, stop and wait for the real sample to be assigned. Keep other boxes sounding and bring the new sample into the microphone circle. | R |
| 13 | 02:10–02:21 | Save native session, then demonstrate Rec WAV for a few seconds. Keep Play active and microphone placed where at least two sources sound. | S |
| 14 | 02:21–02:27 | Keep final layered texture audible; leave controls still. | Available as standalone, VST3, LV2 and AU (macOS). |
| 15 | 02:27–02:33 | Continue the same real sound; apply the common 1.5 s fade only at export. | Download at www.ixi-audio.net. |

## Translated subtitles

Use the same scene IDs and actual recorded cue times for all four UTF-8 SRT tracks.

| ID | Spanish (es) | Icelandic (is) | Basque (eu) |
|---|---|---|---|
| 01 | ixi audio es un proyecto de software musical experimental e investigación artística. | ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna. | ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da. |
| 02 | t | o | c |
| 03 | o | v | e |
| 04 | h | e |   |
| 05 | o | r | i |
| 06 | h | a | n |
| 07 | t | u | t |
| 08 | a | p |   |
| 09 | o | o | p |
| 10 |   | p | i |
| 11 | u | t | o |
| 12 | e | s | a |
| 13 | a | v | e |
| 14 | Disponible en versión autónoma, VST3, LV2 y AU (macOS). | Fæst sem sjálfstætt forrit og sem VST3-, LV2- og AU-viðbætur (AU á macOS). | Aplikazio autonomo gisa eta VST3, LV2 eta AU (macOS) plugin gisa eskuragarri. |
| 15 | Descárgalo en www.ixi-audio.net. | Sæktu forritið á www.ixi-audio.net. | Deskargatu www.ixi-audio.net webgunean. |

## Native verification and output

- The profile must use the shared Xvfb/JACK/FFmpeg engine; record the actual native window and actual stereo audio. Generate original local source samples and never commit them.
- Use the common caption styles, the four matching SRTs, 1920 × 1080 hybrid MP4, local YouTube metadata and thumbnail from an actual frame. Preserve the final 1.5-second audio fade.
- Check the real session JSON and sample library after the scripted UI actions, verify non-silent resampled audio and a non-silent outro, and review the scene audio levels. Leave native audio playing through the closing captions.
- Target -16 LUFS integrated and maximum -1 dBTP using the common two-pass fixed-gain exporter; retain dynamics, do not add background music or fabricate audio.
- Do not upload the captures or publish to YouTube; the user reviews and uploads them. The original application repository remains unchanged.
