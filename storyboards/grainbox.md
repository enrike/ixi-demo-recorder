# GrainBox — demo storyboard

**Status:** native automation implemented in [`apps/grainbox.py`](../apps/grainbox.py) and offline-tested; local native capture pending. Timings are targets only; final SRT timestamps must be measured by the common recorder against actual actions. Source: [GrainBox native application README](https://github.com/enrike/GrainBox/blob/main/README.md). The profile is calibrated against the [GrainBox v0.1.0](https://github.com/enrike/GrainBox/tree/v0.1.0) source tag; native interaction still needs rehearsal.

## Musical direction

A gradual transformation from isolated granules into a dense, spatially varied sound cloud, followed by a contrast between two independent sound spaces and a recursive resampling passage. Do not treat this as a conventional rhythmic sequencer. Make the changes in texture, rate and density clearly audible; keep a quieter second layer when necessary.

**Initial material:** create two original, local samples (about 8–12 s each): A, a slowly moving pitched/metallic spectrum with differentiated regions; B, irregular attacks, airy noise and metallic fragments with nonuniform spacing. Both should have waveform landmarks. Load both into a native session before the capture, starting with A active and B off. Set A's initial duration and density to moderate values and B's gain lower than A, so their combination remains balanced. The exact parameter values and positions will be calibrated against the chosen native release. Pitch-grid demonstration uses pitched A; avoid making an unpitched sound appear tuned. Keep A running while B resamples the combined output.

**YouTube title:** GrainBox — Two Granular Sound Spaces | ixi audio demo

**Description:** GrainBox is a granular instrument by ixi audio. Transform two sounds into independent clouds of grains, explore duration, density, rate, randomness, stereo spread and reverb, then resample the mixture and granulate it again. A native recreation of an ixi audio instrument first made in 2004 in SuperCollider. Available for Windows, macOS and Linux as standalone applications and plug-ins in VST3, LV2 and AU formats (AU is macOS-only; formats vary by platform). Download: https://github.com/enrike/GrainBox/releases — https://www.ixi-audio.net/

**Thumbnail:** a real frame from scene 11 showing both waveforms, active grain marks and the coloured control boxes, with no dialogs.

## Scenes and English subtitles

| ID | Target interval | Native actions and listening directions | Permanent English subtitle |
|---|---|---|---|
| 01 | 00:00–00:06 | Open native GUI with both spaces loaded; A audible at modest density, B off. Start Play during or before intro. | ixi audio is an experimental music software and artistic research project. |
| 02 | 00:06–00:15 | Show the two spaces. A has a slowly varying pitched texture; B has dry, irregular percussive/noisy material. Keep B off while introducing A. | GrainBox is a granular instrument with two independent sound spaces. |
| 03 | 00:15–00:27 | Click A and slowly drag its blue position box across waveform landmarks, pausing at contrasting parts. Grain marks should be visible. | Each grain reads a tiny fragment of a sound. The blue box selects its position. |
| 04 | 00:27–00:41 | Drag orange box from longer sparse grains to shorter, denser grains and pause; aim to hear the transition from discrete fragments to a continuous cloud. | The orange box controls grain duration and grains per second. |
| 05 | 00:41–00:54 | Move red rate box from positive speed to half speed, then negative. Avoid leaving rate at zero for long. Return to a useful negative or positive rate. | The red box changes playback speed and can reverse the grains. |
| 06 | 00:54–01:07 | Move the three pale modulation boxes, one at a time: vary duration, playback rate and position. Start from small ranges and increase moderately to expose instability without a wall of sound. | Random variation of grain duration, rate and position creates an evolving texture. |
| 07 | 01:07–01:19 | Move yellow box to spread grains across stereo and adjust amplitude; preserve headroom. | The yellow box sets stereo spread and amplitude. |
| 08 | 01:19–01:33 | Bring in green reverb send, then gently move violet and teal controls to change delay and decay. Pause for the tails. Do not abruptly cut A. | Each space has its own reverb, with adjustable delays and decay. |
| 09 | 01:33–01:47 | Right-click B to switch it on and click it to make it active. In B, shape short, sparse grains from the second sound. Contrast its rhythm with sustained A; retain A throughout. | Switch on the second space and layer a different granular texture. |
| 10 | 01:47–02:00 | In B, narrow the playback region to a distinct burst, scan it with blue position, then widen again as needed. Try Harmonic or Scale pitch grid on pitched A (or B only if its material is pitched), and show rate snapping. | Restrict grains to a region or use a pitch grid to shape their pitches. |
| 11 | 02:00–02:16 | Alternate active A/B with Tab, then move one or two controls slowly in each. Let the two textures coexist with different density, speed and reverb for at least 8 seconds; do not rush this listening passage. | Both spaces play together, with independent controls and reverb. |
| 12 | 02:16–02:33 | Select B as active. Set Sampling source to GrainBox output; record the combined sounds for about 7 seconds, stop, wait for the new sample in B. Keep A running. Move blue and orange in B to fragment the resampled mixture again. | Resample both spaces, then granulate the resulting sound again. |
| 13 | 02:33–02:44 | Save native session and demonstrate Rec WAV; audition a final balanced mixture. Keep the two spaces active. | Save both spaces in a session and record the performance to stereo WAV. |
| 14 | 02:44–02:50 | Leave a steady two-space texture audible underneath the format caption. | Windows, macOS and Linux — standalone and plug-ins.<br>VST3, LV2 and AU (macOS); formats vary by platform. |
| 15 | 02:50–02:56 | Leave sound running through the website caption; apply the common 1.5 s fade in post only. | Download at www.ixi-audio.net. |

## Translated subtitles

Use the same scene IDs and actual recorded cue times for all four UTF-8 SRT tracks.

| ID | Spanish (es) | Icelandic (is) | Basque (eu) |
|---|---|---|---|
| 01 | ixi audio es un proyecto de software musical experimental e investigación artística. | ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna. | ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da. |
| 02 | GrainBox es un instrumento granular con dos espacios sonoros independientes. | GrainBox er kornahljóðfæri með tveimur sjálfstæðum hljóðsvæðum. | GrainBox bi soinu-eremu independenteko tresna granularra da. |
| 03 | Cada grano lee un pequeño fragmento del sonido. La caja azul selecciona su posición. | Hvert korn les lítið brot úr hljóði. Blái reiturinn velur staðsetningu þess. | Grano bakoitzak soinuaren zati txiki bat irakurtzen du. Kutxa urdinak haren posizioa hautatzen du. |
| 04 | La caja naranja controla la duración y cantidad de granos por segundo. | Appelsínuguli reiturinn stýrir lengd korna og fjölda þeirra á sekúndu. | Kutxa laranjak granoen iraupena eta segundoko grano kopurua kontrolatzen ditu. |
| 05 | La caja roja cambia la velocidad de reproducción y puede invertir los granos. | Rauði reiturinn breytir spilunarhraða og getur spilað kornin aftur á bak. | Kutxa gorriak erreprodukzio-abiadura aldatzen du eta granoak alderantzika ditzake. |
| 06 | La variación aleatoria de duración, velocidad y posición crea una textura cambiante. | Tilviljanakennd breyting á lengd, hraða og staðsetningu korna skapar síbreytilega áferð. | Granoen iraupenaren, abiaduraren eta posizioaren ausazko aldaketek ehundura aldakorra sortzen dute. |
| 07 | La caja amarilla controla la amplitud estéreo y el nivel sonoro. | Guli reiturinn stýrir víðómsbreidd og hljóðstyrk. | Kutxa horiak estereo-zabalera eta soinu-maila kontrolatzen ditu. |
| 08 | Cada espacio tiene su propia reverberación, con retardos y decaimiento ajustables. | Hvort svæði hefur sinn bergmálshljóm með stillanlegum töfum og deyfingu. | Eremu bakoitzak bere erreberberazioa du, atzerapen eta desintegrazio doigarriekin. |
| 09 | Activa el segundo espacio y superpón una textura granular diferente. | Kveiktu á seinna svæðinu og leggðu aðra kornáferð yfir. | Aktibatu bigarren eremua eta gainjarri beste ehundura granular bat. |
| 10 | Limita los granos a una región o utiliza una rejilla tonal para definir sus alturas. | Takmarkaðu korn við svæði eða notaðu tónhæðarnet til að móta tónhæð þeirra. | Mugatu granoak eremu batera edo erabili tonu-altueraren sareta haien altuerak moldatzeko. |
| 11 | Los dos espacios suenan conjuntamente, con controles y reverberación independientes. | Bæði svæðin spila saman með sjálfstæðum stýringum og bergmálshljómi. | Bi eremuek batera jotzen dute, kontrol eta erreberberazio independenteekin. |
| 12 | Remuestrea los dos espacios y vuelve a granularizar el sonido resultante. | Endursamplaðu bæði svæðin og kornavinnðu hljóðið sem verður til aftur. | Berriz lagindu bi eremuak eta bihurtu sortutako soinua berriro grano. |
| 13 | Guarda los dos espacios en una sesión y graba la interpretación en WAV estéreo. | Vistaðu bæði svæðin í vinnulotu og taktu flutninginn upp í steríó WAV. | Gorde bi eremuak saio batean eta grabatu emanaldia WAV estereo formatuan. |
| 14 | Windows, macOS y Linux — aplicación autónoma y plugins.<br>VST3, LV2 y AU (macOS); según la plataforma. | Windows, macOS og Linux — sjálfstætt forrit og viðbætur.<br>VST3, LV2 og AU (macOS); eftir stýrikerfi. | Windows, macOS eta Linux — aplikazio autonomoa eta pluginak.<br>VST3, LV2 eta AU (macOS); plataformaren arabera. |
| 15 | Descárgalo en www.ixi-audio.net. | Sæktu forritið á www.ixi-audio.net. | Deskargatu www.ixi-audio.net webgunean. |

## Native verification and output

- The profile must use the shared Xvfb/JACK/FFmpeg engine; record the actual native window and actual stereo audio. Generate original local source samples and never commit them.
- Use the common caption styles, the four matching SRTs, 1920 × 1080 hybrid MP4, local YouTube metadata and thumbnail from an actual frame. Preserve the final 1.5-second audio fade.
- Check the real session JSON and sample library after the scripted UI actions, verify non-silent resampled audio and a non-silent outro, and review the scene audio levels. Leave native audio playing through the closing captions.
- Target -16 LUFS integrated and maximum -1 dBTP using the common two-pass fixed-gain exporter; retain dynamics, do not add background music or fabricate audio.
- Do not upload the captures or publish to YouTube; the user reviews and uploads them. The original application repository remains unchanged.
