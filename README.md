# booklet8

[Italiano](README.it.md) · **English**

Builds an **8-page booklet on a single A4 sheet** (the one-cut mini-zine) from your photos, with an **identical white border on every page** that accounts for your printer's real printable area.

![Booklet preview](booklet8.png)

The output is a landscape A4 PDF, ready to print, fold and cut once.

---

## The problem: the printable area

Every printer has a **non-printable margin**: a strip along the edges of the sheet where it cannot lay down ink. It is usually a few millimetres, but it varies from model to model and is often **not the same on all sides** (on many inkjets the bottom margin is the largest).

Booklet layout tools usually ignore this. The result:

- pages on the perimeter of the sheet end up with a **wider or narrower** white border than the inner pages;
- part of the image may be **clipped** by the printer;
- the border changes from page to page and the finished booklet looks imprecise.

booklet8 takes the opposite approach: **you set the border, in millimetres, and it is the same on every page.**

---

## How print-area management works

### 1. The sheet is a grid of cells

The landscape A4 sheet (297 × 210 mm) is divided into 4 columns × 2 rows. Each **cell** measures **74.25 × 105 mm** and corresponds to one page of the booklet.

### 2. The border is applied inside each cell

The border *b* is not a margin of the sheet: it is a **margin of the page**. Each photo is placed in its own cell, reduced by *b* on all four sides.

With *b* = 6 mm, for example, the usable area of each single page is **62.25 × 93 mm**, and the image sits exactly 6 mm from the edge of its cell, whether the page is in the middle of the sheet or on the perimeter.

So every page gets the same border, and once folded and trimmed the booklet keeps it identical everywhere.

### 3. The key rule: border ≥ printer margin

Pages on the perimeter of the sheet have their own border *b* coinciding with the physical edge of the paper. If the printer cannot print in the first *m* mm, then:

| Situation | Effect |
|---|---|
| **b ≥ m** | The image falls entirely inside the printable area. Precise, uniform border. |
| **b < m** | The printer clips the image on the perimeter pages: the border is no longer uniform. |

That is why the program has two fields:

- **Page border (mm)**: the border you want to get.
- **Printer non-printable margin (mm)**: what your printer cannot cover.

If you set a border smaller than the margin, a **red warning** appears. In the preview the printer margin is drawn as a **red rectangle** around the sheet: everything inside the red line will be printed, and the blue page frames must stay inside it.

> If the four sides of your printer have different margins, enter the **largest** value.

### 4. The inner border and double-page spreads

Between two adjacent pages there are two borders *b* side by side, so **2 × b** of white at the fold. This is the booklet's gutter.

In **double-page spreads** (pairs 1-2, 3-4, 5-6) the photo occupies both cells and runs across the fold **with no inner border**: the border *b* only remains on the four outer sides of the spread.

### 5. Photos are fitted, not distorted

Each photo is **resized to fit entirely** in the usable area, centred, without distortion. The border you set is therefore the **guaranteed minimum**: if the photo's proportions don't match the page's, the extra white goes on the corresponding axis.

If you want the photo to fill the area instead, use **crop** (right-click the cell → *Crop*): with "Lock page proportions" enabled the crop has exactly the proportions of the usable area and fills it with no extra white.

---

## Printing correctly

All the work on the border is lost if the printer or the PDF viewer rescales the sheet. So:

1. Print the PDF at **100%**: scale **"Actual size"**, never "Fit to page".
2. **A4** paper, **landscape** orientation, **single-sided**.
3. Turn off any **borderless printing** option or automatic driver optimisation.
4. Use the same printer and settings for every print of the booklet.

### Finding your printer's margin

- Check the model's technical specifications (look for "printable area" or "print margins").
- Alternatively, export a PDF with a **0 mm border**, print it at 100% and see along which edges the images are clipped: measure the missing strip with a ruler, side by side, and take the largest value.
- After the first print with your chosen border, **measure the real border** on a few pages: accuracy also depends on paper feed, which can shift the print by a fraction of a millimetre. If you see constant differences, adjust the border accordingly.

---

## Sheet layout

```
top row (rotated 180°):    6   |   5   |   4   |   3
bottom row (upright):     Back | Front |   1   |   2
                          cover| cover |       |
```

Reading order of the booklet: **Front cover, 1, 2, 3, 4, 5, 6, Back cover**.

The adjacent pairs that can become a double-page spread are **1-2**, **3-4** and **5-6**.

### Folding and cutting

1. Fold the sheet in half vertically (like a card) and unfold it.
2. Cut along the central horizontal fold, **in the two middle columns only**, straddling the vertical fold.
3. Fold in half horizontally.
4. Push the two ends towards each other: the cut opens into a diamond.
5. Flatten and fold into a booklet.

The same diagram is reproduced in the "Folding and cutting" box in the interface.

---

## Usage

### Requirements

```
pip install pillow reportlab tkinterdnd2
```

`tkinterdnd2` is optional: it is only needed for drag & drop of files.

### Run

```
python booklet8.py
```

### Operations

| Action | How |
|---|---|
| Choose a photo for a page | Click the cell |
| Load several photos in reading order | "Load photos in order..." |
| Drop files onto cells | Drag & drop onto the cell (with `tkinterdnd2`) |
| Swap two photos | Drag from one cell to another |
| Crop, remove crop, clear | Right-click the cell |
| Photo across two pages | Checkbox 1-2, 3-4 or 5-6 |
| Change language | Language menu (Italiano / English) |
| Export | "Export PDF..." |

### Building the Windows executable

```
pip install pyinstaller pillow reportlab tkinterdnd2
pyinstaller booklet8.spec
```

The one-file executable ends up in `dist\Booklet8.exe`. The included `booklet8.spec`
bundles `tkinterdnd2` when installed and excludes common unused scientific and Qt
libraries to reduce the final size.

---

## Technical notes

- The PDF page is exactly landscape A4 (297 × 210 mm) and images are positioned using millimetre coordinates.
- Photos are embedded as JPEG quality 95 without chroma subsampling, after applying the EXIF orientation and any crop.
- Images in the top row are rotated 180° in the PDF, so they read upright once the booklet is folded.
