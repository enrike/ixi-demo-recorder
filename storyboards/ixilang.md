# ixi lang — live coding performance

Target: [ixi lang web 0.1](https://www.ixi-audio.net/ixilang/ixi-lang-web.html),
the browser adaptation of Thor Magnusson's ixi lang. Real editor, actual
keyboard input, actual built-in sample bank and Web Audio. No external
soundtrack. The original source repositories are not modified.

The performance grows from sparse, spatially separated, unequal sample
cycles. Scores are written and evaluated as they sound; the other agents
continue running. Leave time to hear each result rather than listing features.

## Landscape (approximately 2 minutes)

| Scene | On-screen performance |
| --- | --- |
| Intro | Start audio and establish the first sparse rhythm before capture |
| Language | Identify ixi lang and its approach to live coding |
| Samples | Show letters and rests in the first running score |
| Cycles | Add an independent sample pattern with different length |
| Melody | Add a slower pitched wood voice |
| Concrete | Add an amplitude-modulated looping sample |
| Rewrite | Shift, reverse and shuffle existing scores |
| Space | Stretch the rhythm, transpose and vary stereo position |
| Effects | Add reverb and delay without stopping the other agents |
| Sleep | Pause and resume one agent while the others play |
| Future | Schedule six automatic shifts at two-second intervals |
| Listen | Allow the composition to continue |
| Online / Link | Browser availability and direct URL over continuing music, final fade |

## Portrait (approximately 35–45 seconds)

A separate live take, not a crop of the finished landscape video.
The 900×720 browser is captured without browser chrome and reframed to
1080×1920; the editor's short lines fill the left crop while the right crop
shows the real agent cards and pulsing score events. No music overlays or
explanatory subtitles; the original logo, app name and website appear only
as social branding. Five Instagram photos from the real capture.

1. Begin with the existing first sample agent; type the independent rhythm.
2. Add the pitched voice and reverb.
3. Shift the rhythm and reverse the melody live.
4. Type a scheduled transformation; let it repeatedly rewrite the score.
5. Pan to the actual active agents and close with the URL over the sound.

## Original performance code

The following lists the commands used across both scripts (the two future
commands are alternatives; never scheduled together in the recording).
Spaces are part of the scores.

```text
tempo 88
scale minor
dust -> |b    x    |<28>
iron -> | d    s      |<82>
wood -> wood[1   5   3  ]*2
air -> snow{0 3 1 4 0}*3
>shift iron 3
reverse wood
shake dust
* iron 1.5
- wood 5
< wood 2486
wood >> reverbL
iron >> delay
doze iron
perk iron
future 2:6 >> >shift iron 2
future 1.5:6 >> >shift iron 2
```

## Four-language caption text

**EN:** ixi audio is an experimental music software and artistic research project.

**ES:** ixi audio es un proyecto de software musical experimental e investigación artística.

**IS:** ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.

**EU:** ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da.

**EN:** ixi lang — a live coding language for musical performance by Thor Magnusson / ixi audio.

**ES:** ixi lang — un lenguaje de live coding para la interpretación musical de Thor Magnusson / ixi audio.

**IS:** ixi lang — forritunarmál fyrir lifandi tónlistarflutning eftir Thor Magnusson / ixi audio.

**EU:** ixi lang — Thor Magnusson / ixi audio-ren zuzeneko musika-koderako lengoaia.

**EN:** Letters trigger samples. Spaces and dots leave time between sounds.

**ES:** Las letras disparan muestras. Los espacios y puntos dejan tiempo entre sonidos.

**IS:** Stafir kveikja á hljóðsýnum. Bil og punktar skilja eftir tíma milli hljóða.

**EU:** Letrek laginak abiarazten dituzte. Zuriuneek eta puntuek tartea uzten dute soinuen artean.

**EN:** Independent agents repeat scores of unequal lengths, creating shifting rhythms.

**ES:** Agentes independientes repiten partituras de distinta duración y crean ritmos cambiantes.

**IS:** Óháðir gerendur endurtaka mislangar nótnaraðir og skapa breytilegan takt.

**EU:** Agente independenteek iraupen desberdineko partiturak errepikatu eta erritmo aldakorrak sortzen dituzte.

**EN:** Numbers describe melodic pitches in the current scale.

**ES:** Los números indican las alturas melódicas en la escala activa.

**IS:** Tölurnar tákna tónhæðir laglínunnar í virka tónstiganum.

**EU:** Zenbakiek unean uneko eskalako tonu melodikoak adierazten dituzte.

**EN:** A concrete score controls the amplitude of a looping sample.

**ES:** Una partitura concreta controla la amplitud de una muestra en bucle.

**IS:** Steinsteypt nótnaröð stýrir hljóðstyrk hljóðsýnis sem endurtekur sig.

**EU:** Partitura konkretu batek begiztan dagoen laginaren anplitudea kontrolatzen du.

**EN:** Change a score while it plays: shift, reverse or shuffle its events.

**ES:** Transforma una partitura mientras suena: desplaza, invierte o mezcla sus eventos.

**IS:** Breyttu röðinni meðan hún hljómar: hliðraðu, snúðu við eða stokkaðu atburðina.

**EU:** Eraldatu partitura jotzen ari den bitartean: desplazatu, irauli edo nahastu gertaerak.

**EN:** Small changes in timing, pitch and stereo position reshape the texture.

**ES:** Pequeños cambios de tiempo, afinación y posición estéreo transforman la textura.

**IS:** Smávægilegar breytingar á tíma, tónhæð og staðsetningu í víðómi móta áferðina.

**EU:** Denboraren, tonuaren eta estereo-kokapenaren aldaketa txikiek testura eraldatzen dute.

**EN:** Add reverb and delay without interrupting the other agents.

**ES:** Añade reverberación y delay sin interrumpir los demás agentes.

**IS:** Bættu við endurómun og seinkun án þess að trufla hina gerendurna.

**EU:** Gehitu erreberberazioa eta atzerapena gainerako agenteak eten gabe.

**EN:** Doze and perk put agents to sleep and wake them up.

**ES:** Doze y perk permiten dormir y despertar a los agentes.

**IS:** Doze og perk svæfa gerendurna og vekja þá aftur.

**EU:** Doze eta perk komandoek agenteak loarazi eta berriz esnatzen dituzte.

**EN:** Schedule future transformations and let the code keep performing.

**ES:** Programa transformaciones futuras y deja que el código siga interpretando.

**IS:** Tímasettu breytingar fram í tímann og leyfðu kóðanum að halda áfram að spila.

**EU:** Programatu geroko eraldaketak eta utzi kodeari jotzen jarraitzen.

**EN:** Listen to the pattern continually reorganising itself.

**ES:** Escucha cómo el patrón se reorganiza continuamente.

**IS:** Hlustaðu á mynstrið endurskipuleggja sig stöðugt.

**EU:** Entzun patroia etengabe berrantolatzen den bitartean.

**EN:** Play ixi lang online in your browser. No installation required.

**ES:** Usa ixi lang en línea desde el navegador. No requiere instalación.

**IS:** Notaðu ixi lang á netinu í vafranum. Engrar uppsetningar er þörf.

**EU:** Erabili ixi lang sarean, arakatzailean. Ez du instalaziorik behar.

**EN:** www.ixi-audio.net/ixilang/ixi-lang-web.html

**ES:** www.ixi-audio.net/ixilang/ixi-lang-web.html

**IS:** www.ixi-audio.net/ixilang/ixi-lang-web.html

**EU:** www.ixi-audio.net/ixilang/ixi-lang-web.html

**EN:** ixi audio — experimental music software and artistic research.

**ES:** ixi audio — software musical experimental e investigación artística.

**IS:** ixi audio — tilraunakenndur tónlistarhugbúnaður og listrannsóknir.

**EU:** ixi audio — musika-software esperimentala eta ikerketa artistikoa.

