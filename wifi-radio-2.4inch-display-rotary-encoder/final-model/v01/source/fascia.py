"""Picture Tube fascia, optical masks, collar options and brass-colour stripe.

Run with Python, numpy and manifold3d. Dimensions are millimetres. The front
parts use X/Z as their horizontal plane in print orientation, with the flat
back on the build plate and relief pointing up. Assembly mappings are below.
"""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
from struct import pack

import numpy as np
from manifold3d import CrossSection, Error, Manifold

BODY_W = 118.0
BODY_H = 64.0
BODY_R = 7.0
FASCIA_D = 3.0
SCREEN = (46.0, 32.0)
ENCODER = (97.5, 27.5)
STRIPE = (97.5, 39.5)
CABINET_SCREWS = [(x, z) for x in (4.65, 113.35) for z in (9.0, 55.0)]
MASK_SCREWS = [(11.0, 32.0), (81.0, 32.0)]
MASK_THICKNESS = 0.95
STRIPE_DEPTH = 0.5
CIRCLE_SEGMENTS = 80


def rounded(w: float, h: float, r: float, center: tuple[float, float] = (0.0, 0.0)) -> CrossSection:
    """Centred round rectangle, positioned in the fascia's X/Z plane."""
    if not 0 < 2 * r < min(w, h):
        raise ValueError(f"Radius {r} does not fit {w} x {h}")
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(
        r, circular_segments=CIRCLE_SEGMENTS
    ).translate(center)


def disk(diameter: float, center: tuple[float, float] = (0.0, 0.0)) -> CrossSection:
    return CrossSection.circle(diameter / 2.0, CIRCLE_SEGMENTS).translate(center)


def lift(outline: CrossSection, low: float, high: float) -> Manifold:
    return outline.extrude(high - low).translate((0, 0, low))


def transition(back: CrossSection, front: CrossSection, low: float, high: float) -> Manifold:
    """Ruled bevel between profiles using thin slices at the two ends."""
    skin = min(0.04, (high - low) / 4.0)
    return Manifold.batch_hull([lift(back, low, low + skin), lift(front, high - skin, high)])


def fascia() -> Manifold:
    center = (BODY_W / 2.0, BODY_H / 2.0)
    outer = rounded(BODY_W, BODY_H, BODY_R, center)
    front_profile = rounded(BODY_W - 0.90, BODY_H - 0.90, BODY_R - 0.45, center)
    panel = lift(outer, 0.0, 2.49) + transition(outer, front_profile, 2.44, FASCIA_D)
    # The bezel sets the optical throat. This enlarged tunnel allows 1.5 mm of
    # in-plane mask shift, and flares toward the front to preserve sight lines.
    back_opening = rounded(55.2, 42.7, 1.35, SCREEN)
    front_opening = rounded(58.4, 44.2, 3.1, SCREEN)
    window = lift(back_opening, -0.2, 0.44) + transition(back_opening, front_opening, 0.39, 3.18)

    # Brass bands wrap the front corner up to the rear fascia seam. A narrow
    # paint break remains between the fascia and the side bands on the sleeve.
    stripe_profile = rounded(BODY_W + 1.2, BODY_H + 1.2, BODY_R + 0.60, center)
    band_limit = transition(stripe_profile, front_profile, 3.41, 3.61)
    band_limit = lift(stripe_profile, 0.0, 3.46) + band_limit
    for z in (5.0, 9.0):
        slab = lift(CrossSection.square((BODY_W + 4.0, 1.20), center=True).translate((center[0], z)), -0.05, 3.62)
        panel += band_limit ^ slab

    # Raised white flutes with eased tops. Their underside overlaps the panel.
    for offset in range(-3, 4):
        position = (ENCODER[0] + offset * 3.14, 48.7)
        rear = rounded(1.56, 12.0, 0.73, position)
        face = rounded(1.16, 11.55, 0.53, position)
        panel += lift(rear, 2.88, 3.32) + transition(rear, face, 3.28, 3.59)

    panel -= window + lift(disk(11.0, ENCODER), -0.2, 3.25)
    # Blind M2 pilots enter from behind. Keep at least 0.8 mm on the face side.
    for center in CABINET_SCREWS + MASK_SCREWS:
        panel -= lift(disk(1.72, center), -0.15, 2.20)

    seat = rounded(25.30, 1.76, 0.61, STRIPE)
    panel -= lift(seat, FASCIA_D - STRIPE_DEPTH, FASCIA_D + 0.27)
    return panel.translate((-BODY_W / 2.0, -BODY_H / 2.0, 0.0))


