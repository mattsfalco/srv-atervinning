"""Draw the pictures of the containers, and the icon of the integration.

Run from the root of the repository:

    python3 script/generate_images.py

Every picture is 128 by 128, has a transparent background, and fits in the
circle Home Assistant crops entity pictures to. The colours of the stickers are
the national sorting colours of Avfall Sverige, which SRV uses too.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "custom_components" / "srv_atervinning" / "frontend" / "images"
DOCS = ROOT / "docs" / "images"

# Bins
BROWN = ("#8a5a3b", "#6b4430", "#a87652")
GREEN = ("#3e7d3a", "#2f6230", "#5b9a52")
DARK_GREY = ("#3a3c3e", "#2a2b2d", "#55585b")
GREY = ("#8c9196", "#6f747a", "#a9aeb3")
BLACK = ("#2b2d2f", "#1c1d1f", "#45484b")
# National sorting colours
FOOD = "#00a04b"
RESIDUAL = "#141414"
PAPER = "#bea064"
PLASTIC = "#961e82"
GLASS = "#1daf8e"
METAL = "#5a6e78"
GARDEN = "#006432"
# SRV
SRV_GREEN = "#006822"
SRV_BLUE = "#4974a5"
SRV_PINK = "#ea5166"
SOIL = "#d9ccb8"
SOIL_DARK = "#c4b49c"
GRASS = "#6fa84a"

WHEEL = "#262626"
HUB = "#8a8a8a"
SHADOW = '<ellipse cx="64" cy="117" rx="{rx}" ry="4.5" fill="#000" opacity=".14"/>'


def svg(body: str, title: str) -> str:
    """Wrap a drawing in an SVG document."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" '
        f'role="img" aria-label="{title}"><title>{title}</title>{body}</svg>\n'
    )


# Pictograms, drawn in a 20 by 20 box around (0, 0), in white.
PICTOGRAMS = {
    # An apple core
    "food": (
        '<path d="M-4.5-6.5c2.2 0 3.3 1.3 4.5 1.3s2.3-1.3 4.5-1.3c3 0 4.8 3 4.8 6.6 '
        "0 4.6-3 8.4-5.8 8.4-1.6 0-2.1-.8-3.5-.8s-1.9.8-3.5.8c-2.8 0-5.8-3.8-5.8-8.4 "
        '0-3.6 1.8-6.6 4.8-6.6z" fill="#fff"/>'
        '<path d="M0-5.5c0-2 1-3.8 3-4.6" stroke="#fff" stroke-width="1.6" '
        'fill="none" stroke-linecap="round"/>'
    ),
    # A tied bag
    "residual": (
        '<path d="M-2.5-8h5l-1.6 3.2c4.6 1.6 7.1 5.2 7.1 9 0 3.4-2.6 5.3-8 5.3s-8-1.9'
        '-8-5.3c0-3.8 2.5-7.4 7.1-9z" fill="#fff"/>'
    ),
    # A folded carton
    "paper": (
        '<path d="M-7-3 0-7 7-3v9L0 10-7 6z" fill="#fff"/>'
        '<path d="M-7-3 0 1 7-3M0 1v9" stroke="currentColor" stroke-width="1.2" '
        'fill="none"/>'
    ),
    # A bottle of plastic
    "plastic": (
        '<path d="M-2-9h4v3l3 3v12a2 2 0 0 1-2 2h-6a2 2 0 0 1-2-2V-3l3-3z" fill="#fff"/>'
    ),
    # A wine bottle
    "glass": (
        '<path d="M-1.6-10h3.2v5c2.6 1.3 4 3.6 4 6.6V9a1.5 1.5 0 0 1-1.5 1.5h-8.2A1.5 '
        '1.5 0 0 1-5.6 9V1.6c0-3 1.4-5.3 4-6.6z" fill="#fff"/>'
    ),
    # SRV marks clear glass with a white bottle, and coloured glass with the
    # outline of one.
    "glass-coloured": (
        '<path d="M-1.6-10h3.2v5c2.6 1.3 4 3.6 4 6.6V9a1.5 1.5 0 0 1-1.5 1.5h-8.2A1.5 '
        '1.5 0 0 1-5.6 9V1.6c0-3 1.4-5.3 4-6.6z" fill="none" stroke="#fff" '
        'stroke-width="2.2" stroke-linejoin="round"/>'
    ),
    # A tin can
    "metal": (
        '<ellipse cy="-6" rx="6" ry="2.2" fill="#fff"/><path d="M-6-6v12c0 1.2 2.7 2.2 '
        '6 2.2s6-1 6-2.2V-6" fill="#fff"/><path d="M-6-1.5c0 1.2 2.7 2.2 6 2.2s6-1 6-2.2" '
        'stroke="currentColor" stroke-width="1" fill="none"/>'
    ),
    # A leaf
    "garden": (
        '<path d="M-7 8C-8-2-2-9 8-9 8 1 2 8-7 8z" fill="#fff"/>'
        '<path d="M-7 8 4-4" stroke="currentColor" stroke-width="1.3" '
        'stroke-linecap="round"/>'
    ),
}


