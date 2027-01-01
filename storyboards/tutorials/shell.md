# SHELL — instrument tutorial: looping and resampling
Source: [SHELL](https://github.com/enrike/Shell), native 0.1.0 development interface, updated points and grouped Shape card. [Common controls](../ixi-tutorial.md).
Target: 4:25. Use original test samples in the eight-buffer field, with an independent protected loop throughout.

## 00:00–00:25 | Eight sound buffers
**Action:** Show the eight shapes, select one and show its waveform in the Shape card.
- **EN:** SHELL is an instrument with eight independent looping sound buffers. Each shape represents one buffer and clicking the shape selects it rather than triggering it. This tutorial explores the features specific to SHELL; the general ixi tutorial explains the shared controls.
- **ES:** SHELL es un instrumento con ocho buffers de sonido independientes que se reproducen en bucle. Cada figura representa un buffer y al hacer clic en ella se selecciona en lugar de dispararse. Este tutorial explora las funciones específicas de SHELL; el tutorial general de ixi explica los controles comunes.
- **IS:** SHELL er hljóðfæri með átta sjálfstæðum hljóðminnum sem spilast í lykkju. Hvert form táknar eitt hljóðminni og með því að smella á formið veljum við það í stað þess að ræsa það. Hér skoðum við eiginleika SHELL; almenna kennslumyndbandið um ixi útskýrir sameiginlegar stýringar.
- **EU:** SHELL begiztan erreproduzitzen diren zortzi soinu-buffer independenteko instrumentua da. Figura bakoitzak buffer bat irudikatzen du eta figuran klik egitean hautatu egiten dugu, abiarazi beharrean. Tutorial honek SHELLen funtzio bereziak aztertzen ditu; ixi-ren tutorial orokorrak kontrol komunak azaltzen ditu.

## 00:25–00:54 | Spatial mixing
**Action:** Move a sounding shape horizontally, then vertically; adjust its volume with the wheel.
- **EN:** Move a shape horizontally to change its stereo position. Move it vertically to change the pitch and playback speed, like a tape loop. The mouse wheel changes its size and its volume. The other buffers continue to play independently while we transform this sound.
- **ES:** Mueve una figura horizontalmente para cambiar su posición estéreo. Muévela verticalmente para cambiar la altura tonal y la velocidad de reproducción, como en un bucle de cinta. La rueda del ratón cambia su tamaño y su volumen. Los otros buffers siguen reproduciéndose independientemente mientras transformamos este sonido.
- **IS:** Færðu form lárétt til að breyta víðómsstöðu þess. Færðu það lóðrétt til að breyta tónhæð og spilunarhraða, eins og í segulbandslykkju. Músarhjólið breytir stærð þess og hljóðstyrk. Hin hljóðminnin halda áfram að spilast sjálfstætt meðan við mótum þetta hljóð.
- **EU:** Mugitu figura horizontalki haren estereo-posizioa aldatzeko. Mugitu bertikalki tonu-altuera eta erreprodukzio-abiadura aldatzeko, zinta-begizta batean bezala. Saguaren gurpilak tamaina eta bolumena aldatzen ditu. Gainerako bufferrek modu independentean jotzen jarraitzen dute soinu hau eraldatzen dugun bitartean.

## 00:54–01:20 | Points as delayed copies
**Action:** Select shape two; drag a point out of the left edge, then move it up and right; pull out another point.
- **EN:** When you select a shape, the points editor appears over the field. Drag a point out of the starting position on the left to create another voice from the same buffer. Its height determines its relative pitch, and its horizontal position determines when the copy enters within the loop, in quarter-beat steps. You can pull out up to four points.
- **ES:** Cuando seleccionas una figura, aparece el editor de puntos sobre el campo. Arrastra un punto desde la posición inicial a la izquierda para crear otra voz a partir del mismo buffer. Su altura determina su afinación relativa y su posición horizontal determina cuándo entra la copia dentro del bucle, en pasos de un cuarto de pulso. Puedes extraer hasta cuatro puntos.
- **IS:** Þegar þú velur form birtist punktaritillinn yfir sviðinu. Dragðu punkt út frá upphafsstaðnum vinstra megin til að búa til aðra rödd úr sama hljóðminni. Hæð hans ræður hlutfallslegri tónhæð og lárétt staða ræður hvenær afritið kemur inn í lykkjuna, í skrefum sem nema fjórðungi úr slagi. Þú getur dregið út allt að fjóra punkta.
- **EU:** Figura bat hautatzen duzunean, puntuen editorea eremuaren gainean agertzen da. Arrastatu puntu bat ezkerreko hasierako posiziotik buffer beretik beste ahots bat sortzeko. Haren altuerak afinazio erlatiboa zehazten du eta posizio horizontalak kopia begiztan noiz sartzen den zehazten du, pultsu laurdeneko urratsetan. Gehienez lau puntu atera ditzakezu.

## 01:20–01:50 | Shape the copies
**Action:** Lower a point's volume with the wheel, then drag a point back to its starting position; reduce Chance and try a random fill colour.
- **EN:** Use the wheel over a point to change the volume of that copy without changing the others. Drag a point back to the start to remove it. Chance makes the added voices sound only on some repetitions; the original voice keeps playing. Fill colour shapes the tone and drive of the sound and spreads its copies across stereo.
- **ES:** Usa la rueda sobre un punto para cambiar el volumen de esa copia sin cambiar las demás. Arrastra un punto de vuelta al inicio para eliminarlo. Chance hace que las voces añadidas suenen solo en algunas repeticiones; la voz original sigue sonando. El color de relleno modifica el timbre y la saturación del sonido y distribuye sus copias en el espacio estéreo.
- **IS:** Notaðu músarhjólið yfir punkti til að breyta hljóðstyrk afritsins án þess að breyta hinum. Dragðu punkt aftur á upphafsstaðinn til að fjarlægja hann. Chance ræður því hvort viðbótarraddirnar hljóma í hverri endurtekningu; upphaflega röddin heldur áfram. Fylliliturinn mótar tónblæ og bjögun hljóðsins og dreifir afritunum í víðómi.
- **EU:** Erabili gurpila puntu baten gainean kopia horren bolumena aldatzeko, besteak aldatu gabe. Arrastatu puntua hasierara hura ezabatzeko. Chance aukerak ahots gehigarriak errepikapen batzuetan soilik entzutea ahalbidetzen du; jatorrizko ahotsak jotzen jarraitzen du. Betetze-koloreak soinuaren tinbrea eta saturazioa moldatzen ditu eta kopiak estereo-espazioan banatzen ditu.

## 01:50–02:15 | Loop direction and timing
**Action:** Select shape four, cycle Forward, Reverse and Mirror, then select Beat and Bar before returning to Free.
- **EN:** Each loop can play forward, backward, or alternate both directions in Mirror mode. Beat and Bar align the start of each repetition with the rhythmic grid, leaving silence when necessary. In Free mode each loop starts again as soon as it ends, so different pitches can drift apart.
- **ES:** Cada bucle puede reproducirse hacia delante, hacia atrás o alternar ambas direcciones con Mirror. Beat y Bar sincronizan el inicio de cada repetición con el pulso o el compás, dejando silencio cuando es necesario. En modo Free cada bucle vuelve a empezar al terminar, de modo que diferentes afinaciones pueden desfasarse.
- **IS:** Hver lykkja getur spilast áfram, afturábak eða til skiptis í báðar áttir með Mirror. Beat og Bar samstilla upphaf hverrar endurtekningar við taktinn og skilja eftir þögn ef þörf krefur. Í Free hefst hver lykkja aftur um leið og henni lýkur, svo ólík tónhæð getur fært lykkjurnar úr takti.
- **EU:** Begizta bakoitza aurrerantz, atzerantz edo bi noranzkoak txandakatuz erreproduzi daiteke Mirror moduarekin. Beat eta Bar aukerek errepikapen bakoitzaren hasiera pultsuarekin edo konpasarekin sinkronizatzen dute, behar denean isilunea utziz. Free moduan begizta bakoitza amaitzean berriz hasten da, eta afinazio desberdinek begiztak desfasatu ditzakete.

## 02:15–02:41 | Record a movement
**Action:** Hold Control and drag shape three along a short path. Let it repeat, then inspect its movement controls.
- **EN:** Hold Control while you drag a shape to record its movement. Release the mouse and the path repeats automatically, changing both pan and pitch. The Speed control changes how quickly the path is repeated, and Clear movement removes it.
- **ES:** Mantén pulsada la tecla Control mientras arrastras una figura para grabar su movimiento. Suelta el ratón y la trayectoria se repite automáticamente, cambiando tanto el panorama como la afinación. El control Speed cambia la velocidad de repetición de la trayectoria y Clear movement la elimina.
- **IS:** Haltu Control niðri meðan þú dregur form til að taka upp hreyfingu þess. Slepptu músinni og ferillinn endurtekur sig sjálfkrafa og breytir bæði víðómsstöðu og tónhæð. Speed stýrir hraða ferilsins og Clear movement fjarlægir hann.
- **EU:** Mantendu Control sakatuta figura bat arrastatzen duzun bitartean haren mugimendua grabatzeko. Askatu sagua eta ibilbidea automatikoki errepikatzen da, panorama eta afinazioa aldatuz. Speed kontrolak ibilbidearen errepikapen-abiadura aldatzen du eta Clear movement aukerak hura ezabatzen du.

## 02:41–03:15 | The sampling sequence
**Action:** Highlight the sequence, extend slot one by two beats, disable slot two, adjust BPM and briefly select bars before returning to beats.
- **EN:** The sequence at the top determines the length of new recordings, not the length of the loops already stored in the shapes. Drag a square down to record for more beats. Right-click a slot to switch it off or on. Drag the tempo value vertically to change the sampling tempo. Switch from beats to bars for recordings four times as long at the same tempo.
- **ES:** La secuencia de arriba determina la duración de las nuevas grabaciones, no la de los bucles ya almacenados en las figuras. Arrastra un cuadrado hacia abajo para grabar durante más pulsos. Haz clic derecho en una casilla para desactivarla o activarla. Arrastra verticalmente el valor del tempo para cambiar el tempo del muestreo. Cambia de pulsos a compases para obtener grabaciones cuatro veces más largas con el mismo tempo.
- **IS:** Runan efst ákvarðar lengd nýrra upptakna, ekki lengd lykkjanna sem þegar eru geymdar í formunum. Dragðu ferning niður til að taka upp í fleiri slög. Hægrismelltu á reit til að slökkva eða kveikja á honum. Dragðu tempógildið lóðrétt til að breyta hraða sýnatökunnar. Skiptu úr slögum í takta til að fá fjórfalt lengri upptökur á sama hraða.
- **EU:** Goiko sekuentziak grabazio berrien luzera zehazten du, ez figuretan dagoeneko gordetako begiztena. Arrastatu karratua beherantz pultsu gehiagotan grabatzeko. Egin eskuineko klik laukian hura desaktibatzeko edo aktibatzeko. Arrastatu tempoaren balioa bertikalki laginketaren tempoa aldatzeko. Aldatu pultsuetatik konpasetara tempo berean lau aldiz luzeago grabatzeko.

## 03:15–03:55 | Protect sounds and resample
**Action:** Show a protected buffer and protect another. Select Shell output, show Overdub without enabling it, start sampling and stop after new loops arrive.
- **EN:** Protect keeps a buffer from being overwritten when sampling. Select the output of SHELL as the recording source to sample the instrument itself. With Overdub enabled, new audio is layered onto an existing buffer instead of replacing it. When sampling is active, each completed recording goes to the next unprotected shape. Stop sampling once the new loops have joined the mix.
- **ES:** Protect impide que se sobrescriba un buffer durante el muestreo. Selecciona la salida de SHELL como fuente de grabación para muestrear el propio instrumento. Con Overdub activado, el audio nuevo se superpone al del buffer en lugar de sustituirlo. Mientras el muestreo está activo, cada grabación completada pasa a la siguiente figura sin proteger. Detén el muestreo cuando los nuevos bucles se hayan incorporado a la mezcla.
- **IS:** Protect verndar hljóðminni gegn yfirskrift við sýnatöku. Veldu úttak SHELL sem upptökugjafa til að taka sýni úr hljóðfærinu sjálfu. Með Overdub virkt bætist nýtt hljóð við hljóðminnið í stað þess að koma í stað gamla hljóðsins. Þegar sýnataka er virk fer hver fullgerð upptaka í næsta óvarða form. Stöðvaðu sýnatökuna þegar nýju lykkjurnar hafa bæst við hljóðblönduna.
- **EU:** Protect aukerak buffer bat laginketan gainidaztea eragozten du. Hautatu SHELLen irteera grabazio-iturri gisa instrumentua bera lagintzeko. Overdub aktibatuta, audio berria bufferrean dagoenari gehitzen zaio, hura ordezkatu beharrean. Laginketa aktibo dagoenean, amaitutako grabazio bakoitza babestu gabeko hurrengo figurara doa. Gelditu laginketa begizta berriak nahasketan sartu direnean.

## 03:55–04:19 | Play the new material
**Action:** Move one newly recorded shape, then listen with the stable protected loops and moving shape.
- **EN:** The recording has become another loop that we can move and transform like all the others. Combine the original sounds, delayed copies and recorded movements to create a texture that evolves over time.
- **ES:** La grabación se ha convertido en otro bucle que podemos mover y transformar como todos los demás. Combina los sonidos originales, las copias retardadas y los movimientos grabados para crear una textura que evoluciona con el tiempo.
- **IS:** Upptakan er orðin að annarri lykkju sem við getum fært og mótað eins og hinar. Sameinaðu upprunalegu hljóðin, tafin afrit og upptökur af hreyfingum til að skapa hljóðáferð sem þróast með tímanum.
- **EU:** Grabazioa beste begizta bat bihurtu da, gainerakoak bezala mugitu eta eralda dezakeguna. Konbinatu jatorrizko soinuak, kopia atzeratuak eta grabatutako mugimenduak denborarekin garatzen den testura bat sortzeko.

## 04:19–04:25 | End
**Action:** Flat ixi logo and URL; real sound fades. No narration.
