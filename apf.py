"""
Print look - the Epson PhotoEnhance "Landscape" look, reproduced in software.

Why: the shop prints PVC cards through Epson Photo+ with Auto Correction = PhotoEnhance (scene
"Landscape"). That look is what they expect on the card, but letting the printer apply it makes the
colour depend on the printer/driver and drift. So we bake the same look into the image here and print
with the printer's Auto Correction OFF - same result every time, on any output path.

How it was derived: Epson "Landscape" = APF (Auto Photo Fine!) mode "scenery", level 5. It is not in the
.etdx project file (that only stores the mode name) and can't be read back from the print spool. It was
measured by calibrating against Epson Photo+'s own on-screen output (see apf_calib.json): auto-crop the
card from a screenshot, align it to the true original, and fit the colour change. The finding: on an ID
card APF is mostly an ADAPTIVE auto-levels (brighten + clean the flat/scanned look), with a touch LESS
saturation - the scene modes (Landscape/Standard/People/Night) are nearly identical on document cards.

So the look here is adaptive auto-levels (suits each card, never over-brightens an already-bright one)
on brightness only. Toggle: settings "print_look".

Colour-faithful: like the real Epson APF on an ID card, the look adapts BRIGHTNESS only - the auto-levels
run on luminance (Y) and the card's own chroma (Cb, Cr) is kept, so hue, white balance and saturation are
exactly the card's. (An earlier version added +12% contrast and +22% saturation for "pop"; on screen and on
PVC that read as harsh over-saturation and made the card preview differ from the Adjust window, so it is
off. The Adjust window's Colour / Contrast sliders are the place to add richness to one card.)

Strength knobs: _CONTRAST and _SAT, 1.0 = no change (the default). Keep them at 1.0 unless the shop asks.
"""
import numpy as np
from PIL import Image, ImageEnhance

_CONTRAST = 1.0         # 1.0 = none (was 1.12 - too harsh)
_SAT = 1.0              # 1.0 = the card's own saturation (was 1.22 - the over-saturation complaint)


def _stretch(y, lo=0.5, hi=99.5):
    """Adaptive percentile stretch of one channel (luminance): a flat/scanned card is lifted, a card that
    already spans the range is left almost alone. Skips a near-flat channel so noise is not amplified."""
    y = y.astype(np.float32)
    l, h = np.percentile(y, (lo, hi))
    if h - l < 25:
        return np.clip(y, 0, 255)
    return np.clip((y - l) * (255.0 / (h - l)), 0, 255)


def landscape_look(img):
    """PIL RGB in -> PIL RGB out: the Landscape print look - adaptive brightness, colour kept as it is
    (hue, white balance and saturation unchanged; see the module note)."""
    y, cb, cr = img.convert("RGB").convert("YCbCr").split()
    y2 = Image.fromarray(_stretch(np.asarray(y)).astype(np.uint8))      # lift flat cards, keep colour
    out = Image.merge("YCbCr", (y2, cb, cr)).convert("RGB")
    if _CONTRAST != 1.0:
        out = ImageEnhance.Contrast(out).enhance(_CONTRAST)
    if _SAT != 1.0:
        out = ImageEnhance.Color(out).enhance(_SAT)
    return out


# The earlier "Vivid" look, kept so the shop can switch back to it (Settings -> Print look style). It uses
# PER-CHANNEL auto-levels, which is punchy but can tint a flat colour-dominant card - that is why the PAN
# back is always left out of the look regardless of style.
_V_GAIN = (0.986, 0.975, 0.993)
_V_SAT = 0.916


def _auto_levels(a, lo=0.5, hi=99.5):
    a = a.astype(np.float32)
    out = a.copy()
    for c in range(3):
        l, h = np.percentile(a[..., c], (lo, hi))
        if h - l >= 25:
            out[..., c] = (a[..., c] - l) * (255.0 / (h - l))
    return np.clip(out, 0, 255)


def vivid_look(img):
    """PIL RGB in -> PIL RGB out: the previous per-channel Landscape look (punchier, can shift colour)."""
    a = _auto_levels(np.asarray(img.convert("RGB")))
    a = np.clip(a * np.asarray(_V_GAIN, np.float32), 0, 255).astype(np.uint8)
    return ImageEnhance.Color(Image.fromarray(a)).enhance(_V_SAT)


LOOKS = {"natural": landscape_look, "vivid": vivid_look}


def apply_look(img, style="natural"):
    """Pick the look by name (Settings 'look_style'); unknown -> natural."""
    return LOOKS.get(style, landscape_look)(img)