def sticker(x: float, y: float, colour: str, pictogram: str, r: float = 9) -> str:
    """Return a round sticker with a white pictogram."""
    scale = r / 11
    return (
        f'<g transform="translate({x} {y})" color="{colour}">'
        f'<circle r="{r + 1.2}" fill="#fff"/><circle r="{r}" fill="{colour}"/>'
        f'<g transform="scale({scale:.3f})">{PICTOGRAMS[pictogram]}</g></g>'
    )


def label(
    x: float, y: float, colour: str, pictogram: str, w: float = 18, h: float = 15
) -> str:
    """Return a square sticker like on the bins for sorting at home."""
    return (
        f'<g transform="translate({x} {y})" color="{colour}">'
        f'<rect x="{-w / 2 - 1}" y="{-h / 2 - 1}" width="{w + 2}" height="{h + 2}" '
        f'rx="3" fill="#fff"/><rect x="{-w / 2}" y="{-h / 2}" width="{w}" '
        f'height="{h}" rx="2.4" fill="{colour}"/>'
        f'<g transform="scale(.58)">{PICTOGRAMS[pictogram]}</g></g>'
    )


def wheelie_bin(
    colours: tuple[str, str, str],
    *,
    width: float = 52,
    height: float = 76,
    lid: tuple[str, str, str] | None = None,
    split: float | None = None,
    holes: bool = False,
    front: str = "",
) -> str:
    """Return a two-wheeled bin, seen from the front and a little from above.

    A split lid opens in two halves, divided at x = split.
    """
    body, side, light = colours
    lid_main, lid_side, lid_light = lid or colours
    top = 118 - height - 4
    half_top = width / 2
    half_bottom = width / 2 - 4
    left_top, right_top = 64 - half_top, 64 + half_top
    left_bottom, right_bottom = 64 - half_bottom, 64 + half_bottom
    bottom = 112
    parts = [SHADOW.format(rx=width / 2 + 6)]
    # The handle at the back, above the lid
    parts.append(
        f'<rect x="{left_top + 6}" y="{top - 9}" width="{width - 12}" height="5.5" '
        f'rx="2.75" fill="{WHEEL}"/>'
    )
    # Wheels behind the body
    for x in (left_bottom + 3, right_bottom - 3):
        parts.append(f'<circle cx="{x}" cy="{bottom}" r="7" fill="{WHEEL}"/>')
        parts.append(f'<circle cx="{x}" cy="{bottom}" r="2.4" fill="{HUB}"/>')
    # The body narrows towards the bottom
    parts.append(
        f'<path d="M{left_top} {top + 4}H{right_top}L{right_bottom} {bottom - 3}'
        f'q0 4-4 4H{left_bottom + 4}q-4 0-4-4z" fill="{body}"/>'
    )
    # Shade on the right, light on the left
    parts.append(
        f'<path d="M{right_top - 9} {top + 4}H{right_top}L{right_bottom} {bottom - 3}'
        f'q0 4-4 4h-5z" fill="{side}" opacity=".55"/>'
    )
    parts.append(
        f'<path d="M{left_top + 4} {top + 4}h5l-3 {bottom - top - 8}h-4z" '
        f'fill="{light}" opacity=".5"/>'
    )
    # The rim under the lid
    parts.append(
        f'<path d="M{left_top} {top + 4}H{right_top}l-.4 5H{left_top + 0.4}z" '
        f'fill="{side}" opacity=".7"/>'
    )
    if holes:
        # A ventilated bin for food waste
        for row in range(3):
            for col in range(7):
                cx = 64 - 15 + col * 5
                cy = top + 15 + row * 4.4
                parts.append(f'<circle cx="{cx}" cy="{cy:.1f}" r="1" fill="{side}"/>')
    # The lid, a little wider than the body
    parts.append(
        f'<rect x="{left_top - 3}" y="{top - 4}" width="{width + 6}" height="9" '
        f'rx="3.5" fill="{lid_main}"/>'
    )
    parts.append(
        f'<rect x="{left_top - 3}" y="{top + 2}" width="{width + 6}" height="3" '
        f'rx="1.5" fill="{lid_side}"/>'
    )
    parts.append(
        f'<rect x="{left_top}" y="{top - 3}" width="{width - 4}" height="2" rx="1" '
        f'fill="{lid_light}" opacity=".6"/>'
    )
    if split is not None:
        parts.append(
            f'<rect x="{split - 1:.1f}" y="{top - 4}" width="2" height="9" '
            f'fill="{lid_side}"/>'
        )
    parts.append(front.format(top=top, bottom=bottom))
    return "".join(parts)


