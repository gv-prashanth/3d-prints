"""Pack STL layouts into an unsliced, single-material A1 mini Bambu Studio project.

Layout JSON holds title and plates. Each plate has a name and a parts list.
A part has a path relative to the layout, optional name and a local 3MF
row-vector transform: nine rotation entries followed by X, Y, Z in mm.
"""
from argparse import ArgumentParser
from json import dumps, loads
from math import isfinite, isqrt
from pathlib import Path
from struct import unpack_from
from xml.etree.ElementTree import Element, SubElement, tostring
from zipfile import ZIP_DEFLATED, ZipFile

BED_SIZE = 180
PLATE_STRIDE = 216
PLACEMENT_TOLERANCE = 0.05
IDENTITY_4X4 = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"


def stl_mesh(path):
    """Read a stored binary or text mesh and weld equal coordinates."""
    data = path.read_bytes()
    count = unpack_from("<I", data, 80)[0] if len(data) >= 84 else 0
    if count and len(data) == 84 + count * 50:
        points = []
        for face in range(count):
            offset = 84 + face * 50 + 12
            points.extend(unpack_from("<3f", data, offset + 12 * j) for j in range(3))
    else:
        points = [
            tuple(map(float, line.split()[1:]))
            for line in data.decode("ascii").splitlines()
            if line.strip().startswith("vertex ")
        ]
    if not points or len(points) % 3:
        raise ValueError(f"Empty or invalid STL: {path}")
    lookup = {}
    indices = []
    for point in points:
        if len(point) != 3 or not all(map(isfinite, point)):
            raise ValueError(f"Invalid vertex: {path}")
        indices.append(lookup.setdefault(point, len(lookup)))
    faces = list(zip(indices[::3], indices[1::3], indices[2::3]))
    if any(len(set(face)) != 3 for face in faces):
        raise ValueError(f"Degenerate face: {path}")
    return list(lookup), faces


def local_pose(config):
    pose = [float(value) for value in config["transform"]]
    if len(pose) != 12 or not all(map(isfinite, pose)):
        raise ValueError("A 3MF transform requires 12 finite numbers")
    rows = [pose[i:i + 3] for i in (0, 3, 6)]
    for i, first in enumerate(rows):
        for j, second in enumerate(rows):
            expected = 1 if i == j else 0
            if abs(sum(a * b for a, b in zip(first, second)) - expected) > 1e-5:
                raise ValueError("Transforms must be rotation and translation in mm")
    a, b, c, d, e, f, g, h, i = pose[:9]
    determinant = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    if determinant < 0:
        raise ValueError("Use proper rotations for mesh placements")
    return pose


def check_bounds(vertices, pose, name):
    for axis in range(3):
        positions = [sum(v[i] * pose[3 * i + axis] for i in range(3)) + pose[9 + axis]
                     for v in vertices]
        low, high = min(positions), max(positions)
        if low < -PLACEMENT_TOLERANCE or high > BED_SIZE + PLACEMENT_TOLERANCE:
            raise ValueError(f"{name} axis {axis + 1} is outside the A1 mini volume: {low:.3f} to {high:.3f}")
        if axis == 2 and low > PLACEMENT_TOLERANCE:
            raise ValueError(f"{name} starts {low:.3f} mm above the build plate")


def setting_bytes(settings_path):
    settings = loads(settings_path.read_bytes())
    if settings.get("printer_model") != "Bambu Lab A1 mini":
        raise ValueError("Supply the full stock Bambu Lab A1 mini process and machine settings")
    if len(settings.get("filament_settings_id", [])) != 1:
        raise ValueError("Supply a single stock PLA Matte filament profile")
    settings["filament_colour"] = ["#FFFFFF"]
    settings["enable_support"] = "0"
    return dumps(settings, ensure_ascii=False, indent=2).encode()


def metadata(parent, values):
    for key, value in values.items():
        SubElement(parent, "metadata", key=key, value=str(value))


