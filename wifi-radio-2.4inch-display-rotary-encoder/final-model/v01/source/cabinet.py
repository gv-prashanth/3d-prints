"""Picture Tube sleeve and mechanical cabinet fittings, in millimetres.

Assembly coordinates: x right, y rearward, z up. Exported meshes retain
assembly coordinates. See PRINT_ROTATIONS for the respective bed faces.

Run with Python 3.10+, manifold3d and numpy. All screw pilots are smooth
as-printed holes for the indicated fasteners, with trial first engagement.
"""

from argparse import ArgumentParser
from math import sqrt
from pathlib import Path
from struct import pack

from manifold3d import CrossSection, Error, JoinType, Manifold, OpType
import numpy as np

WIDTH = 118.0
DEPTH = 52.0
HEIGHT = 64.0
RADIUS = 7.0
WALL = 2.50
FRONT = 3.0
BACK = DEPTH - WALL
PORT_Y = 35.0
PORT_Z = 32.0
PORT_TAB_Z = (15.4, 48.6)
FRONT_FASTENER_X = (4.65, WIDTH - 4.65)
FRONT_FASTENER_Z = (9.0, 55.0)
REAR_FASTENER_X = (4.2, WIDTH - 4.2)
REAR_FASTENER_Z = (19.0, 45.0)
MOUNT_X = (24.0, 93.0)
BOARD_Y = 24.0
BOSS_LAND_Z = 3.2
RAIL_SCREW_Y = 30.2
CIRCULAR_SEGMENTS = 96
VOID_MARGIN = 0.06
ROOF_MOUNTS = ((104.0, 43.0), (111.0, 43.0), (53.0, 43.0))

def join(parts):
    return Manifold.batch_boolean(parts, OpType.Add)


def trim(solid, tools):
    return Manifold.batch_boolean([solid, *tools], OpType.Subtract)


