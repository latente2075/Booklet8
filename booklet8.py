#!/usr/bin/env python3
"""
booklet8 - mini-zine a 8 pagine su un singolo foglio A4 (un solo taglio).

Ogni foto viene ridimensionata per stare nella propria pagina, con un bordo
identico (in mm, impostato a mano) su tutti i lati di ogni pagina.
Ogni foto puo' essere ritagliata (menu clic destro > Ritaglia).
Le coppie 1-2, 3-4, 5-6 possono diventare doppia pagina (foto che attraversa
la piega centrale).

Layout sul foglio A4 orizzontale (297x210 mm), celle 74,25 x 105 mm:
    riga alta (ruotata di 180 gradi):  6  5  4  3
    riga bassa (dritta)             :  Back cover | Front cover | 1 | 2
Ordine del libro: Front cover, 1..6, Back cover.
Taglio: lungo la piega orizzontale centrale, solo sulle due colonne centrali.

Dipendenze:  pip install pillow reportlab tkinterdnd2   (tkinterdnd2 e' opzionale)
Stampa: PDF A4 orizzontale, al 100% (niente "adatta alla pagina"), solo fronte.
"""
import io
import locale
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageDraw, ImageEnhance, ImageOps, ImageTk
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    Root = TkinterDnD.Tk
except ImportError:  # drag & drop opzionale
    DND_FILES = None
    Root = tk.Tk

SHEET_W, SHEET_H = 297.0, 210.0
CW, CH = SHEET_W / 4, SHEET_H / 2
TOP = ["6", "5", "4", "3"]        # riga alta, ruotata di 180 gradi
BOTTOM = ["BC", "FC", "1", "2"]   # riga bassa
SPREADS = {"1": ("1", "2"), "3": ("3", "4"), "5": ("5", "6")}  # doppie pagine possibili
READING = ["FC", "1", "2", "3", "4", "5", "6", "BC"]           # ordine di lettura
PPM = 3.0                         # pixel per mm nell'anteprima

# ------------------------------------------------------------ traduzioni
LANGS = {"Italiano": "it", "English": "en"}
STR = {
    "it": {
        "title": "Booklet 8 pagine A4",
        "lang": "Lingua",
        "border": "Bordo pagina (mm)",
        "margin": "Margine non stampabile\ndella stampante (mm)",
        "warn": "Il bordo è inferiore al margine della stampante: "
                "le pagine sul perimetro verranno tagliate.",
        "spreads": "Doppia pagina",
        "load": "Carica foto in ordine...",
        "clear": "Svuota tutto",
        "export": "Esporta PDF...",
        "fold_title": "Piegatura e taglio",
        "steps": ["Piega a metà (verticale) e riapri",
                  "Taglia sulla linea rossa, solo nelle due colonne centrali",
                  "Piega a metà in orizzontale",
                  "Spingi le estremità: il taglio si apre a rombo",
                  "Appiattisci e chiudi a libretto"],
        "help": "Clic: scegli foto\nTrascina tra celle: scambia\nClic destro: menu (ritaglia, svuota)",
        "help_dnd": "Trascina file sulle celle",
        "help_nodnd": "(pip install tkinterdnd2\nper il drag & drop)",
        "images": "Immagini", "all": "Tutti", "pdf": "PDF",
        "error": "Errore", "done": "Fatto",
        "saved": "PDF salvato.\nStampa in A4 orizzontale al 100% (nessun adattamento alla pagina).",
        "m_choose": "Scegli foto...", "m_crop": "Ritaglia...",
        "m_uncrop": "Rimuovi ritaglio", "m_clear": "Svuota cella",
        "crop_title": "Ritaglia foto",
        "crop_hint": "Trascina per selezionare; dentro il riquadro per spostarlo; dagli angoli per ridimensionarlo.",
        "crop_lock": "Blocca proporzioni della pagina",
        "crop_ok": "OK", "crop_cancel": "Annulla", "crop_reset": "Nessun ritaglio",
        "FC": "Copertina", "BC": "Retro",
    },
    "en": {
        "title": "8-page A4 booklet",
        "lang": "Language",
        "border": "Page border (mm)",
        "margin": "Printer non-printable\nmargin (mm)",
        "warn": "The border is smaller than the printer margin: "
                "pages along the sheet edge will be clipped.",
        "spreads": "Double-page spread",
        "load": "Load photos in order...",
        "clear": "Clear all",
        "export": "Export PDF...",
        "fold_title": "Folding and cutting",
        "steps": ["Fold in half vertically, then unfold",
                  "Cut along the red line, middle two columns only",
                  "Fold in half horizontally",
                  "Push the ends together: the cut opens into a diamond",
                  "Flatten and fold into a booklet"],
        "help": "Click: choose photo\nDrag between cells: swap\nRight-click: menu (crop, clear)",
        "help_dnd": "Drop files onto the cells",
        "help_nodnd": "(pip install tkinterdnd2\nfor drag & drop)",
        "images": "Images", "all": "All", "pdf": "PDF",
        "error": "Error", "done": "Done",
        "saved": "PDF saved.\nPrint on landscape A4 at 100% (no 'fit to page').",
        "m_choose": "Choose photo...", "m_crop": "Crop...",
        "m_uncrop": "Remove crop", "m_clear": "Clear cell",
        "crop_title": "Crop photo",
        "crop_hint": "Drag to select; drag inside the box to move it; drag a corner to resize.",
        "crop_lock": "Lock page proportions",
        "crop_ok": "OK", "crop_cancel": "Cancel", "crop_reset": "No crop",
        "FC": "Front cover", "BC": "Back cover",
    },
}