def write_mesh(resources, ident, name, vertices, faces):
    obj = SubElement(resources, "object", id=ident, type="model", name=name)
    mesh = SubElement(obj, "mesh")
    mesh_vertices = SubElement(mesh, "vertices")
    mesh_triangles = SubElement(mesh, "triangles")
    for x, y, z in vertices:
        SubElement(mesh_vertices, "vertex", x=f"{x:.9g}", y=f"{y:.9g}", z=f"{z:.9g}")
    for a, b, c in faces:
        SubElement(mesh_triangles, "triangle", v1=str(a), v2=str(b), v3=str(c))


def add_object_config(config, ident, name, faces, supports):
    obj = SubElement(config, "object", id=ident)
    values = {"name": name, "extruder": 1}
    if supports:
        values["enable_support"] = "1"
    metadata(obj, values)
    part = SubElement(obj, "part", id=ident, subtype="normal_part")
    metadata(part, {"name": name, "matrix": IDENTITY_4X4})
    SubElement(part, "mesh_stat", face_count=str(len(faces)), edges_fixed="0",
               degenerate_facets="0", facets_removed="0", facets_reversed="0", backwards_edges="0")


def package_layout(layout_path, settings_path, output):
    layout = loads(layout_path.read_bytes())
    plates = layout["plates"]
    if not plates or any(not plate["parts"] for plate in plates):
        raise ValueError("Provide at least one plate and one part on each plate")
    settings = setting_bytes(settings_path)
    columns = isqrt(len(plates) - 1) + 1

    types = Element("Types", xmlns="http://schemas.openxmlformats.org/package/2006/content-types")
    for extension, content_type in (
        ("rels", "application/vnd.openxmlformats-package.relationships+xml"),
        ("model", "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"),
        ("config", "application/octet-stream"),
    ):
        SubElement(types, "Default", Extension=extension, ContentType=content_type)
    rels = Element("Relationships", xmlns="http://schemas.openxmlformats.org/package/2006/relationships")
    SubElement(rels, "Relationship", Target="/3D/3dmodel.model", Id="rel-1",
               Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel")
    model = Element("model", unit="millimeter",
                    xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02")
    for key, value in (("Application", "BambuStudio-02.09.02.65"),
                       ("BambuStudio:3mfVersion", "1"), ("Title", layout["title"])):
        SubElement(model, "metadata", name=key).text = value
    resources = SubElement(model, "resources")
    build = SubElement(model, "build")
    config = Element("config")
    plate_configs = []
    object_count = 0
    mesh_cache = {}

    for plate_index, plate in enumerate(plates):
        grid_row, grid_col = divmod(plate_index, columns)
        plate_config = Element("plate")
        metadata(plate_config, {"plater_id": plate_index + 1, "plater_name": plate["name"], "locked": "false"})
        plate_configs.append(plate_config)
        for part in plate["parts"]:
            path = (layout_path.parent / part["path"]).resolve()
            name = part.get("name", path.stem)
            if path not in mesh_cache:
                mesh_cache[path] = stl_mesh(path)
            vertices, faces = mesh_cache[path]
            pose = local_pose(part)
            check_bounds(vertices, pose, name)
            pose[9] += grid_col * PLATE_STRIDE
            pose[10] -= grid_row * PLATE_STRIDE
            object_count += 1
            ident = str(object_count)
            write_mesh(resources, ident, name, vertices, faces)
            SubElement(build, "item", objectid=ident,
                       transform=" ".join(f"{entry:.9g}" for entry in pose))
            add_object_config(config, ident, name, faces, part.get("supports", False))
            instance = SubElement(plate_config, "model_instance")
            metadata(instance, {"object_id": ident, "instance_id": 0, "identify_id": ident})

    config.extend(plate_configs)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, tree in (
            ("[Content_Types].xml", types),
            ("_rels/.rels", rels),
            ("3D/3dmodel.model", model),
            ("Metadata/model_settings.config", config),
        ):
            archive.writestr(name, tostring(tree, encoding="utf-8", xml_declaration=True))
        archive.writestr("Metadata/project_settings.config", settings)
    print(f"{output.name}: {len(plates)} plates, {object_count} objects")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    parser.add_argument("--settings", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    package_layout(args.layout, args.settings, args.output)