def optical_mask(width: float, height: float) -> Manifold:
    frame = lift(rounded(62.25, 47.25, 3.0), 0.0, MASK_THICKNESS)
    for x in (-35.0, 35.0):
        frame += lift(rounded(13.4, 10.4, 1.5, (x, 0.0)), 0.0, MASK_THICKNESS)
        # Rounded-square clearance allows continuous X and Z registration when
        # held behind the fascia with M2 screws and broad (9-10 mm) washers.
        frame -= lift(rounded(5.65, 5.65, 0.80, (x, 0.0)), -0.18, MASK_THICKNESS + 0.18)
    throat = rounded(width, height, 1.0)
    exit_profile = rounded(width + 0.40, height + 0.40, 1.15)
    aperture = lift(throat, -0.18, 0.51) + transition(throat, exit_profile, 0.45, MASK_THICKNESS + 0.18)
    return frame - aperture


def collar(piloted: bool) -> Manifold:
    # Printed flange-down. The flange sits in front of the fascia.
    flange = lift(disk(15.5 if piloted else 16.3), 0.0, 0.80 if piloted else 0.90)
    if piloted:
        flange += lift(disk(10.65), 0.75, 3.20)
    return flange - lift(disk(7.20 if piloted else 7.30), -0.15, 3.40)


def brass_rule() -> Manifold:
    # Print white and add a champagne finish. The flat back is adhesive-ready.
    back = rounded(25.0, 1.50, 0.55)
    face = rounded(24.73, 1.24, 0.46)
    return lift(back, 0, 0.68) + transition(back, face, 0.64, 0.89)


def mesh_data(part: Manifold) -> tuple[np.ndarray, np.ndarray]:
    if part.status() != Error.NoError or part.is_empty() or part.volume() <= 0.0:
        raise ValueError(f"Invalid solid: {part.status()}")
    if len(part.decompose()) != 1:
        raise ValueError("Part contains disconnected solids")
    mesh = part.to_mesh()
    points = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
    triangles = np.asarray(mesh.tri_verts, dtype=np.uint32)
    a, b, c = [points[triangles[:, i]] for i in range(3)]
    if np.any(np.linalg.norm(np.cross(b - a, c - a), axis=1) <= 0.0):
        raise ValueError("Mesh contains an area-zero facet")
    return points, triangles


def save_stl(path: Path, part: Manifold) -> None:
    points, triangles = mesh_data(part)
    with path.open("wb") as output:
        output.write((path.stem.encode("ascii") + b" " * 80)[:80])
        output.write(pack("<I", len(triangles)))
        for vertex_ids in triangles:
            a, b, c = points[vertex_ids]
            normal = np.cross(b - a, c - a)
            normal /= np.linalg.norm(normal)
            output.write(pack("<12fH", *normal, *a, *b, *c, 0))


def export(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    parts = [
        ("Fascia-Streamline-Bands.stl", fascia()),
        ("Bezel-TFT-49p8x37p6.stl", optical_mask(49.8, 37.6)),
        ("Bezel-TFT-51p5x39p0.stl", optical_mask(51.5, 39.0)),
        ("Encoder-Collar-Piloted.stl", collar(piloted=True)),
        ("Encoder-Collar-Floating.stl", collar(piloted=False)),
        ("Brass-Rule-25mm.stl", brass_rule()),
    ]
    for name, part in parts:
        save_stl(directory / name, part)
        print(f"{name}: {part.num_tri()} triangles, bounds {part.bounding_box()}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path,
                        default=Path(__file__).resolve().parents[1] / "STL")
    export(parser.parse_args().directory)