def default_lang():
    try:
        import ctypes
        return "it" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xFF == 0x10 else "en"
    except Exception:
        pass
    try:
        return "it" if (locale.getlocale()[0] or "").lower().startswith("it") else "en"
    except Exception:
        return "en"


# ----------------------------------------------------------------- logica
def key_of(page, spreads):
    """Chiave sotto cui e' salvata l'immagine di una pagina."""
    for left in spreads:
        if page in SPREADS[left]:
            return left
    return page


def label_of(key, spreads, lang):
    if key in spreads:
        return "-".join(SPREADS[key])
    return STR[lang].get(key, key) if key in ("FC", "BC") else key


def reading_keys(spreads):
    keys = []
    for p in READING:
        k = key_of(p, spreads)
        if k not in keys:
            keys.append(k)
    return keys


def layout(border, spreads):
    """Lista di (chiave, x, y, w, h, ruotata) in mm, origine in basso a sinistra.
    Il rettangolo e' gia' ridotto del bordo su tutti i lati."""
    out = []
    for row, pages, rot in ((1, TOP, True), (0, BOTTOM, False)):
        col = 0
        while col < 4:
            span, key = 1, pages[col]
            if col < 3:
                pair = {pages[col], pages[col + 1]}
                for left in spreads:
                    if set(SPREADS[left]) == pair:
                        span, key = 2, left
            x = col * CW + border
            y = row * CH + border
            out.append((key, x, y, span * CW - 2 * border, CH - 2 * border, rot))
            col += span
    return out


def fit(iw, ih, w, h):
    s = min(w / iw, h / ih)
    return iw * s, ih * s