def emboss(x: float, y: float, text: str, colour: str = "#fff") -> str:
    """Return the volume as it is moulded into the plastic."""
    return (
        f'<text x="{x}" y="{y}" font-family="Work Sans,Segoe UI,Roboto,Arial,sans-serif" '
        f'font-size="7" font-weight="600" text-anchor="middle" fill="{colour}" '
        f'opacity=".55">{text}</text>'
    )


def bin_brown() -> str:
    front = sticker(64, 82, FOOD, "food") + emboss(64, 104, "140 L")
    return wheelie_bin(BROWN, width=50, height=74, holes=True, front=front)


def bin_green(lid: tuple[str, str, str] | None = None) -> str:
    front = sticker(64, 72, RESIDUAL, "residual") + emboss(64, 102, "190 L")
    return wheelie_bin(GREEN, width=54, height=78, lid=lid, front=front)


def bin_grey() -> str:
    # For waste the integration does not know: a blank label, no pictogram.
    front = (
        '<rect x="52" y="62" width="24" height="16" rx="3" fill="#fff" opacity=".9"/>'
        '<path d="M57 68h14M57 72.5h9" stroke="#9aa0a4" stroke-width="2" '
        'stroke-linecap="round"/>' + emboss(64, 102, "190 L")
    )
    return wheelie_bin(GREY, width=54, height=78, front=front)


def sortera_hemma(
    left: tuple[str, str],
    right: tuple[str, str],
    *,
    volume: str,
    width: float = 58,
    height: float = 80,
    split_lid: bool = True,
    label_y: float = 60,
) -> str:
    """A dark grey bin of Sortera hemma, with two compartments side by side.

    The compartments take 40 and 60 percent of the bin, the smaller on the
    left. The bins for food and residual waste, and for paper and plastic,
    have a lid for each compartment; the bin for glass has one lid.
    """
    left_edge = 64 - width / 2
    wall = left_edge + width * 0.4
    front = (
        label((left_edge + wall) / 2, label_y, *left, w=min(18, width * 0.4 - 5))
        + label((wall + left_edge + width) / 2, label_y, *right, w=20)
        + f'<rect x="{wall - 0.6:.1f}" y="{{top}}" width="1.2" height="{height - 15}" '
        'fill="#1f2021" opacity=".6"/>' + emboss(64, 104, volume)
    )
    return wheelie_bin(
        DARK_GREY,
        width=width,
        height=height,
        split=wall if split_lid else None,
        front=front,
    )


