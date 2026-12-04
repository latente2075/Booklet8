# booklet8

**Italiano** · [English](README.md)

Crea un **booklet a 8 pagine su un singolo foglio A4** (mini-zine a un solo taglio) a partire dalle tue foto, con un **bordo bianco identico su tutte le pagine** che tiene conto dell'area di stampa reale della stampante.

![Booklet preview](booklet8.png)

L'output è un PDF A4 orizzontale pronto da stampare, da piegare e tagliare una volta sola.

---

## Il problema: l'area di stampa

Ogni stampante ha un **margine non stampabile**: una fascia lungo i bordi del foglio dove non riesce a depositare inchiostro. Di solito è di pochi millimetri, ma varia da modello a modello e spesso **non è uguale su tutti i lati** (il margine inferiore, in molte stampanti a getto d'inchiostro, è il più grande).

I programmi di impaginazione per booklet di solito ignorano questo fatto. Il risultato:

- le pagine sul perimetro del foglio hanno il bordo bianco **più largo o più stretto** delle pagine interne;
- parte dell'immagine rischia di essere **tagliata** dalla stampante;
- il bordo cambia da pagina a pagina e il libretto finito sembra impreciso.

booklet8 parte dall'idea opposta: **il bordo lo decidi tu, in millimetri, ed è lo stesso su ogni pagina.**

---

## Come funziona la gestione dell'area di stampa

### 1. Il foglio è una griglia di celle

Il foglio A4 orizzontale (297 × 210 mm) è diviso in 4 colonne × 2 righe. Ogni **cella** misura **74,25 × 105 mm** e corrisponde a una pagina del libretto.

### 2. Il bordo si applica dentro ogni cella

Il bordo *b* non è un margine del foglio: è un **margine della pagina**. Ogni foto viene piazzata nella propria cella, ridotta di *b* su tutti e quattro i lati.

Con *b* = 6 mm, per esempio, l'area utile di ogni pagina singola è **62,25 × 93 mm**, e la distanza dell'immagine dal bordo della sua cella è esattamente 6 mm, a prescindere che la pagina sia al centro del foglio o sul perimetro.

Così tutte le pagine hanno lo stesso bordo, e una volta piegato e rifilato il libretto lo mantiene identico ovunque.

### 3. La regola fondamentale: bordo ≥ margine della stampante

Le pagine sul perimetro del foglio hanno il proprio bordo *b* che coincide con il bordo fisico della carta. Se la stampante non può stampare nei primi *m* mm, vale:

| Situazione | Effetto |
|---|---|
| **b ≥ m** | L'immagine cade interamente nell'area stampabile. Bordo preciso e uniforme. |
| **b < m** | La stampante taglia l'immagine sulle pagine di perimetro: il bordo smette di essere uniforme. |

Per questo il programma ha due campi:

- **Bordo pagina (mm)**: il bordo che vuoi ottenere.
- **Margine non stampabile della stampante (mm)**: quello che la tua stampante non riesce a coprire.

Se imposti un bordo più piccolo del margine, compare un **avviso rosso**. Nell'anteprima il margine della stampante è disegnato come **rettangolo rosso** attorno al foglio: tutto ciò che sta dentro il rosso verrà stampato, e i riquadri azzurri delle pagine devono restarci dentro.

> Se i quattro lati della tua stampante hanno margini diversi, inserisci il valore **più grande**.

### 4. Il bordo interno e la doppia pagina

Tra due pagine affiancate ci sono due bordi *b* uno accanto all'altro, quindi **2 × b** di bianco in corrispondenza della piega. È la "gola" del libretto.

Nelle **doppie pagine** (coppie 1-2, 3-4, 5-6) la foto occupa le due celle insieme e attraversa la piega **senza bordo interno**: il bordo *b* resta solo sui quattro lati esterni dello spread.

### 5. Le foto vengono adattate, non deformate

Ogni foto viene **ridimensionata per stare intera** nell'area utile, centrata, senza deformazioni. Il bordo impostato è quindi il **minimo garantito**: se le proporzioni della foto non coincidono con quelle della pagina, il bianco in più va sull'asse corrispondente.

Se invece vuoi che la foto riempia l'area, usa il **ritaglio** (clic destro sulla cella → *Ritaglia*): con "Blocca proporzioni della pagina" attivo il ritaglio ha esattamente le proporzioni dell'area utile e la riempie senza bianco extra.

---

## Stampare correttamente

Tutto il lavoro sul bordo si perde se la stampante o il visualizzatore PDF ridimensionano il foglio. Quindi:

1. Stampa il PDF **al 100%**: scala **"Dimensioni reali" / "Actual size"**, mai "Adatta alla pagina".
2. Carta **A4**, orientamento **orizzontale**, **solo fronte**.
3. Disattiva eventuali opzioni di **stampa senza margini** o di ottimizzazione automatica del driver.
4. Usa la stessa stampante e le stesse impostazioni per tutte le stampe del libretto.

### Come trovare il margine della tua stampante

- Consulta le specifiche tecniche del modello (cerca "area stampabile" o "margini di stampa").
- In alternativa, esporta un PDF con **bordo 0 mm**, stampalo al 100% e guarda lungo quali bordi le immagini risultano tagliate: misura con un righello la fascia mancante, lato per lato, e prendi il valore massimo.
- Dopo la prima stampa con il bordo scelto, **misura il bordo reale** su alcune pagine: la precisione dipende anche dall'alimentazione della carta, che può spostare la stampa di una frazione di millimetro. Se vedi differenze costanti, regola il bordo di conseguenza.

---

## Layout del foglio

```
riga alta (ruotata di 180°):   6   |   5   |   4   |   3
riga bassa (dritta):        Back   | Front |   1   |   2
                            cover  | cover |       |
```

Ordine di lettura del libretto: **Front cover, 1, 2, 3, 4, 5, 6, Back cover**.

Le coppie affiancate che possono diventare doppia pagina sono **1-2**, **3-4** e **5-6**.

### Piegatura e taglio

1. Piega il foglio a metà in verticale (come un biglietto) e riaprilo.
2. Taglia lungo la piega orizzontale centrale, **solo nelle due colonne centrali**, a cavallo della piega verticale.
3. Piega a metà in orizzontale.
4. Spingi le due estremità l'una verso l'altra: il taglio si apre a rombo.
5. Appiattisci e chiudi a libretto.

Lo stesso schema è riprodotto nel riquadro "Piegatura e taglio" dell'interfaccia.

---

## Uso

### Requisiti

```
pip install pillow reportlab tkinterdnd2
```

`tkinterdnd2` è facoltativo: serve solo per il drag & drop dei file.

### Avvio

```
python booklet8.py
```

### Operazioni

| Azione | Come |
|---|---|
| Scegliere una foto per una pagina | Clic sulla cella |
| Caricare più foto in ordine di lettura | "Carica foto in ordine..." |
| Trascinare file nelle celle | Drag & drop sulla cella (con `tkinterdnd2`) |
| Scambiare due foto | Trascina da una cella all'altra |
| Ritagliare, rimuovere il ritaglio, svuotare | Clic destro sulla cella |
| Foto su doppia pagina | Casella 1-2, 3-4 o 5-6 |
| Cambiare lingua | Menu Lingua (Italiano / English) |
| Esportare | "Esporta PDF..." |

### Creare l'eseguibile Windows

```
pip install pyinstaller pillow reportlab tkinterdnd2
pyinstaller booklet8.spec
```

L'eseguibile a file unico si trova in `dist\Booklet8.exe`. Il file `booklet8.spec`
incluso incorpora `tkinterdnd2` quando è installato ed esclude librerie scientifiche
e Qt normalmente non utilizzate, per ridurre la dimensione finale.

---

## Note tecniche

- Il PDF ha pagina A4 orizzontale esatta (297 × 210 mm) e le immagini sono posizionate con coordinate in millimetri.
- Le foto sono incorporate come JPEG qualità 95 senza sottocampionamento del colore, dopo l'applicazione dell'orientamento EXIF e dell'eventuale ritaglio.
- Le immagini della riga alta vengono ruotate di 180° nel PDF, così da risultare dritte una volta piegato il libretto.
