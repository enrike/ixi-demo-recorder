# StockSynth — demo storyboard

**Status:** native automation implemented in [`apps/stocksynth.py`](../apps/stocksynth.py) and offline-tested; local native capture pending. Timings are targets only; final SRT timestamps must be measured by the common recorder against actual actions. Source: [StockSynth native application README](https://github.com/enrike/StockSynth/blob/main/README.md). The profile is calibrated against the [StockSynth v0.2.1](https://github.com/enrike/StockSynth/tree/v0.2.1) source tag; native interaction still needs rehearsal.

## Musical direction

A spatial composition rather than a conventional synthesizer demonstration: start with a calm acoustic landscape, move a listening point through competing sounds, then let autonomous motion create a changing collage. Avoid regular metronomic rhythms. Allow the changes to be audible before moving to the next control.

**Initial material:** four different original sound types in the 16 boxes, with varied positions and levels: soft metallic bell/wood tones, low uneven pulses, airy noise and short irregular crackles. Use samples with different durations and enough complexity for all three playback modes; stagger shapes and positions so a wide microphone circle overlaps several sources while a narrow circle isolates one. Use a conservative master setting and audible, non-clipped output. Load the field and source library into disposable native session before recording; choose one fresh sample on-screen to demonstrate the loading workflow. Keep one or more sources audible during the final sampling and outro.

**YouTube title:** StockSynth — A Spatial Sound Instrument | ixi audio demo

**Description:** StockSynth is a spatial sound instrument by ixi audio. Move a virtual microphone through a field of sixteen sound boxes, explore pitch and stereo position, change playback modes, let the microphone wander autonomously and resample the resulting sound. A native recreation of an ixi audio instrument first made in 2004. Available for Windows, macOS and Linux as standalone applications and plug-ins in VST3, LV2 and AU formats (AU is macOS-only; formats vary by platform). Download: https://github.com/enrike/StockSynth/releases — https://www.ixi-audio.net/

**Thumbnail:** a real frame from scene 11, with the microphone circle overlapping multiple visibly sounding coloured boxes; avoid modal file dialogs.

## Scenes and English subtitles

| ID | Target interval | Native actions and listening directions | Permanent English subtitle |
|---|---|---|---|
| 01 | 00:00–00:06 | Open native GUI with prepared field and the microphone resting near a low, gently pulsing sound. Start playback at the opening or before capture; keep audible material under the intro. | ixi audio is an experimental music software and artistic research project. |
| 02 | 00:06–00:15 | Show full field of 16 boxes and the virtual microphone circle, without moving yet. Load a short bell-like sample into one selected box using the native file chooser. | StockSynth turns a field of sound boxes into an instrument. |
| 03 | 00:15–00:27 | Pick up the microphone; trace a slow irregular curve across two groups. Pause briefly over single boxes and then at the overlap of groups. Drop it on empty ground. | Move the virtual microphone to listen to the boxes inside its circle. |
| 04 | 00:27–00:37 | Move the microphone towards a box and gradually away towards the circle edge, keeping another box audible. Show the smooth change in volume. | The closer a box is to the centre, the louder it sounds. |
| 05 | 00:37–00:49 | With microphone fixed, drag an audible box left to right, then vertically; keep it within the circle. Let each change settle. Optionally select two nearby boxes and move together. | Horizontal position controls stereo pan; vertical position controls pitch. |
| 06 | 00:49–00:58 | Sweep Range from a small circle to a wider one, bringing more sources into the audible mix without clipping. | Change the microphone's range to hear more or fewer sounds. |
| 07 | 00:58–01:08 | Switch to Stutter (1). Hold for several seconds; move the microphone slowly over metal and crackle boxes to hear the rapid restarts. | Stutter mode retriggers each sample fifteen times per second. |
| 08 | 01:08–01:18 | Switch to Gap loop (2); keep the same region audible to expose the short gaps and asynchronous patterns. | Gap loop repeats each complete sample with a short gap. |
| 09 | 01:18–01:28 | Switch to Loop (3), contrasting the more continuous layered sound. Right-click a sounding box to mute and restore it. | Loop mode plays continuously. Right-click a box to mute or restore it. |
| 10 | 01:28–01:39 | Enable Harmonic pitch grid, drag two pitched boxes up and down slowly. Contrast free pitch against grid only if time permits; retain other textures. | A pitch grid can constrain the boxes to musical pitches. |
| 11 | 01:39–01:55 | Increase range enough to cover the populated field along the autonomous route; enable Auto move (A). Allow music to develop without mouse intervention. Turn Auto move off and put microphone near the cluster centre if it wanders into an empty area. | Auto move lets the microphone wander and the field play itself. |
| 12 | 01:55–02:10 | Select one box only; choose internal output as Sampling source, record about 6 seconds of the evolving mix, stop and wait for the real sample to be assigned. Keep other boxes sounding and bring the new sample into the microphone circle. | Resample the instrument's own output and assign it to a box. |
| 13 | 02:10–02:21 | Save native session, then demonstrate Rec WAV for a few seconds. Keep Play active and microphone placed where at least two sources sound. | Save the field as a session and record your performance to stereo WAV. |
| 14 | 02:21–02:27 | Keep final layered texture audible; leave controls still. | Windows, macOS and Linux — standalone and plug-ins.<br>VST3, LV2 and AU (macOS); formats vary by platform. |
| 15 | 02:27–02:33 | Continue the same real sound; apply the common 1.5 s fade only at export. | Download at www.ixi-audio.net. |

## Translated subtitles

Use the same scene IDs and actual recorded cue times for all four UTF-8 SRT tracks.

| ID | Spanish (es) | Icelandic (is) | Basque (eu) |
|---|---|---|---|
| 01 | ixi audio es un proyecto de software musical experimental e investigación artística. | ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna. | ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da. |
| 02 | StockSynth convierte un campo de cajas sonoras en un instrumento. | StockSynth breytir svæði hljóðreita í hljóðfæri. | StockSynthek soinu-kutxen eremua musika-tresna bihurtzen du. |
| 03 | Mueve el micrófono virtual para escuchar las cajas dentro del círculo. | Færðu sýndarhljóðnemann til að hlusta á reitina innan hringsins. | Mugitu mikrofono birtuala zirkuluaren barruko kutxak entzuteko. |
| 04 | Cuanto más cerca del centro está una caja, más fuerte suena. | Því nær miðjunni sem reitur er, því hærra hljómar hann. | Kutxa erdigunetik zenbat eta hurbilago egon, orduan eta ozenago entzuten da. |
| 05 | La posición horizontal controla el panorama estéreo; la vertical, la altura tonal. | Lárétt staðsetning stýrir víðómsstaðsetningu; lóðrétt staðsetning stýrir tónhæð. | Posizio horizontalak estereo-panorama kontrolatzen du; bertikalak tonu-altuera. |
| 06 | Cambia el alcance del micrófono para escuchar más o menos sonidos. | Breyttu drægi hljóðnemans til að heyra fleiri eða færri hljóð. | Aldatu mikrofonoaren irismena soinu gehiago edo gutxiago entzuteko. |
| 07 | Stutter vuelve a disparar cada muestra quince veces por segundo. | Stutter-stillingin endurræsir hvert hljóðsýni fimmtán sinnum á sekúndu. | Stutter moduak lagin bakoitza segundoko hamabost aldiz berrabiarazten du. |
| 08 | Gap loop repite cada muestra completa con una breve pausa. | Gap loop endurtekur hvert hljóðsýni í heild með stuttu hléi. | Gap loop moduak lagin osoa errepikatzen du etenaldi labur batekin. |
| 09 | Loop reproduce continuamente. Haz clic derecho para silenciar o reactivar una caja. | Loop spilar samfellt. Hægrismelltu á reit til að slökkva eða kveikja á honum. | Loop moduak etengabe jotzen du. Egin eskuineko klik kutxa isilarazteko edo berraktibatzeko. |
| 10 | Una rejilla tonal permite ajustar las cajas a alturas musicales. | Tónhæðarnet getur bundið reitina við ákveðnar tónhæðir. | Tonu-altueraren saretak kutxak musika-altuera jakinetara egokitu ditzake. |
| 11 | Auto move permite que el micrófono recorra el campo y este suene por sí solo. | Auto move lætur hljóðnemann reika og svæðið spila af sjálfu sér. | Auto move aukerak mikrofonoa noraezean ibiltzen uzten du, eremuak bere kasa jo dezan. |
| 12 | Remuestrea la salida del instrumento y asígnala a una caja. | Endursamplaðu úttak hljóðfærisins og úthlutaðu því á reit. | Berriz lagindu tresnaren irteera eta esleitu kutxa bati. |
| 13 | Guarda el campo como sesión y graba la interpretación en WAV estéreo. | Vistaðu svæðið sem vinnulotu og taktu flutninginn upp í steríó WAV. | Gorde eremua saio gisa eta grabatu emanaldia WAV estereo formatuan. |
| 14 | Windows, macOS y Linux — aplicación autónoma y plugins.<br>VST3, LV2 y AU (macOS); según la plataforma. | Windows, macOS og Linux — sjálfstætt forrit og viðbætur.<br>VST3, LV2 og AU (macOS); eftir stýrikerfi. | Windows, macOS eta Linux — aplikazio autonomoa eta pluginak.<br>VST3, LV2 eta AU (macOS); plataformaren arabera. |
| 15 | Descárgalo en www.ixi-audio.net. | Sæktu forritið á www.ixi-audio.net. | Deskargatu www.ixi-audio.net webgunean. |

## Native verification and output

- The profile must use the shared Xvfb/JACK/FFmpeg engine; record the actual native window and actual stereo audio. Generate original local source samples and never commit them.
- Use the common caption styles, the four matching SRTs, 1920 × 1080 hybrid MP4, local YouTube metadata and thumbnail from an actual frame. Preserve the final 1.5-second audio fade.
- Check the real session JSON and sample library after the scripted UI actions, verify non-silent resampled audio and a non-silent outro, and review the scene audio levels. Leave native audio playing through the closing captions.
- Target -16 LUFS integrated and maximum -1 dBTP using the common two-pass fixed-gain exporter; retain dynamics, do not add background music or fabricate audio.
- Do not upload the captures or publish to YouTube; the user reviews and uploads them. The original application repository remains unchanged.