def fni_food_residual() -> str:
    # 240 liters: 96 for food waste and 144 for residual waste
    return sortera_hemma((FOOD, "food"), (RESIDUAL, "residual"), volume="240 L")


def fni_paper_plastic() -> str:
    # 370 liters: 148 for plastic packaging and 222 for paper packaging
    return sortera_hemma(
        (PLASTIC, "plastic"),
        (PAPER, "paper"),
        volume="370 L",
        width=74,
        height=84,
        label_y=58,
    )


def fni_glass() -> str:
    # 240 liters: 97 for clear glass and 143 for coloured glass, under one lid
    return sortera_hemma(
        (GLASS, "glass"), (GLASS, "glass-coloured"), volume="240 L", split_lid=False
    )


def metal_box_hung(x: float, y: float) -> str:
    """The box for metal packaging, hung on the side of a bin: its narrow end."""
    body, side, light = DARK_GREY
    return (
        # The hook over the rim of the bin
        f'<path d="M{x + 3} {y + 2}v-7q0-3-3-3h-5" stroke="{WHEEL}" stroke-width="2.6" '
        'fill="none" stroke-linecap="round"/>'
        f'<rect x="{x}" y="{y}" width="21" height="40" rx="3" fill="{body}"/>'
        f'<rect x="{x + 14}" y="{y}" width="7" height="40" rx="3" fill="{side}" '
        'opacity=".7"/>'
        f'<rect x="{x}" y="{y}" width="21" height="4" rx="2" fill="{light}"/>'
        + label(x + 10.5, y + 19, METAL, "metal", w=14, h=13)
    )


def fni_glass_metal() -> str:
    # The bin for glass, with the box for metal hung on it on the pickup day
    return f'<g transform="translate(-9 0)">{fni_glass()}</g>' + metal_box_hung(86, 38)


def metal_box() -> str:
    """The box of 25 liters for metal packaging, that hangs on the glass bin."""
    body, side, light = DARK_GREY
    return (
        SHADOW.format(rx=32)
        # Two hooks at the back, to hang it on the bin
        + f'<path d="M46 50v-9q0-4 4-4h2M82 50v-9q0-4-4-4h-2" stroke="{WHEEL}" '
        'stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        + f'<path d="M34 50h60l-3 58q-.3 4-4.3 4H41.3q-4 0-4.3-4z" fill="{body}"/>'
        + f'<path d="M80 50h14l-3 58q-.3 4-4.3 4H77z" fill="{side}" opacity=".6"/>'
        + f'<path d="M38 54h5l-2 52h-4z" fill="{light}" opacity=".5"/>'
        + f'<rect x="31" y="45" width="66" height="9" rx="3.5" fill="{body}"/>'
        + f'<rect x="31" y="51" width="66" height="3" rx="1.5" fill="{side}"/>'
        + f'<rect x="34" y="46" width="60" height="2" rx="1" fill="{light}" '
        'opacity=".6"/>'
        + label(64, 78, METAL, "metal", w=24, h=20)
        + emboss(64, 104, "25 L")
    )


def four_compartment(number: int) -> str:
    badge = (
        '<circle cx="64" cy="72" r="13" fill="#fff"/>'
        f'<circle cx="64" cy="72" r="11" fill="{SRV_GREEN}"/>'
        '<text x="64" y="77.5" font-family="Work Sans,Segoe UI,Roboto,Arial,sans-serif" '
        f'font-size="16" font-weight="700" text-anchor="middle" fill="#fff">{number}</text>'
    )
    # Four lids side by side, one per compartment
    lids = "".join(
        f'<rect x="{x}" y="{{top_lid}}" width="1.6" height="9" fill="#24502a"/>'
        for x in (45.6, 63.2, 80.8)
    )
    front = badge + emboss(64, 104, "370 L")
    drawing = wheelie_bin(GREEN, width=74, height=84, front=front)
    top = 118 - 84 - 4
    return drawing + lids.replace("{top_lid}", str(top - 4))


