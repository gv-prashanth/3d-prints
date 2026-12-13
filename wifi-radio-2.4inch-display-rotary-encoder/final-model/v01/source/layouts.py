"""Reproduce the A1 mini plate layout and the preview's cabinet assembly."""
import json
from pathlib import Path
from pack_project import stl_mesh

SOURCE = Path(__file__).resolve().parent
STL = SOURCE.parent / "STL"
IDENTITY = (1, 0, 0, 0, 1, 0, 0, 0, 1)
BACK_DOWN = (1, 0, 0, 0, 0, -1, 0, 1, 0)
Y_MINUS_90 = (0, 0, 1, 0, 1, 0, -1, 0, 0)
UPPER_KEEPER_DOWN = (1, 0, 0, 0, -1, 0, 0, 0, -1)

# Specify display names, orientations, and local bed XY centres in mm.
PLATES = {
    "Cabinet sleeve": [
        ("Cabinet-Sleeve", BACK_DOWN, 90, 90),
    ],
    "Fascia and rear cover": [
        ("Fascia-Streamline-Bands", IDENTITY, 90, 49),
        ("Rear-Cover", BACK_DOWN, 90, 131),
    ],
    "Finish and fittings": [
        ("Bezel-TFT-49p8x37p6", IDENTITY, 53, 36),
        ("Knob-Fluted-18mm", IDENTITY, 122, 23),
        ("Knob-Socket-D-6mm", IDENTITY, 147, 23),
        ("Encoder-Collar-Floating", IDENTITY, 111, 49),
        ("USB-Plate-12x6", Y_MINUS_90, 149, 49),
        ("Antenna-White-Rod", IDENTITY, 48, 78),
        ("Antenna-Paintable-Tip", Y_MINUS_90, 96, 78),
        ("Antenna-Hinge", IDENTITY, 116, 79),
        ("Antenna-Rest-Clip", IDENTITY, 137, 79),
        ("Brass-Rule-25mm", IDENTITY, 29, 105),
        ("PCB-Lower-Saddle-Left", IDENTITY, 54, 109),
        ("PCB-Lower-Saddle-Right", IDENTITY, 73, 109),
        ("PCB-Upper-Keeper-Left", UPPER_KEEPER_DOWN, 92, 109),
        ("PCB-Upper-Keeper-Right", UPPER_KEEPER_DOWN, 111, 109),
        ("Cabinet-Foot", IDENTITY, 31, 138),
        ("Cabinet-Foot", IDENTITY, 53, 138),
        ("Cabinet-Foot", IDENTITY, 75, 138),
        ("Cabinet-Foot", IDENTITY, 97, 138),
    ],
    "Optional fitting alternatives": [
        ("Bezel-TFT-51p5x39p0", IDENTITY, 90, 40),
        ("Encoder-Collar-Piloted", IDENTITY, 24, 88),
        ("USB-Plate-Direct-Access", Y_MINUS_90, 55, 88),
        ("USB-Plate-Blank", Y_MINUS_90, 104, 88),
        ("Knob-Socket-Round-6mm", IDENTITY, 139, 88),
        ("Knob-Socket-Blank", IDENTITY, 161, 88),
        ("Knob-Socket-Round-7mm", IDENTITY, 24, 110),
        ("PCB-Lower-Saddle-Left-50p7", IDENTITY, 23, 136),
        ("PCB-Lower-Saddle-Right-50p7", IDENTITY, 43, 136),
        ("PCB-Upper-Keeper-Left-50p7", UPPER_KEEPER_DOWN, 63, 136),
        ("PCB-Upper-Keeper-Right-50p7", UPPER_KEEPER_DOWN, 83, 136),
        ("PCB-Lower-Saddle-Left-55p5", IDENTITY, 103, 136),
        ("PCB-Lower-Saddle-Right-55p5", IDENTITY, 123, 136),
        ("PCB-Upper-Keeper-Left-55p5", UPPER_KEEPER_DOWN, 143, 136),
        ("PCB-Upper-Keeper-Right-55p5", UPPER_KEEPER_DOWN, 163, 136),
    ],
}


def plate_parts(entries):
    rectangles = []
    parts = []
    for stem, rotation, x, y in entries:
        vertices, _ = stl_mesh(STL / f"{stem}.stl")
        axes = [[sum(v[i] * rotation[3 * i + a] for i in range(3))
                 for v in vertices] for a in range(3)]
        bounds = [(min(axis), max(axis)) for axis in axes]
        (u0, u1), (v0, v1), (z0, _) = bounds
        tx, ty = x - (u0 + u1) / 2, y - (v0 + v1) / 2
        rect = (u0 + tx, u1 + tx, v0 + ty, v1 + ty)
        for other_name, (ox0, ox1, oy0, oy1) in rectangles:
            spacing = max(rect[0] - ox1, ox0 - rect[1],
                          rect[2] - oy1, oy0 - rect[3])
            if spacing < 3:
                raise ValueError(f"Insufficient plate spacing between {stem} and {other_name}")
        if min(rect[0], rect[2], 180 - rect[1], 180 - rect[3]) < 8:
            raise ValueError(f"Insufficient edge margin for {stem}")
        rectangles.append((stem, rect))
        name = stem
        if stem == "Cabinet-Foot":
            copy_number = 1 + sum(p["path"].endswith("/Cabinet-Foot.stl") for p in parts)
            name = f"{stem} {copy_number}"
        part = {"name": name, "path": f"../STL/{stem}.stl",
                "transform": [*rotation, tx, ty, -z0]}
        if stem == "Cabinet-Sleeve":
            part["supports"] = True
        parts.append(part)
    return parts


# Geometry in cabinet coordinates. The bezel uses the mid-point of its travel.
FRONT_PLANE = (1, 0, 0, 0, 0, 1, 0, -1, 0)
SHAFT_AXIS = (1, 0, 0, 0, 0, -1, 0, 1, 0)
ASSEMBLY = {
    stem: (*IDENTITY, 0, 0, 0) for stem in (
        "Cabinet-Sleeve", "Rear-Cover", "USB-Plate-12x6",
        "PCB-Lower-Saddle-Left", "PCB-Lower-Saddle-Right",
        "PCB-Upper-Keeper-Left", "PCB-Upper-Keeper-Right",
        "Antenna-Hinge", "Antenna-White-Rod", "Antenna-Paintable-Tip", "Antenna-Rest-Clip",
    )
}
ASSEMBLY.update({
    "Fascia-Streamline-Bands": (*FRONT_PLANE, 59, 3, 32),
    "Bezel-TFT-49p8x37p6": (*FRONT_PLANE, 46, 3.95, 32),
    "Brass-Rule-25mm": (*FRONT_PLANE, 97.5, 0.5, 39.5),
    "Encoder-Collar-Floating": (*SHAFT_AXIS, 97.5, -0.9, 27.5),
    "Knob-Fluted-18mm": (*SHAFT_AXIS, 97.5, -13.6, 27.5),
    "Knob-Socket-D-6mm": (*SHAFT_AXIS, 97.5, -11.2, 27.5),
})
for index, (x, y) in enumerate(((12, 12), (106, 12), (12, 42), (106, 42)), start=1):
    ASSEMBLY[f"Cabinet-Foot {index}"] = (*IDENTITY, x, y, 0)


if __name__ == "__main__":
    layout = {"title": "Picture Tube | Streamline Bands | A1 mini",
              "plates": [{"name": name, "parts": plate_parts(parts)}
                         for name, parts in PLATES.items()]}
    (SOURCE / "print-layout.json").write_text(json.dumps(layout, indent=2) + "\n")
