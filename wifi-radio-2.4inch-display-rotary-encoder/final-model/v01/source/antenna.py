"""Picture Tube folded antenna and adhesive foot meshes, assembled millimetres.

X runs left to right, Y runs front to back, Z runs up from the cabinet base.
The decorative antenna takes a smooth 3 mm pin along Y.
Requires manifold3d 3.3.2.
"""
from argparse import ArgumentParser
from math import sqrt
from pathlib import Path
from struct import pack

from manifold3d import CrossSection, Manifold

RESOLUTION = 72
PIN = 3
PIVOT = (108.0, 43.0, 69.0)
TIP_LENGTH = 8.0
FOLDED_LENGTH = 70.0
TIP_X = PIVOT[0] - FOLDED_LENGTH
ROD_X = TIP_X + TIP_LENGTH
RAIL_Z = 66.2


def block(x, y, z, w, d, h):
    return Manifold.cube((w, d, h)).translate((x, y, z))


def radial(length, radius, x, y, z, axis="z", far_radius=-1.0):
    cylinder = Manifold.cylinder(length, radius, far_radius, RESOLUTION)
    if axis == "x":
        cylinder = cylinder.rotate((0, 90, 0))
    elif axis == "y":
        cylinder = cylinder.rotate((-90, 0, 0))
    return cylinder.translate((x, y, z))


def base_plate(x, y, z, w, d, h, radius):
    circle = CrossSection.circle(radius, RESOLUTION)
    corners = [circle.translate((cx, cy))
               for cx in (x + radius, x + w - radius)
               for cy in (y + radius, y + d - radius)]
    return CrossSection.batch_hull(corners).extrude(h).translate((0, 0, z))


def hinge():
    x, y, z = PIVOT
    body = base_plate(101.0, 37.9, 64.0, 13.3, 10.2, 1.75, 1.5)
    for ear_y in (38.4, 45.3):
        thickness = 2.3
        body += radial(thickness, 3.65, x, ear_y, z, "y")
        body += block(x - 3.55, ear_y, 65.55, 7.1, thickness, 3.55)
    body -= radial(12.0, 1.65, x, y - 6, z, "y")
    body -= radial(4.6, 3.88, x, y - 2.3, z, "y")
    for screw_x in (104, 111):
        body -= radial(4.2, 1.18, screw_x, y, 63.6)
    return body


def rod():
    x, y, z = PIVOT
    shaft = radial(103.8 - ROD_X, 2.5, ROD_X, y, z, "x")
    # A flat 2.8 mm bed contact runs along the underside, hidden when installed.
    shaft += block(ROD_X, y - 1.4, RAIL_Z, 103.9 - ROD_X, 2.8, 1.15)
    shaft += block(102.7, y - 1.65, RAIL_Z, 5.3, 3.3, 5.1)
    shaft += radial(3.3, 3.65, x, y - 1.65, z, "y")
    shaft -= block(102, 38, 63, 13, 10, RAIL_Z - 63)
    shaft -= radial(5.0, 1.65, x, y - 2.5, z, "y")
    plug = radial(3.6, 1.48, ROD_X - 3.45, y, z, "x")
    lead_in = radial(0.4, 1.25, ROD_X - 3.85, y, z, "x", 1.48)
    return shaft + plug + lead_in


def tip():
    _, y, z = PIVOT
    cap = radial(0.8, 1.85, TIP_X, y, z, "x", 2.5)
    cap += radial(TIP_LENGTH - 0.8, 2.5, TIP_X + 0.8, y, z, "x")
    cap += block(TIP_X + 0.8, y - 1.4, RAIL_Z, TIP_LENGTH - 0.8, 2.8, 1.15)
    # Leave room for the painted rim and add a flared entry on the white peg side.
    cap -= radial(4.5, 1.65, ROD_X - 4.3, y, z, "x")
    cap -= radial(0.65, 1.65, ROD_X - 0.5, y, z, "x", 1.85)
    return cap


def rest_clip():
    x, y, z = 53.0, PIVOT[1], PIVOT[2]
    base = base_plate(x - 4.0, y - 4.05, 64.0, 8.0, 8.1, 1.5, 1.1)
    base += block(x - 3.1, y - 3.9, 65.3, 6.2, 7.8, 4.55)
    base -= radial(7.0, 2.76, x - 3.5, y, z, "x")
    base -= block(x - 3.5, y - 1.55, 66.00, 7, 3.10, 1.55)
    base -= block(x - 3.5, y - 2.62, 69.0, 7, 5.24, 3.0)
    base -= radial(3.0, 1.17, x, y, 63.5)
    base -= radial(4.8, 1.95, x, y, 65.95)
    return base


def foot():
    # One reusable STL, with four instances on the assembled cabinet.
    base = radial(0.45, 4.10, 0, 0, -2.0, far_radius=4.6)
    base += radial(1.57, 4.6, 0, 0, -1.57)
    return base


def vector(a, b):
    return tuple(b[i] - a[i] for i in range(3))


def write_stl(solid, file):
    if len(solid.decompose()) != 1 or solid.volume() <= 0:
        raise ValueError(f"Expected one solid for {file.name}")
    mesh = solid.to_mesh()
    vertices, triangles = mesh.vert_properties[:, :3].tolist(), mesh.tri_verts.tolist()
    with file.open("wb") as f:
        f.write(b"Picture Tube antenna and foot, millimetres".ljust(80, b"\0"))
        f.write(pack("<I", len(triangles)))
        for group in triangles:
            a, b, c = [vertices[index] for index in group]
            u, v = vector(a, b), vector(a, c)
            x, y, z = u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]
            length = sqrt(x*x + y*y + z*z)
            if length == 0:
                raise ValueError(f"Degenerate triangle in {file.name}")
            f.write(pack("<12fH", x/length, y/length, z/length, *a, *b, *c, 0))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "STL")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, shape in (("Antenna-Hinge", hinge()), ("Antenna-White-Rod", rod()),
                        ("Antenna-Paintable-Tip", tip()), ("Antenna-Rest-Clip", rest_clip()),
                        ("Cabinet-Foot", foot())):
        write_stl(shape, args.output / f"{name}.stl")
        print(name, tuple(round(value, 2) for value in shape.bounding_box()))
    assert (hinge() ^ rod()).volume() < 1e-5, "Folded rod overlaps hinge"
    assert (rod() ^ tip()).volume() < 1e-5, "Tip bore overlaps rod"
    assert (rest_clip() ^ rod()).volume() < 1e-5, "Folded rod overlaps rest clip"
    for angle in range(0, 91, 5):
        swing = rod().translate(tuple(-p for p in PIVOT)).rotate((0, angle, 0)).translate(PIVOT)
        assert (swing ^ hinge()).volume() < 1e-4, f"Hinge collision at {angle} degrees"
        assert (swing ^ rest_clip()).volume() < 1e-4, f"Clip collision at {angle} degrees"