def container_660() -> str:
    """A big container on four wheels, for residual waste at apartment buildings."""
    parts = [SHADOW.format(rx=50)]
    body, side, light = GREEN
    for x in (26, 102):
        parts.append(f'<circle cx="{x}" cy="108" r="7" fill="{WHEEL}"/>')
        parts.append(f'<circle cx="{x}" cy="108" r="2.4" fill="{HUB}"/>')
    parts.append(
        f'<path d="M14 44h100l-6 58q-.5 4-4.5 4h-79q-4 0-4.5-4z" fill="{body}"/>'
    )
    parts.append(
        f'<path d="M100 44h14l-6 58q-.5 4-4.5 4h-6z" fill="{side}" opacity=".55"/>'
    )
    parts.append(f'<path d="M19 50h5l-3 50h-4z" fill="{light}" opacity=".5"/>')
    parts.append(f'<path d="M14 44h100l-.4 5H14.4z" fill="{side}" opacity=".7"/>')
    # Lids in two halves, and the bar to push it with
    parts.append(
        f'<rect x="10" y="34" width="108" height="10" rx="3.5" fill="{body}"/>'
    )
    parts.append(f'<rect x="10" y="41" width="108" height="3" rx="1.5" fill="{side}"/>')
    parts.append(f'<rect x="63" y="34" width="2" height="10" fill="{side}"/>')
    parts.append(
        f'<rect x="13" y="35" width="48" height="2" rx="1" fill="{light}" opacity=".6"/>'
    )
    parts.append(f'<rect x="8" y="54" width="112" height="5" rx="2.5" fill="{WHEEL}"/>')
    for x in (44, 84):
        parts.append(f'<circle cx="{x}" cy="111" r="5" fill="{WHEEL}"/>')
    parts.append(sticker(64, 80, RESIDUAL, "residual", r=10))
    parts.append(emboss(96, 98, "660 L"))
    return "".join(parts)


def garden_bin() -> str:
    front = sticker(64, 72, GARDEN, "garden", r=10) + emboss(64, 104, "370 L")
    colours = ("#5d8a3c", "#476d2d", "#7aa657")
    return wheelie_bin(colours, width=70, height=84, front=front)


def ground(depth_top: float = 52) -> str:
    """Return a round cut through the ground, with grass on top."""
    return (
        '<defs><clipPath id="earth"><circle cx="64" cy="64" r="58"/></clipPath></defs>'
        '<g clip-path="url(#earth)">'
        f'<rect x="0" y="{depth_top}" width="128" height="80" fill="{SOIL}"/>'
        f'<rect x="0" y="{depth_top + 34}" width="128" height="50" fill="{SOIL_DARK}" '
        'opacity=".55"/>'
        f'<rect x="0" y="{depth_top - 4}" width="128" height="7" fill="{GRASS}"/>'
        '<g fill="#5b9139">'
        + "".join(
            f'<path d="M{x} {depth_top - 4}l2-5 2 5z"/>' for x in range(4, 126, 9)
        )
        + "</g></g>"
    )


def manhole(x: float, y: float, w: float = 20) -> str:
    """Return a lid at ground level, seen from the side."""
    return (
        f'<rect x="{x - w / 2}" y="{y - 3}" width="{w}" height="5" rx="2" fill="#4a4d50"/>'
        f'<rect x="{x - w / 2 + 2}" y="{y - 2}" width="{w - 4}" height="1.4" rx=".7" '
        'fill="#6d7175"/>'
    )