def load_image(path, crop=None):
    """crop = (l, t, r, b) in frazioni 0..1 dell'immagine (dopo l'orientamento EXIF)."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if crop:
        l, t, r, b = crop
        box = (round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height))
        if box[2] - box[0] > 1 and box[3] - box[1] > 1:
            im = im.crop(box)
    return im


def export_pdf(out_path, images, crops, border, spreads):
    c = rl_canvas.Canvas(out_path, pagesize=(SHEET_W * mm, SHEET_H * mm))
    for key, x, y, w, h, rot in layout(border, spreads):
        path = images.get(key)
        if not path:
            continue
        im = load_image(path, crops.get(key))
        fw, fh = fit(im.width, im.height, w, h)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=95, subsampling=0)
        buf.seek(0)
        c.saveState()
        c.translate((x + w / 2) * mm, (y + h / 2) * mm)
        if rot:
            c.rotate(180)
        c.drawImage(ImageReader(buf), -fw / 2 * mm, -fh / 2 * mm, fw * mm, fh * mm)
        c.restoreState()
    c.showPage()
    c.save()


def render_preview(images, crops, border, margin, spreads, thumbs, lang):
    W, H = int(SHEET_W * PPM), int(SHEET_H * PPM)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    for i in range(1, 4):
        d.line([(i * CW * PPM, 0), (i * CW * PPM, H)], fill=(220, 220, 220))
    d.line([(0, H / 2), (W, H / 2)], fill=(220, 220, 220))
    for key, x, y, w, h, rot in layout(border, spreads):
        px, py = x * PPM, (SHEET_H - y - h) * PPM
        pw, ph = w * PPM, h * PPM
        d.rectangle([px, py, px + pw, py + ph], outline=(150, 190, 255))
        path = images.get(key)
        if path:
            ck = (path, crops.get(key))
            if ck not in thumbs:
                t = load_image(path, crops.get(key))
                t.thumbnail((1200, 1200))
                thumbs[ck] = t
            t = thumbs[ck]
            fw, fh = fit(t.width, t.height, pw, ph)
            t = t.resize((max(1, int(fw)), max(1, int(fh))))
            if rot:
                t = t.rotate(180)
            img.paste(t, (int(px + (pw - fw) / 2), int(py + (ph - fh) / 2)))
        else:
            d.text((px + 6, py + 6), label_of(key, spreads, lang), fill=(160, 160, 160))
    m = margin * PPM
    d.rectangle([m, m, W - m, H - m], outline=(230, 80, 80))
    return img


# ------------------------------------------------------- finestra ritaglio
class CropDialog(tk.Toplevel):
    """Selezione di un rettangolo sulla foto. Risultato in self.result:
    ("set", (l, t, r, b)) | "clear" | "cancel"."""
    MAXW, MAXH = 820, 540
    HIT = 14

    def __init__(self, parent, path, aspect, rect, tr):
        super().__init__(parent)
        self.title(tr("crop_title"))
        self.transient(parent)
        self.result = "cancel"
        self.aspect = aspect
        im = load_image(path)
        s = min(self.MAXW / im.width, self.MAXH / im.height)
        self.dw, self.dh = max(1, int(im.width * s)), max(1, int(im.height * s))
        self.orig = im.resize((self.dw, self.dh))
        self.dim = ImageEnhance.Brightness(self.orig).enhance(0.35)
        self.photo = None
        self.lock = tk.BooleanVar(value=True)

        tk.Label(self, text=tr("crop_hint"), fg="gray").pack(padx=8, pady=(8, 0), anchor="w")
        self.cv = tk.Canvas(self, width=self.dw, height=self.dh, highlightthickness=0,
                            cursor="crosshair")
        self.cv.pack(padx=8, pady=8)
        self.bg = self.cv.create_image(0, 0, anchor="nw")
        bar = tk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(0, 8))
        tk.Checkbutton(bar, text=tr("crop_lock"), variable=self.lock,
                       command=self.apply_lock).pack(side="left")
        tk.Button(bar, text=tr("crop_cancel"), command=self.destroy).pack(side="right", padx=2)
        tk.Button(bar, text=tr("crop_ok"), command=self.ok).pack(side="right", padx=2)
        tk.Button(bar, text=tr("crop_reset"), command=self.reset).pack(side="right", padx=2)

        if rect:
            l, t, r, b = rect
            self.r = [l * self.dw, t * self.dh, r * self.dw, b * self.dh]
        else:
            self.r = self.default_rect()
        self.mode = None
        self.cv.bind("<ButtonPress-1>", self.press)
        self.cv.bind("<B1-Motion>", self.motion)
        self.cv.bind("<ButtonRelease-1>", self.release)
        self.redraw()
        self.grab_set()
        self.wait_window()

    def default_rect(self):
        if not self.lock.get():
            return [0, 0, self.dw, self.dh]
        w, h = self.dw, self.dw / self.aspect
        if h > self.dh:
            w, h = self.dh * self.aspect, self.dh
        x0, y0 = (self.dw - w) / 2, (self.dh - h) / 2
        return [x0, y0, x0 + w, y0 + h]

    def apply_lock(self):
        if not self.lock.get():
            return
        x0, y0, x1, y1 = self.r
        w, h = x1 - x0, y1 - y0
        if h <= 0 or w <= 0:
            self.r = self.default_rect()
        else:
            if w / h > self.aspect:
                w = h * self.aspect
            else:
                h = w / self.aspect
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            self.r = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
        self.redraw()

    def redraw(self):
        cv = self.cv
        cv.delete("ov")
        x0, y0, x1, y1 = self.r
        # fuori dal riquadro l'immagine e' scurita, dentro resta normale
        box = tuple(int(round(v)) for v in (x0, y0, x1, y1))
        comp = self.dim.copy()
        if box[2] > box[0] and box[3] > box[1]:
            comp.paste(self.orig.crop(box), box[:2])
        self.photo = ImageTk.PhotoImage(comp)
        cv.itemconfig(self.bg, image=self.photo)
        cv.create_rectangle(x0, y0, x1, y1, outline="white", width=2, tags="ov")
        cv.create_rectangle(x0, y0, x1, y1, outline="#d62828", dash=(4, 4), tags="ov")
        for cx, cy in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            cv.create_rectangle(cx - 4, cy - 4, cx + 4, cy + 4, fill="white",
                                outline="#d62828", tags="ov")

    def press(self, e):
        x0, y0, x1, y1 = self.r
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i, (cx, cy) in enumerate(corners):
            if abs(e.x - cx) <= self.HIT and abs(e.y - cy) <= self.HIT:
                self.mode, self.anchor = "resize", corners[(i + 2) % 4]
                return
        if x0 < e.x < x1 and y0 < e.y < y1:
            self.mode, self.off = "move", (e.x - x0, e.y - y0)
        else:
            self.mode, self.anchor = "new", (e.x, e.y)
            self.r = [e.x, e.y, e.x, e.y]

    def motion(self, e):
        px = min(max(e.x, 0), self.dw)
        py = min(max(e.y, 0), self.dh)
        if self.mode == "move":
            x0, y0, x1, y1 = self.r
            w, h = x1 - x0, y1 - y0
            nx = min(max(px - self.off[0], 0), self.dw - w)
            ny = min(max(py - self.off[1], 0), self.dh - h)
            self.r = [nx, ny, nx + w, ny + h]
        elif self.mode in ("resize", "new"):
            ax, ay = self.anchor
            dx, dy = px - ax, py - ay
            sx, sy = (1 if dx >= 0 else -1), (1 if dy >= 0 else -1)
            w, h = abs(dx), abs(dy)
            if self.lock.get():
                w = min(w, (self.dw - ax) if sx > 0 else ax)
                h = min(h, (self.dh - ay) if sy > 0 else ay)
                w = min(w, h * self.aspect)
                h = w / self.aspect
            ex, ey = ax + sx * w, ay + sy * h
            self.r = [min(ax, ex), min(ay, ey), max(ax, ex), max(ay, ey)]
        self.redraw()

    def release(self, e):
        self.mode = None
        x0, y0, x1, y1 = self.r
        if x1 - x0 < 12 or y1 - y0 < 12:
            self.r = self.default_rect()
            self.redraw()

    def ok(self):
        x0, y0, x1, y1 = self.r
        self.result = ("set", (x0 / self.dw, y0 / self.dh, x1 / self.dw, y1 / self.dh))
        self.destroy()

    def reset(self):
        self.result = "clear"
        self.destroy()


# -------------------------------------------------------------------- GUI
class App:
    def __init__(self, root):
        self.root = root
        self.images = {}   # chiave -> percorso
        self.crops = {}    # chiave -> (l, t, r, b)
        self.thumbs = {}
        self.press_key = None
        self.lang = default_lang()
        self.lang_var = tk.StringVar(value=[n for n, c in LANGS.items() if c == self.lang][0])
        self.border = tk.DoubleVar(value=6.0)
        self.margin = tk.DoubleVar(value=4.0)
        self.spread_vars = {left: tk.BooleanVar(value=False) for left in SPREADS}

        self.side = None
        self.warn = None
        self.view = tk.Label(root)
        self.view.pack(side="right", padx=10, pady=10)
        self.view.bind("<ButtonPress-1>", self.on_press)
        self.view.bind("<ButtonRelease-1>", self.on_release)
        self.view.bind("<Button-3>", self.on_context)
        if DND_FILES:
            self.view.drop_target_register(DND_FILES)
            self.view.dnd_bind("<<Drop>>", self.on_drop)
        for v in (self.border, self.margin):
            v.trace_add("write", lambda *_: self.refresh())
        self.build_ui()

    def tr(self, k):
        return STR[self.lang][k]

    # --- interfaccia (ricostruita al cambio lingua)
    def build_ui(self):
        if self.side is not None:
            self.side.destroy()
        self.warn = None  # evita aggiornamenti su widget distrutti durante la ricostruzione
        self.root.title(self.tr("title"))
        side = self.side = tk.Frame(self.root, padx=10, pady=10)
        side.pack(side="left", fill="y")

        row = tk.Frame(side)
        row.pack(anchor="w", pady=(0, 8))
        tk.Label(row, text=self.tr("lang")).pack(side="left")
        tk.OptionMenu(row, self.lang_var, *LANGS, command=self.on_lang).pack(side="left", padx=4)

        tk.Label(side, text=self.tr("border")).pack(anchor="w")
        tk.Spinbox(side, from_=0, to=30, increment=0.5, width=8,
                   textvariable=self.border, command=self.refresh).pack(anchor="w")
        tk.Label(side, text=self.tr("margin"), justify="left").pack(anchor="w", pady=(10, 0))
        tk.Spinbox(side, from_=0, to=15, increment=0.5, width=8,
                   textvariable=self.margin, command=self.refresh).pack(anchor="w")
        self.warn = tk.Label(side, fg="red", wraplength=200, justify="left")
        self.warn.pack(anchor="w", pady=6)

        tk.Label(side, text=self.tr("spreads")).pack(anchor="w", pady=(6, 0))
        for left in SPREADS:
            tk.Checkbutton(side, text="-".join(SPREADS[left]), variable=self.spread_vars[left],
                           command=self.refresh).pack(anchor="w")

        tk.Button(side, text=self.tr("load"), command=self.load_many).pack(fill="x", pady=(12, 2))
        tk.Button(side, text=self.tr("clear"), command=self.clear_all).pack(fill="x", pady=2)
        tk.Button(side, text=self.tr("export"), command=self.export).pack(fill="x", pady=(12, 6))

        box = tk.LabelFrame(side, text=self.tr("fold_title"), padx=2, pady=2)
        box.pack(fill="x")
        cv = tk.Canvas(box, width=250, height=235, highlightthickness=0)
        cv.pack()
        self.draw_diagram(cv)

        hint = self.tr("help") + "\n" + self.tr("help_dnd" if DND_FILES else "help_nodnd")
        tk.Label(side, text=hint, justify="left", fg="gray").pack(anchor="w", pady=8)
        self.refresh()

    def on_lang(self, name):
        self.lang = LANGS[name]
        self.build_ui()

    def draw_diagram(self, cv):
        ink, red = "#555555", "#d62828"

        def badge(x, y, n, color="#333333"):
            cv.create_oval(x - 7, y - 7, x + 7, y + 7, fill=color, outline="")
            cv.create_text(x, y, text=str(n), fill="white", font=("TkDefaultFont", 8, "bold"))

        # foglio A4 orizzontale 4x2: piega verticale, piega orizzontale, taglio
        x0, y0, w, h = 18, 20, 120, 85
        cw, ch = w / 4, h / 2
        cv.create_rectangle(x0, y0, x0 + w, y0 + h, outline=ink, fill="white")
        for i in (1, 3):
            cv.create_line(x0 + i * cw, y0, x0 + i * cw, y0 + h, fill="#d0d0d0", dash=(2, 2))
        cv.create_line(x0 + 2 * cw, y0, x0 + 2 * cw, y0 + h, fill=ink, dash=(4, 3))
        cv.create_line(x0, y0 + ch, x0 + w, y0 + ch, fill=ink, dash=(4, 3))
        cv.create_line(x0 + cw, y0 + ch, x0 + 3 * cw, y0 + ch, fill=red, width=3)
        badge(x0 + 2 * cw, y0 - 9, 1)
        badge(x0 + 1.5 * cw, y0 + ch + 12, 2, red)
        badge(x0 - 10, y0 + ch, 3)

        # foglio piegato a meta': le estremita' si spingono, il taglio fa il rombo
        cy = y0 + h / 2
        cv.create_rectangle(160, cy - 5, 244, cy + 5, outline=ink, fill="#eeeeee")
        cv.create_polygon(202, cy - 18, 218, cy, 202, cy + 18, 186, cy,
                          fill="white", outline=red, width=2)
        cv.create_line(162, cy - 26, 184, cy - 26, arrow="last", fill=ink, width=2)
        cv.create_line(242, cy - 26, 220, cy - 26, arrow="last", fill=ink, width=2)
        badge(202, y0 - 9, 4)

        steps = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(self.tr("steps")))
        cv.create_text(6, 120, anchor="nw", width=240, text=steps, fill="#333333",
                       font=("TkDefaultFont", 8))

    # --- stato
    def spreads(self):
        return {left for left, v in self.spread_vars.items() if v.get()}

    def get_float(self, var, default):
        try:
            return max(0.0, float(var.get()))
        except (tk.TclError, ValueError):
            return default

    def refresh(self):
        b, m = self.get_float(self.border, 0), self.get_float(self.margin, 0)
        if self.warn is not None:
            self.warn.config(text=self.tr("warn") if b < m else "")
        img = render_preview(self.images, self.crops, b, m, self.spreads(), self.thumbs, self.lang)
        self.tk_img = ImageTk.PhotoImage(img)
        self.view.config(image=self.tk_img)

    # --- celle
    def key_at(self, x, y):
        col = min(3, max(0, int(x / PPM // CW)))
        page = (TOP if y / PPM < CH else BOTTOM)[col]
        return key_of(page, self.spreads())

    def set_image(self, key, path):
        self.images[key] = path
        self.crops.pop(key, None)

    def ask_image(self):
        return filedialog.askopenfilename(filetypes=[
            (self.tr("images"), "*.jpg *.jpeg *.png *.tif *.tiff *.webp *.bmp"),
            (self.tr("all"), "*.*")])

    def on_press(self, e):
        self.press_key = self.key_at(e.x, e.y)

    def on_release(self, e):
        a, b = self.press_key, self.key_at(e.x, e.y)
        if a is None:
            return
        if a == b:  # clic semplice: scegli la foto
            path = self.ask_image()
            if path:
                self.set_image(a, path)
        else:       # trascinamento tra due celle: scambia foto e ritagli
            ia, ib = self.images.pop(a, None), self.images.pop(b, None)
            ca, cb = self.crops.pop(a, None), self.crops.pop(b, None)
            if ia:
                self.images[b] = ia
                if ca:
                    self.crops[b] = ca
            if ib:
                self.images[a] = ib
                if cb:
                    self.crops[a] = cb
        self.refresh()

    def on_context(self, e):
        key = self.key_at(e.x, e.y)
        has_img = key in self.images
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label=self.tr("m_choose"), command=lambda: self.menu_choose(key))
        m.add_command(label=self.tr("m_crop"), command=lambda: self.menu_crop(key),
                      state="normal" if has_img else "disabled")
        m.add_command(label=self.tr("m_uncrop"), command=lambda: self.menu_uncrop(key),
                      state="normal" if key in self.crops else "disabled")
        m.add_separator()
        m.add_command(label=self.tr("m_clear"), command=lambda: self.menu_clear(key),
                      state="normal" if has_img else "disabled")
        m.tk_popup(e.x_root, e.y_root)

    def menu_choose(self, key):
        path = self.ask_image()
        if path:
            self.set_image(key, path)
            self.refresh()

    def menu_crop(self, key):
        b = self.get_float(self.border, 0)
        area = next(a for a in layout(b, self.spreads()) if a[0] == key)
        aspect = max(area[3], 1) / max(area[4], 1)
        dlg = CropDialog(self.root, self.images[key], aspect, self.crops.get(key), self.tr)
        if dlg.result == "clear":
            self.crops.pop(key, None)
        elif dlg.result != "cancel":
            self.crops[key] = dlg.result[1]
        self.refresh()

    def menu_uncrop(self, key):
        self.crops.pop(key, None)
        self.refresh()

    def menu_clear(self, key):
        self.images.pop(key, None)
        self.crops.pop(key, None)
        self.refresh()

    def fill_from(self, key, paths):
        order = reading_keys(self.spreads())
        start = order.index(key) if key in order else 0
        for k, p in zip(order[start:], paths):
            self.set_image(k, p)
        self.refresh()

    def on_drop(self, e):
        paths = list(self.root.tk.splitlist(e.data))
        x, y = e.x_root - self.view.winfo_rootx(), e.y_root - self.view.winfo_rooty()
        self.fill_from(self.key_at(x, y), paths)

    def load_many(self):
        paths = filedialog.askopenfilenames(filetypes=[
            (self.tr("images"), "*.jpg *.jpeg *.png *.tif *.tiff *.webp *.bmp")])
        if paths:
            self.fill_from("FC", list(paths))

    def clear_all(self):
        self.images.clear()
        self.crops.clear()
        self.refresh()

    def export(self):
        out = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile="booklet.pdf",
                                           filetypes=[(self.tr("pdf"), "*.pdf")])
        if not out:
            return
        try:
            export_pdf(out, self.images, self.crops, self.get_float(self.border, 0), self.spreads())
        except Exception as ex:
            messagebox.showerror(self.tr("error"), str(ex))
            return
        messagebox.showinfo(self.tr("done"), self.tr("saved"))


if __name__ == "__main__":
    root = Root()
    App(root)
    root.mainloop()
