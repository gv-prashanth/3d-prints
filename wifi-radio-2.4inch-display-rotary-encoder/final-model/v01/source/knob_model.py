"""Generate the final Picture Tube knob and interchangeable shaft hubs.

Run with Python 3.10+. Units are millimetres. Print each piece as exported,
with the cap cavity and the hub's shaft opening facing up. The 6 mm shaft
profiles are documented assumptions. Measure and change the parameters for a
different shaft. The blank hub is solid and intended for fit/reference.

For assembly layout, the knob's rear plane opens toward the encoder. Leave
2.3 mm provisionally from that plane to the nearest fixed collar/fascia plane.
Actual rest gap must cover measured click travel, manufacturing allowance and
at least 0.5 mm residual clearance at full press. Shaft-to-bottom clearance is
separate. The cap and the stocked knob fit can be checked independently.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import cos, pi, sin
from pathlib import Path
from struct import pack
from typing import Callable

CAP_DIAMETER = 18.0
CAP_HEIGHT = 10.4
HUB_DIAMETER = 12.0
HUB_KEY_X = 5.0
HUB_RADIAL_SEAT_CLEARANCE = 0.15
HUB_RIB_HEIGHT = 0.22
HUB_FLANGE_DIAMETER = 14.0
HUB_FLANGE_CLEARANCE = 0.30
HUB_LENGTH = 8.0
HUB_FLANGE_THICKNESS = 0.95
HUB_SHOULDER_TAPER = 2.0
HUB_SOCKET_DEPTH = 7.15
SHAFT_DIAMETER_TRIAL = 6.0
SHAFT_D_ACROSS_FLAT_TRIAL = 4.5
SHAFT_ALLOWANCE = 0.20
ROUND_BORE_RIB_HEIGHT = 0.15

# In assembled local coordinates the cap face is at z=0, the back at 10.4,
# and the hub starts at 2.4 so its shaft opening is flush with the cap back.
HUB_INSTALL_OFFSET = CAP_HEIGHT - HUB_LENGTH
RECOMMENDED_REST_GAP = 2.3
MINIMUM_PRESSED_GAP = 0.5

SEGMENTS = 240
Profile = Callable[[float], float]
Section = tuple[Profile, float]
Point = tuple[float, float, float]
Face = tuple[int, int, int]


def round_profile(diameter: float) -> Profile:
    return lambda angle: diameter / 2


def peak(angle: float, centre: float, half_width: float) -> float:
    """A smooth local feature restricted to an angular sector."""
    distance = abs((angle - centre + pi) % (2 * pi) - pi)
    if distance >= half_width:
        return 0.0
    return (1 + cos(pi * distance / half_width)) / 2


def marked(profile: Profile, count: int, *, depth: float = 0.85) -> Profile:
    """One, two or three edge scallops mark the coupon size."""
    centres = [
        pi / 2 + (i - (count - 1) / 2) * 0.17 for i in range(count)
    ]
    return lambda angle: profile(angle) - depth * sum(
        peak(angle, centre, 0.070) for centre in centres
    )


def keyed_profile(radius: float, flat_x: float, ribs: float = 0.0) -> Profile:
    """Positive-X flat keys the hub to the cap. Ribs grip the opposite wall."""
    def profile(angle: float) -> float:
        bump = ribs * max(
            peak(angle, 0.68 * pi, 0.14),
            peak(angle, pi, 0.14),
            peak(angle, 1.32 * pi, 0.14),
        )
        x_direction = cos(angle)
        radial = radius + bump
        return min(radial, flat_x / x_direction) if x_direction > 0 else radial

    return profile


def subtract(a: Point, b: Point) -> Point:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a: Point, b: Point) -> Point:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a: Point, b: Point) -> float:
    return sum(x * y for x, y in zip(a, b))


@dataclass
class Mesh:
    points: list[Point]
    faces: list[Face]

    def validate(self) -> None:
        if len(self.points) != len(set(self.points)):
            raise ValueError("Mesh has unwelded coincident vertices")
        counts = Counter()
        neighbors = defaultdict(set)
        six_volume = 0.0
        for a, b, c in self.faces:
            v1, v2, v3 = self.points[a], self.points[b], self.points[c]
            normal = cross(subtract(v2, v1), subtract(v3, v1))
            if dot(normal, normal) < 1e-16:
                raise ValueError("Mesh has a zero-area face")
            six_volume += dot(v1, cross(v2, v3))
            for first, second in ((a, b), (b, c), (c, a)):
                counts[first, second] += 1
                neighbors[first].add(second)
                neighbors[second].add(first)
        if any(count != 1 or counts[b, a] != 1 for (a, b), count in counts.items()):
            raise ValueError("Mesh is not a closed, consistently oriented shell")
        if six_volume <= 0:
            raise ValueError("Mesh has nonpositive signed volume")
        seen, pending = set(), [0]
        while pending:
            vertex = pending.pop()
            if vertex not in seen:
                seen.add(vertex)
                pending.extend(neighbors[vertex] - seen)
        if len(seen) != len(self.points):
            raise ValueError("A knob part contains disconnected solids")

    def write_stl(self, path: Path) -> None:
        self.validate()
        header = b"Picture Tube knob - millimetres".ljust(80, b"\0")
        with path.open("wb") as stream:
            stream.write(header)
            stream.write(pack("<I", len(self.faces)))
            for face in self.faces:
                a, b, c = [self.points[index] for index in face]
                normal = cross(subtract(b, a), subtract(c, a))
                length = dot(normal, normal) ** 0.5
                stream.write(pack("<12fH", *(n / length for n in normal), *a, *b, *c, 0))


def loft(sections: list[Section], *, through: bool) -> Mesh:
    """Trace outside up, across the rim, then down the inner wall.

    Each loop is counterclockwise from above. A closed trace makes a ring.
    Flat fans close the front face and the floor of a blind recess.
    """
    angles = [2 * pi * k / SEGMENTS for k in range(SEGMENTS)]
    points = []
    for profile, z in sections:
        for angle in angles:
            distance = profile(angle)
            points.append((round(distance * cos(angle), 7),
                           round(distance * sin(angle), 7), round(z, 7)))
    faces = []
    for ring in range(len(sections) if through else len(sections) - 1):
        start = ring * SEGMENTS
        next_start = ((ring + 1) % len(sections)) * SEGMENTS
        for j in range(SEGMENTS):
            k = (j + 1) % SEGMENTS
            faces.append((start + j, start + k, next_start + k))
            faces.append((start + j, next_start + k, next_start + j))
    if not through:
        bottom = len(points)
        points.extend([(0.0, 0.0, sections[0][1]), (0.0, 0.0, sections[-1][1])])
        last = (len(sections) - 1) * SEGMENTS
        for j in range(SEGMENTS):
            k = (j + 1) % SEGMENTS
            faces.append((bottom, k, j))
            faces.append((bottom + 1, last + j, last + k))
    return Mesh(points, faces)


def knob_cap() -> Mesh:
    radius = CAP_DIAMETER / 2

    def rim(angle: float) -> float:
        return radius - 0.48 * peak(angle, pi / 2, 0.09)

    def grip(angle: float) -> float:
        return rim(angle) - 0.15 * (1 - cos(30 * angle))

    def hub_relief(angle: float) -> float:
        radius = (HUB_FLANGE_DIAMETER + HUB_FLANGE_CLEARANCE) / 2
        return radius + 0.55 * max(peak(angle, pi / 2, 0.15), peak(angle, -pi / 2, 0.15))

    hub_seat = keyed_profile(HUB_DIAMETER / 2 + HUB_RADIAL_SEAT_CLEARANCE,
                             HUB_KEY_X + HUB_RADIAL_SEAT_CLEARANCE)
    shelf = CAP_HEIGHT - 1.0
    depth = HUB_LENGTH - HUB_FLANGE_THICKNESS + 0.20
    return loft([(lambda a: rim(a) - 0.35, 0), (rim, 0.45), (rim, 0.85),
                 (grip, 1.45), (grip, CAP_HEIGHT - 0.4), (rim, CAP_HEIGHT),
                 (hub_relief, CAP_HEIGHT), (hub_relief, shelf),
                 (hub_seat, shelf - HUB_SHOULDER_TAPER), (hub_seat, shelf - depth)], through=False)


def shaft_socket(shape: str, shaft: float, across_flat: float, allowance: float,
                 round_rib: float) -> Mesh:
    main = keyed_profile(HUB_DIAMETER / 2, HUB_KEY_X)
    entry = keyed_profile(HUB_DIAMETER / 2 - 0.22, HUB_KEY_X - 0.22)
    external_rib = keyed_profile(HUB_DIAMETER / 2, HUB_KEY_X, HUB_RIB_HEIGHT)
    mark_count = {"blank": 0, "D": 1, "round": 2}[shape]
    if shape == "round" and shaft == 7:
        mark_count = 3
    flange = marked(round_profile(HUB_FLANGE_DIAMETER), mark_count, depth=0.45)
    shoulder = HUB_LENGTH - HUB_FLANGE_THICKNESS
    taper_start = shoulder - HUB_SHOULDER_TAPER
    sections = [(entry, 0), (main, 0.45), (main, taper_start - 1.5),
                (external_rib, taper_start - 1.10), (external_rib, taper_start - 0.45),
                (main, taper_start), (flange, shoulder), (flange, HUB_LENGTH)]
    if shape == "blank":
        return loft(sections, through=False)
    radius = (shaft + allowance) / 2
    flat_x = across_flat + allowance - radius

    def bore(extra: float, grip: bool = False) -> Profile:
        if shape == "D":
            return keyed_profile(radius + extra, flat_x + extra)
        # A smooth clearance bore alone does not transmit torque. Small ribs
        # provide localized grip while leaving clearance elsewhere.
        return lambda angle: radius + extra - (round_rib if grip else 0) * max(
            peak(angle, pi / 3, 0.22),
            peak(angle, pi, 0.22),
            peak(angle, 5 * pi / 3, 0.22),
        )

    sections.extend([(bore(0.18), HUB_LENGTH), (bore(0, True), HUB_LENGTH - 0.48),
                     (bore(0, True), HUB_LENGTH - HUB_SOCKET_DEPTH)])
    return loft(sections, through=False)


def export_parts(output: Path, shaft: float = SHAFT_DIAMETER_TRIAL,
                 across_flat: float = SHAFT_D_ACROSS_FLAT_TRIAL,
                 allowance: float = SHAFT_ALLOWANCE,
                 round_rib: float = ROUND_BORE_RIB_HEIGHT) -> None:
    if not 0 < shaft <= 8 or not shaft / 2 < across_flat < shaft:
        raise ValueError("Use a positive shaft up to 8 mm and a D across-flat above half the shaft diameter")
    if not 0 <= allowance <= 0.5 or not 0 <= round_rib <= 0.3:
        raise ValueError("Use an allowance from 0 to 0.5 mm and a round rib from 0 to 0.3 mm")
    output.mkdir(parents=True, exist_ok=True)
    parts = {"Knob-Fluted-18mm.stl": knob_cap()}
    for shape, label in (("D", "D"), ("round", "Round"), ("blank", "Blank")):
        identification = f"-{shaft:g}mm" if shape != "blank" else ""
        parts[f"Knob-Socket-{label}{identification}.stl"] = shaft_socket(
            shape, shaft, across_flat, allowance, round_rib)
    if shaft == SHAFT_DIAMETER_TRIAL:
        parts["Knob-Socket-Round-7mm.stl"] = shaft_socket(
            "round", 7.0, across_flat, allowance, round_rib)
    for name, part in parts.items():
        part.write_stl(output / name)
        print(f"{name}: {len(part.faces)} validated triangles")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / "STL")
    parser.add_argument("--shaft", type=float, default=SHAFT_DIAMETER_TRIAL)
    parser.add_argument("--across-flat", type=float, default=SHAFT_D_ACROSS_FLAT_TRIAL)
    parser.add_argument("--allowance", type=float, default=SHAFT_ALLOWANCE)
    parser.add_argument("--round-rib", type=float, default=ROUND_BORE_RIB_HEIGHT)
    args = parser.parse_args()
    export_parts(args.output, args.shaft, args.across_flat, args.allowance, args.round_rib)