def closed_tank() -> str:
    """A closed tank for the toilet, under the lawn."""
    tank = (
        '<rect x="22" y="62" width="84" height="44" rx="22" fill="#e9eef4" '
        f'stroke="{SRV_BLUE}" stroke-width="3"/>'
        '<path d="M24.5 86h79v4c0 7-6 13.5-13.5 13.5H38c-7.5 0-13.5-6.5-13.5-13.5z" '
        'fill="#7d9cc0"/>'
        '<path d="M25 86h78" stroke="#5f83ad" stroke-width="1.5"/>'
        '<path d="M32 90q4 3 8 0t8 0 8 0 8 0 8 0 8 0 8 0" stroke="#9fb8d4" '
        'stroke-width="1.2" fill="none"/>'
        f'<rect x="54" y="47" width="20" height="17" fill="{SRV_BLUE}"/>'
        '<rect x="57" y="47" width="14" height="17" fill="#e9eef4"/>'
        # The pipe from the house
        f'<path d="M6 70h18" stroke="{SRV_BLUE}" stroke-width="5"/>'
        # A vent
        '<path d="M92 62V40" stroke="#6d7175" stroke-width="3"/>'
        '<path d="M88 40h8" stroke="#6d7175" stroke-width="3" stroke-linecap="round"/>'
    )
    return ground() + tank + manhole(64, 48, 24)


def septic_tank() -> str:
    """A septic tank with three chambers, under the lawn."""
    tank = (
        f'<rect x="18" y="60" width="92" height="46" rx="10" fill="#eef1f4" '
        f'stroke="{SRV_BLUE}" stroke-width="3"/>'
        '<path d="M19.5 92h89v4c0 4.4-3.6 8.5-8 8.5h-73c-4.4 0-8-4.1-8-8.5z" fill="#8a6f52"/>'
        '<path d="M19.5 76h89v16h-89z" fill="#9db6d2" opacity=".7"/>'
        f'<path d="M49 61v35M79 61v35" stroke="{SRV_BLUE}" stroke-width="2.4"/>'
        f'<rect x="28" y="47" width="14" height="15" fill="{SRV_BLUE}"/>'
        '<rect x="31" y="47" width="8" height="15" fill="#eef1f4"/>'
        f'<rect x="86" y="47" width="14" height="15" fill="{SRV_BLUE}"/>'
        '<rect x="89" y="47" width="8" height="15" fill="#eef1f4"/>'
        f'<path d="M4 70h16M108 74h16" stroke="{SRV_BLUE}" stroke-width="5"/>'
    )
    return ground() + tank + manhole(35, 48, 18) + manhole(93, 48, 18)


def treatment_plant() -> str:
    """A small treatment plant, with its control box on the lawn."""
    tank = (
        '<path d="M30 58h68v40c0 6-5 10-11 10H41c-6 0-11-4-11-10z" fill="#eef1f4" '
        f'stroke="{SRV_BLUE}" stroke-width="3"/>'
        '<path d="M31.5 84h65v14c0 5-4 8.5-9.5 8.5H41c-5.5 0-9.5-3.5-9.5-8.5z" '
        'fill="#8a6f52" opacity=".85"/>'
        '<path d="M31.5 70h65v14h-65z" fill="#9db6d2" opacity=".7"/>'
        f'<path d="M64 60v38" stroke="{SRV_BLUE}" stroke-width="2.4"/>'
        # Air bubbles
        '<g fill="#fff" opacity=".9"><circle cx="74" cy="80" r="1.6"/>'
        '<circle cx="80" cy="75" r="1.2"/><circle cx="86" cy="79" r="1.4"/>'
        '<circle cx="78" cy="88" r="1.1"/></g>'
        f'<path d="M10 66h21" stroke="{SRV_BLUE}" stroke-width="5"/>'
        # The control box
        f'<rect x="84" y="22" width="26" height="28" rx="3" fill="{SRV_GREEN}"/>'
        '<rect x="84" y="22" width="26" height="6" rx="3" fill="#00521b"/>'
        '<circle cx="104" cy="35" r="2.4" fill="#9be15d"/>'
        '<rect x="89" y="33" width="9" height="2" rx="1" fill="#e5f2e9" opacity=".8"/>'
        '<rect x="89" y="38" width="9" height="2" rx="1" fill="#e5f2e9" opacity=".8"/>'
        '<rect x="95" y="50" width="4" height="5" fill="#3a3c3e"/>'
    )
    return ground() + tank + manhole(48, 48, 26)