def rect(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rounded_section(width, height, radius, cx, cz):
    return (
        CrossSection.square((width - 2 * radius, height - 2 * radius), True)
        .offset(radius, JoinType.Round, circular_segments=CIRCULAR_SEGMENTS)
        .translate((cx, cz))
    )


def xz_profile(inset=0.0):
    return rounded_section(
        WIDTH - 2 * inset, HEIGHT - 2 * inset,
        RADIUS - inset, WIDTH / 2, HEIGHT / 2,
    )


def along_y(section, front, rear):
    return section.extrude(rear - front).rotate((90, 0, 0)).translate((0, rear, 0))


def along_x(section, left, right):
    return (
        section.extrude(right - left)
        .transform(((0, 0, 1, left), (1, 0, 0, 0), (0, 1, 0, 0)))
    )


def cylinder_y(x, z, front, rear, radius, rear_radius=None):
    r_end = radius if rear_radius is None else rear_radius
    return (
        Manifold.cylinder(rear - front, radius, r_end, 48)
        .rotate((-90, 0, 0))
        .translate((x, front, z))
    )


def cylinder_x(y, z, left, right, radius, right_radius=None):
    r_end = radius if right_radius is None else right_radius
    return (
        Manifold.cylinder(right - left, radius, r_end, 48)
        .rotate((0, 90, 0))
        .translate((left, y, z))
    )


def cylinder_z(x, y, bottom, top, radius):
    return Manifold.cylinder(top - bottom, radius, circular_segments=48).translate((x, y, bottom))


def port_profile(width, height, radius):
    return rounded_section(width, height, radius, PORT_Y, PORT_Z)


def side_bands():
    """Keep each flash on both side walls, away from both cover seams."""
    surround = along_y(xz_profile(-0.60) - xz_profile(0.16), 3.20, 44.0)
    trimmers = [
        rect(left, right, 3.19, 44.01, z - 0.60, z + 0.60)
        for left, right in ((-0.7, 2.65), (WIDTH - 2.65, WIDTH + 0.7))
        for z in (5.0, 9.0)
    ]
    return [surround ^ trimmer for trimmer in trimmers]


def sleeve():
    wall = along_y(xz_profile() - xz_profile(WALL), FRONT, BACK)
    outer = along_y(xz_profile(), FRONT, BACK)
    solid_parts = [wall, *side_bands()]
    holes = []
    for x in FRONT_FASTENER_X:
        for z in FRONT_FASTENER_Z:
            solid_parts.append(cylinder_y(x, z, FRONT, 7.2, 2.35) ^ outer)
            holes.append(cylinder_y(x, z, FRONT - VOID_MARGIN, 7.2 + VOID_MARGIN, 1.175))
    for x in REAR_FASTENER_X:
        for z in REAR_FASTENER_Z:
            solid_parts.append(cylinder_y(x, z, 42.6, BACK, 2.35) ^ outer)
            holes.append(cylinder_y(x, z, 44.8, BACK + VOID_MARGIN, 0.83))

    # Two thin ledges let the four slotted mounts move +/-2 in y.
    for x in MOUNT_X:
        solid_parts.extend((
            rect(x - 5.5, x + 5.5, 15.3, 37.4, 2.36, BOSS_LAND_Z),
            rect(x - 5.5, x + 5.5, 15.3, 37.4, HEIGHT - BOSS_LAND_Z, 61.64),
        ))
        holes.extend((
            cylinder_z(x, RAIL_SCREW_Y, 0.48, BOSS_LAND_Z + VOID_MARGIN, 0.83),
            cylinder_z(x, RAIL_SCREW_Y, HEIGHT - BOSS_LAND_Z - VOID_MARGIN, HEIGHT - 0.48, 0.83),
        ))

    # Outside face seats flush in the left recess. The small screw bosses
    # back the faceplate flange without blocking the connector opening.
    for z in PORT_TAB_Z:
        solid_parts.append(cylinder_x(PORT_Y, z, 1.7, 5.45, 2.50))
        holes.append(cylinder_x(PORT_Y, z, 0.94, 5.15, 0.83))
    holes.extend((
        along_x(port_profile(28.00, 38.90, 3.4), -VOID_MARGIN, 1.00),
        along_x(port_profile(24.20, 28.40, 4.0), 0.92, 5.52),
    ))

    for x, y in ROOF_MOUNTS:
        solid_parts.append(cylinder_z(x, y, 60.0, 61.65, 2.35))
        holes.append(cylinder_z(x, y, 60 - VOID_MARGIN, HEIGHT + VOID_MARGIN, 0.83))
    return trim(join(solid_parts), holes)


def rear_cover():
    plate = along_y(xz_profile(), BACK, DEPTH)
    # Two interrupted alignment tabs avoid the side fastener bosses.
    tabs = [
        rect(15.0, WIDTH - 15.0, 48.25, BACK + 0.15, z, z + 1.1)
        for z in (WALL + 0.30, HEIGHT - WALL - 1.4)
    ]
    holes = [
        screw
        for x in REAR_FASTENER_X for z in REAR_FASTENER_Z
        for screw in (
            cylinder_y(x, z, BACK - VOID_MARGIN, DEPTH + VOID_MARGIN, 1.15),
            cylinder_y(x, z, 50.75, DEPTH + VOID_MARGIN, 1.15, 2.14),
        )
    ]
    return trim(join([plate, *tabs]), holes)


def usb_plate(opening=None):
    flange = along_x(port_profile(27.58, 38.48, 3.18), 0.03, 1.00)
    tongue = along_x(port_profile(23.80, 28.00, 3.76), 0.94, 2.45)
    holes = [
        cutter
        for z in PORT_TAB_Z
        for cutter in (
            cylinder_x(PORT_Y, z, -VOID_MARGIN, 1.06, 1.12),
            cylinder_x(PORT_Y, z, -VOID_MARGIN, 0.92, 2.04, 1.10),
        )
    ]
    if opening is not None:
        holes.append(along_x(port_profile(*opening), -VOID_MARGIN, 2.51))
    return trim(join([flange, tongue]), holes)


def saddle(x, floor):
    """Slide the groove along y and shim it around bare PCB edges."""
    base = rect(x - 5.0, x + 5.0, 17.4, 35.6, BOSS_LAND_Z, floor)
    lips = [
        rect(x - 5.0, x + 5.0, start, end, floor - 0.14, floor + 1.15)
        for start, end in ((21.65, BOARD_Y - 1.18), (BOARD_Y + 1.18, 26.35))
    ]
    bolt_r = 1.15
    near, far = RAIL_SCREW_Y - 2.0, RAIL_SCREW_Y + 2.0
    z0, z1 = BOSS_LAND_Z - VOID_MARGIN, floor + VOID_MARGIN
    slot = join([
        cylinder_z(x, near, z0, z1, bolt_r),
        cylinder_z(x, far, z0, z1, bolt_r),
        rect(x - bolt_r, x + bolt_r, near, far, z0, z1),
    ])
    return join([base, *lips]) - slot


def solids():
    parts = {
        "Cabinet-Sleeve": sleeve(),
        "Rear-Cover": rear_cover(),
        "USB-Plate-12x6": usb_plate((12.0, 6.0, 1.8)),
        "USB-Plate-Direct-Access": usb_plate((19.5, 25.6, 3.4)),
        "USB-Plate-Blank": usb_plate(),
    }
    for label, floor in (("", 5.45), ("-50p7", 6.65), ("-55p5", 4.25)):
        for x, side in zip(MOUNT_X, ("Left", "Right")):
            lower = saddle(x, floor)
            parts[f"PCB-Lower-Saddle-{side}{label}"] = lower
            parts[f"PCB-Upper-Keeper-{side}{label}"] = lower.mirror((0, 0, 1)).translate((0, 0, HEIGHT))
    return parts


def save_stl(part, output):
    if part.status() != Error.NoError or part.volume() <= 0 or len(part.decompose()) != 1:
        raise ValueError(f"Expected one closed, valid solid for {output}")
    part_mesh = part.to_mesh()
    vertices = part_mesh.vert_properties[:, :3]
    triangles = part_mesh.tri_verts
    with output.open("wb") as stream:
        stream.write(b"Picture Tube - assembly millimetres".ljust(80, bytes([0])))
        stream.write(pack("<I", len(triangles)))
        for triangle in triangles:
            a, b, c = vertices[triangle].astype(float)
            normal = np.cross(b - a, c - a)
            length = sqrt(float(np.dot(normal, normal)))
            if not length:
                raise ValueError(f"Degenerate triangle in {output}")
            stream.write(pack("<12fH", *(normal / length), *a, *b, *c, 0))


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    parts = solids()
    for name, solid in parts.items():
        save_stl(solid, directory / f"{name}.stl")
        bounds = ", ".join(f"{v:.2f}" for v in solid.bounding_box())
        print(f"{name}: {solid.num_tri()} triangles, [{bounds}]")
    validate_fit(parts)


def validate_fit(parts):
    shell = parts["Cabinet-Sleeve"]
    other_parts = [part for name, part in parts.items() if name != "Cabinet-Sleeve"]
    for part in other_parts:
        if (shell ^ part).volume() > 0.01:
            raise ValueError("A fitting penetrates the assembled sleeve")
    for x in FRONT_FASTENER_X:
        for z in FRONT_FASTENER_Z:
            driver = cylinder_y(x, z, 7.21, DEPTH, 2.0)
            if (shell ^ driver).volume() > 0.01:
                raise ValueError("Sleeve obstructs rear access to a fascia screw")
    # The trial electronics envelope excludes the removable knob, cable bend
    # and direct mounting interfaces. USB connector fit is still conditional.
    stack_bulk = rect(7.0, 111.0, 5.1, 41.1, 5.5, 58.5)
    if (shell ^ stack_bulk).volume() > 0.01:
        raise ValueError("Sleeve obstructs the planned electronics envelope")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).resolve().parents[1] / "STL")
    generate(parser.parse_args().directory)