def phosphorus_trap() -> str:
    """A well with a filter sack that binds phosphorus."""
    well = (
        '<rect x="36" y="44" width="56" height="64" rx="4" fill="#b9bcc0"/>'
        '<rect x="41" y="44" width="46" height="62" fill="#e5e7ea"/>'
        # The filter sack
        '<path d="M45 56h38v40c0 5-4 8-8 8H53c-4 0-8-3-8-8z" fill="#fafafa" '
        'stroke="#c9ccd0" stroke-width="1.4"/>'
        '<path d="M50 56l-4-8M78 56l4-8" stroke="#8b8f94" stroke-width="2"/>'
        f'<circle cx="64" cy="80" r="11" fill="{SRV_BLUE}"/>'
        '<text x="64" y="85.5" font-family="Work Sans,Segoe UI,Roboto,Arial,sans-serif" '
        'font-size="15" font-weight="700" text-anchor="middle" fill="#fff">P</text>'
        '<rect x="32" y="40" width="64" height="6" rx="3" fill="#4a4d50"/>'
    )
    return ground(58) + well


def grease_trap() -> str:
    """A grease trap: fat floats on the water, sludge sinks."""
    tank = (
        f'<rect x="20" y="60" width="88" height="46" rx="10" fill="#eef1f4" '
        f'stroke="{SRV_PINK}" stroke-width="3"/>'
        '<path d="M21.5 96h85v1c0 4-3.6 7.5-8 7.5h-69c-4.4 0-8-3.5-8-7.5z" fill="#8a6f52"/>'
        '<path d="M21.5 76h85v20h-85z" fill="#9db6d2" opacity=".7"/>'
        '<path d="M21.5 68h85v8h-85z" fill="#f2c94c"/>'
        '<path d="M21.5 68h85" stroke="#e0b232" stroke-width="1.2"/>'
        f'<path d="M48 61v22M80 70v34" stroke="{SRV_PINK}" stroke-width="2.4"/>'
        f'<path d="M4 72h18M106 86h18" stroke="{SRV_PINK}" stroke-width="5"/>'
        f'<rect x="57" y="47" width="14" height="14" fill="{SRV_PINK}"/>'
        '<rect x="60" y="47" width="8" height="14" fill="#eef1f4"/>'
    )
    return ground() + tank + manhole(64, 48, 22)


def latrine() -> str:
    """A latrine container of 23 liters, with a lid and a handle."""
    return (
        SHADOW.format(rx=30)
        + '<path d="M40 52h48l-5 58q-.4 4-4.4 4H49.4q-4 0-4.4-4z" fill="#e3e6e9"/>'
        + '<path d="M78 52h10l-5 58q-.4 4-4.4 4H74z" fill="#c6cbd0"/>'
        + '<path d="M44 58h4l-3 50h-3z" fill="#fff" opacity=".7"/>'
        + '<path d="M42 70h44M43 92h42" stroke="#c6cbd0" stroke-width="1.6"/>'
        + '<path d="M38 50c0-14 52-14 52 0" stroke="#5a5e63" stroke-width="3" fill="none"/>'
        + '<rect x="35" y="44" width="58" height="10" rx="4" fill="#5a5e63"/>'
        + '<rect x="38" y="45" width="40" height="2" rx="1" fill="#80858a"/>'
        + f'<rect x="51" y="74" width="26" height="14" rx="3" fill="{SRV_GREEN}"/>'
        + '<text x="64" y="84" font-family="Work Sans,Segoe UI,Roboto,Arial,sans-serif" '
        'font-size="7.5" font-weight="700" text-anchor="middle" fill="#fff">23 L</text>'
    )


def sack() -> str:
    """A sack in its holder, like the SopMaja on the islands."""
    return (
        SHADOW.format(rx=34)
        + '<path d="M36 112V40M92 112V40" stroke="#5a5e63" stroke-width="4" '
        'stroke-linecap="round"/>'
        + '<path d="M30 112h16M82 112h16" stroke="#5a5e63" stroke-width="4" '
        'stroke-linecap="round"/>'
        + '<path d="M38 42c4 0 8 2 26 2s22-2 26-2l-2 6c-4 6-2 14 2 22 4 9 4 24-2 32'
        '-4 6-12 8-24 8s-20-2-24-8c-6-8-6-23-2-32 4-8 6-16 2-22z" fill="#f2f0ea"/>'
        + '<path d="M80 50c3 8 2 15 6 22 4 9 3 22-2 30" stroke="#d8d4c9" '
        'stroke-width="5" fill="none" opacity=".8"/>'
        + '<path d="M50 56c-3 10 2 16-2 30" stroke="#fff" stroke-width="3" fill="none"/>'
        + '<rect x="32" y="38" width="64" height="7" rx="3.5" fill="#3a3c3e"/>'
        + sticker(64, 80, RESIDUAL, "residual", r=9)
    )


DRAWINGS = {
    "bin-brown": ("Brown bin for food waste", bin_brown),
    "bin-green": ("Green bin for residual waste", bin_green),
    "bin-green-black-lid": (
        "Green bin with a black lid",
        lambda: bin_green(lid=BLACK),
    ),
    "bin-grey": ("Bin", bin_grey),
    "container-660": ("Container of 660 liters", container_660),
    "fni-food-residual": ("Bin for food and residual waste", fni_food_residual),
    "fni-paper-plastic": ("Bin for paper and plastic packaging", fni_paper_plastic),
    "fni-glass-metal": ("Bin for glass, with a box for metal", fni_glass_metal),
    "fni-glass": ("Bin for clear and coloured glass", fni_glass),
    "metal-box": ("Box for metal packaging", metal_box),
    "four-compartment-1": ("Four-compartment bin 1", lambda: four_compartment(1)),
    "four-compartment-2": ("Four-compartment bin 2", lambda: four_compartment(2)),
    "garden-bin": ("Bin for garden waste", garden_bin),
    "closed-tank": ("Closed tank", closed_tank),
    "septic-tank": ("Septic tank", septic_tank),
    "treatment-plant": ("Small treatment plant", treatment_plant),
    "phosphorus-trap": ("Phosphorus trap", phosphorus_trap),
    "grease-trap": ("Grease trap", grease_trap),
    "latrine": ("Latrine container", latrine),
    "sack": ("Sack in a holder", sack),
}


def icon(size: int = 256) -> str:
    """Return the icon of the integration: a bin with a calendar tick."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="{size}" '
        f'height="{size}">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#1f9a4a"/><stop offset="1" stop-color="#006822"/>'
        "</linearGradient></defs>"
        '<rect width="256" height="256" rx="56" fill="url(#g)"/>'
        # The handle, the lid and the body of a bin
        '<rect x="84" y="50" width="88" height="12" rx="6" fill="#0b4d1f" opacity=".55"/>'
        '<rect x="62" y="62" width="132" height="22" rx="9" fill="#fff"/>'
        '<path d="M72 92h112l-11 112q-1 10-11 10H94q-10 0-11-10z" fill="#fff"/>'
        '<rect x="62" y="80" width="132" height="6" rx="3" fill="#cfe7d6"/>'
        # A tick for a pickup that is coming
        '<circle cx="128" cy="150" r="34" fill="#006822"/>'
        '<path d="M111 150l12 12 22-24" stroke="#fff" stroke-width="10" fill="none" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>\n"
    )


def main() -> None:
    """Write every picture."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    for name, (title, draw) in DRAWINGS.items():
        (IMAGES / f"{name}.svg").write_text(svg(draw(), title), encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "icon.svg").write_text(icon(), encoding="utf-8")


if __name__ == "__main__":
    main()
