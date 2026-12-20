"""Pack Fog Harbour's four Blender GLBs for both WebGPU and WebGL 2.

Run with Python 3.10+ and NumPy. Paths are relative to this file. The .bin
files are deterministic gzip streams. FH02 transposes byte deltas in small
blocks. After decoding, all 24-byte vertices precede uint32 triangle indices. Section.first counts indices, not
bytes. Transforms and bounds remain in the right-handed glTF frame.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "godot" / "assets" / "models"
OUTPUT = ROOT / "web" / "assets"
VERTEX = np.dtype([
    ("position", "<f4", 3),
    ("normal", "i1", 4),
    ("color", "u1", 4),
    ("uv", "<f2", 2),
])
INDEX = np.dtype("<u4")
COMPONENT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
CELL = 14.0
MIN_FACES = 1_800


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class GLB:
    """Read the uncompressed meshes and typed accessors written by Blender."""

    def __init__(self, path):
        self.name = path.stem
        with path.open("rb") as stream:
            magic, version, total = struct.unpack("<4sII", stream.read(12))
            require(magic == b"glTF" and version == 2 and total == path.stat().st_size, path)
            length, tag = struct.unpack("<I4s", stream.read(8))
            require(tag == b"JSON", "Missing glTF JSON")
            self.doc = doc = json.loads(stream.read(length))
            length, tag = struct.unpack("<I4s", stream.read(8))
            require(tag == b"BIN\0" and length + stream.tell() == total, "Missing binary chunk")
            self.raw = stream.read(length)
        require(len(doc["buffers"]) == 1 and 0 <= length - doc["buffers"][0]["byteLength"] <= 3,
                "Unexpected external buffer or invalid padding")
        require(not doc.get("skins") and not doc.get("animations"),
                "Only rigid, node-animated characters are supported")
        self.materials = [material["name"] for material in doc.get("materials", [])]
        require(all(isinstance(m, str) and m for m in self.materials), "Missing material name")

    def read(self, i):
        acc = self.doc["accessors"][i]
        require("sparse" not in acc, "Sparse accessors require expansion")
        view = self.doc["bufferViews"][acc["bufferView"]]
        size, width = acc["count"], WIDTH[acc["type"]]
        dtype = np.dtype(COMPONENT[acc["componentType"]])
        stride = view.get("byteStride", width * dtype.itemsize)
        offset = acc.get("byteOffset", 0)
        first = view.get("byteOffset", 0)
        last = offset + (size - 1) * stride + width * dtype.itemsize
        require(size > 0 and stride >= dtype.itemsize * width and stride % dtype.itemsize == 0
                and first >= 0 and offset >= 0 and view["buffer"] == 0
                and last <= view["byteLength"] and first + last <= len(self.raw),
                f"Bad offsets or stride for accessor {i}")
        a = np.ndarray((size, width), dtype, self.raw, first + offset, (stride, dtype.itemsize))
        if acc.get("normalized"):
            a = np.maximum(-1.0, a.astype(np.float32) / np.iinfo(dtype).max)
        return a

    def nodes(self):
        doc = self.doc
        nodes = doc["nodes"]
        parents = set()
        output = []
        for i, node in enumerate(nodes):
            require(not any(k in node for k in ("matrix", "skin", "weights")),
                    f"Expected a TRS node, found unsupported data at {i}")
            out = {"name": node.get("name", f"node_{i}")}
            if "mesh" in node:
                require(0 <= node["mesh"] < len(doc["meshes"]), f"Bad mesh on {out['name']}")
                out["mesh"] = node["mesh"]
            if "children" in node:
                for child in node["children"]:
                    require(0 <= child < len(nodes) and child != i and child not in parents,
                            f"Invalid child on {out['name']}")
                    parents.add(child)
                out["children"] = node["children"]
            for tag, n in (("translation", 3), ("rotation", 4), ("scale", 3)):
                if tag not in node:
                    continue
                values = np.asarray(node[tag], np.float64)
                require(values.shape == (n,) and np.isfinite(values).all(), f"Invalid {tag} at {i}")
                if tag == "rotation":
                    require(abs(np.linalg.norm(values) - 1.0) < 1e-5, f"Non-unit quaternion at {i}")
                out[tag] = node[tag]
            output.append(out)
        roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
        require(set(roots) == set(range(len(nodes))) - parents, "Scene roots do not match node tree")
        todo = roots.copy()
        seen = set()
        while todo:
            idx = todo.pop()
            require(idx not in seen, f"Cycle or duplicate scene node {idx}")
            seen.add(idx)
            todo.extend(output[idx].get("children", []))
        require(len(seen) == len(nodes), "Unreachable nodes")
        return output


def pack_primitive(glb, primitive, mat_id):
    require(primitive.get("mode", 4) == 4 and not primitive.get("targets"),
            "Expected triangle lists without morph targets")
    attrs = primitive["attributes"]
    pos = glb.read(attrs["POSITION"])
    normals = glb.read(attrs["NORMAL"])
    n = len(pos)
    require(pos.shape == normals.shape == (n, 3) and np.isfinite(pos).all(), "Invalid vertex data")
    require(np.all(np.abs(np.linalg.norm(normals, axis=1) - 1.) <= .002), "Invalid normal")
    vertices = np.zeros(n, dtype=VERTEX)
    vertices["position"] = pos
    vertices["normal"][:, :3] = np.rint(normals.clip(-1., 1.) * 127.)
    if "COLOR_0" in attrs:
        colors = glb.read(attrs["COLOR_0"])[:, :3]
        require(colors.shape == (n, 3) and np.isfinite(colors).all(), "Invalid vertex colors")
        rgb = colors.clip(0., 1.)
        srgb = np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - .055)
        vertices["color"][:, :3] = np.rint(255 * srgb)
    else:
        vertices["color"][:, :3] = 255
    vertices["color"][:, 3] = mat_id
    if "TEXCOORD_0" in attrs:
        uv = glb.read(attrs["TEXCOORD_0"])
        require(uv.shape == (n, 2) and np.all(np.abs(uv) <= np.finfo(np.float16).max),
                "Invalid or out-of-range UV")
        vertices["uv"] = uv
    indices = (glb.read(primitive["indices"]).ravel()
               if "indices" in primitive else np.arange(n, dtype=INDEX))
    require(indices.dtype.kind == "u" and len(indices) % 3 == 0 and indices.max() < n,
            f"Invalid source indices for material {mat_id}")
    triangles = indices.astype(INDEX).reshape(-1, 3)
    # Test the exact area of the glTF positions in double precision. No
    # length threshold, as tiny valid triangles include nails and lettering.
    a, b, c = pos[triangles].astype(np.float64).transpose(1, 0, 2)
    valid = np.any(np.cross(b - a, c - a) != 0., axis=1)
    return vertices, triangles[valid], int(np.count_nonzero(~valid))



def hilbert(x, z, step):
    """Distance on a Hilbert curve, so neighbouring cells tend to draw together."""
    distance = 0
    while step:
        right = int(bool(x & step))
        top = int(bool(z & step))
        distance += step * step * ((3 * right) ^ top)
        if not top:
            if right:
                x, z = step - 1 - x, step - 1 - z
            x, z = z, x
        step //= 2
    return distance


def batches(positions, triangles, city):
    if not city or len(triangles) < MIN_FACES or max(np.ptp(positions, axis=0)[[0, 2]]) <= 18:
        yield triangles
        return
    # Centre the 14 m grid on the mesh pivot. A triangle always belongs to
    # the cell containing its centroid. No cuts, duplicate vertices or seams.
    xz = positions[triangles][:, :, ::2]
    cells = np.floor(xz.mean(axis=1, dtype=np.float64) / CELL + .5).astype(np.int32)
    broad = (np.ptp(xz, axis=1) > CELL * 2).any(axis=1)
    order = np.lexsort((cells[:, 0], cells[:, 1], broad))
    new_cell = np.any(np.diff(cells[order], axis=0) != 0, axis=1) | np.diff(broad[order])
    groups = {}
    for part in np.split(order, np.flatnonzero(new_cell) + 1):
        x, z = cells[part[0]]
        if broad[part[0]]:
            # Long striping or floor faces need to remain independent of
            # dense props since otherwise their large spheres hide no detail.
            key = (2, (x + 3) // 7, (z + 3) // 7)
        elif len(part) < 100:
            # Sparse cells share a 3x3 parent, but only with other sparse
            # cells belonging to this mesh, never the neighbouring block.
            key = (1, x // 3, z // 3)
        else:
            key = (0, x, z)
        groups.setdefault(key, []).append(part)
    for parts in groups.values():
        # Recover the original material-major order within each section.
        yield triangles[np.sort(np.concatenate(parts))]


def sorted_batches(positions, triangles, city):
    bounded = []
    for batch in batches(positions, triangles, city):
        center, radius = sphere(positions[batch.ravel()])
        bounded.append((batch, center, radius))
    if len(bounded) < 2:
        return bounded
    # Quantise only the spatial sort keys. The stored bounds retain their
    # full precision. Each mesh occupies a contiguous range in the index buffer.
    x0 = min(center[0] for _, center, _ in bounded)
    z0 = min(center[2] for _, center, _ in bounded)
    cells = [(int((center[0]-x0)/3.), int((center[2]-z0)/3.)) for _, center, _ in bounded]
    step = 1 << max(0, max(max(pair) for pair in cells).bit_length() - 1)
    keys = [hilbert(x, z, step) for x, z in cells]
    return [bounded[i] for i in sorted(range(len(keys)), key=keys.__getitem__)]


def sphere(points):
    lower, upper = points.min(axis=0), points.max(axis=0)
    center = .5 * (lower + upper)
    delta = points.astype(np.float64) - center
    radius = np.sqrt(np.einsum("ij,ij->i", delta, delta).max())
    radius = np.nextafter(np.float32(radius), np.float32(np.inf))
    return center.tolist(), float(radius)


BLOCK = 16384

def plane_gzip(raw, bundle):
    # No vertex/UV quantisation is introduced here. Reorder similar bytes and
    # store their differences so gzip can reuse neighbouring triangle patterns.
    encoded = bytearray(b"FH02" + struct.pack("<I", BLOCK))
    start = 0
    for count, stride in [(bundle["vertexCount"], 24), (bundle["indexCount"], 4)]:
        end = start + count*stride
        for base in range(start,end,BLOCK*stride):
            size = min(end-base,BLOCK*stride)
            data = np.frombuffer(raw,dtype=np.uint8,count=size,offset=base).reshape(-1,stride)
            out = data.copy()
            out[1:] -= data[:-1]
            encoded.extend(out.T.tobytes())
        start = end
    packed = gzip.compress(encoded, compresslevel=6, mtime=0)
    del encoded
    # Verify the inverse using the bytes that will actually be served.
    restored = gzip.decompress(packed)
    require(restored[:8] == b"FH02" + struct.pack("<I", BLOCK), "missing header")
    start = 0
    for count, stride in [(bundle["vertexCount"], 24), (bundle["indexCount"], 4)]:
        end = start + count*stride
        for base in range(start,end,BLOCK*stride):
            size = min(end-base,BLOCK*stride)
            data = np.frombuffer(restored,dtype=np.uint8,count=size,offset=base+8).reshape(stride,-1)
            decoded = np.cumsum(data,axis=1,dtype=np.uint8).T.tobytes()
            require(decoded == raw[base:base+size], "byte-plane round trip failed")
        start = end
    require(len(restored) == len(raw)+8, "wrong geometry length")
    return packed

def pack_bundle(glb, material_table, raw_bytes=False):
    local = [material_table.index(m) for m in glb.materials]
    vertices, indices = bytearray(), bytearray()
    meshes = []
    omitted = 0
    source_ids = Counter()
    for mesh in glb.doc["meshes"]:
        parts, faces = [], []
        offset = 0
        base = len(vertices) // VERTEX.itemsize
        # The vertex alpha channel selects the surface. The renderer does
        # not need to rebind materials between primitives of the same mesh.
        for p in sorted(mesh["primitives"], key=lambda v: local[v["material"]]):
            mat_id = local[p["material"]]
            vs, tris, removed = pack_primitive(glb, p, mat_id)
            parts.append(vs)
            faces.append(tris + np.uint32(offset))
            offset += len(vs)
            omitted += removed
            source_ids[mat_id] += len(tris)
        require(base + offset <= 2**32, "Vertex count exceeds uint32 index range")
        points = np.concatenate(parts)
        triangles = np.concatenate(faces)
        vertices.extend(points.tobytes())
        sections = []
        if len(triangles):
            for batch, center, radius in sorted_batches(points["position"], triangles, glb.name == "Harbour"):
                sections.append({
                    "first": len(indices) // INDEX.itemsize, "count": batch.size,
                    "center": center, "radius": radius,
                })
                if glb.name=='Harbour' and len(batch)>6 and not np.all(points['color'][batch[:,0],3]==material_table.index('Sea')):
                    batch,medium,coarse=aerial_lod(points,batch,material_table)
                    sections[-1].update(mid=medium,far=coarse)
                indices.extend((batch + np.uint32(base)).tobytes())
        meshes.append(sections)
    bundle = {
        "vertexCount": len(vertices) // VERTEX.itemsize,
        "indexCount": len(indices) // INDEX.itemsize,
        "meshes": meshes, "nodes": glb.nodes(),
    }
    vertices.extend(indices)
    del indices
    bundle['packing'] = 'FH02'
    bundle['decodedSha256'] = hashlib.sha256(vertices).hexdigest()
    packed = plane_gzip(vertices,bundle)
    verify(glb, bundle, vertices, source_ids, omitted, len(packed))
    if raw_bytes:return bundle,vertices
    if glb.name=='Harbour':
        split=bundle['vertexCount']*VERTEX.itemsize
        packed=encode_bundle(bundle,vertices[:split],vertices[split:],'Lock_06')
    return bundle, packed


def verify(glb, bundle, raw, source_ids, omitted, packed_size):
    n, m = bundle["vertexCount"], bundle["indexCount"]
    require(len(raw) == n*24 + m*4, "Unexpected binary length")
    verts = np.frombuffer(raw, VERTEX, count=n)
    indices = np.frombuffer(raw, INDEX, count=m, offset=n*24)
    require(indices.max() < n and m % 3 == 0, "Out-of-range or truncated global indices")
    require(np.isfinite(verts["uv"]).all() and np.isfinite(verts["position"]).all(),
            "Non-finite packed coordinates")
    require(not np.any(verts["normal"][:, 3]), "Nonzero normal padding")
    require(np.all(np.abs(np.linalg.norm(verts["normal"][:, :3].astype(np.float32), axis=1)
                          / 127.0 - 1.0) <= .009), "Invalid SNORM encoding")
    expected = 0
    sections = 0
    for mesh in bundle["meshes"]:
        for entry in mesh:
            first, count = entry["first"], entry["count"]
            require(first == expected and count > 0 and count % 3 == 0, "Invalid section indexing")
            refs = indices[first:first + count]
            pts = verts["position"][refs].astype(np.float64)
            distance = np.linalg.norm(pts - entry["center"], axis=1)
            require(distance.max() <= entry["radius"], "Section sphere does not bound all corners")
            expected += count
            sections += 1
    require(expected == m, "Incomplete index coverage")
    ids = verts["color"][:, 3][indices].reshape(-1, 3)
    require(np.all(ids == ids[:, :1]), "Mixed material IDs within a triangle")
    actual = np.bincount(ids[:, 0], minlength=len(source_ids))
    require(sum(source_ids.values()) == len(ids)
            and all(actual[k] == v for k, v in source_ids.items()), "Material counts changed")
    nodes = bundle["nodes"]
    calls = sum(len(bundle["meshes"][o["mesh"]]) for o in nodes if "mesh" in o)
    mins, maxs = [np.round(op(verts["position"], axis=0), 3) for op in (np.min, np.max)]
    print(f"{glb.name}: {len(nodes)} nodes, {len(bundle['meshes'])} meshes, "
          f"{sections} sections ({calls} before instance culling)")
    print(f"  {n:,} vertices, {m:,} indices, {m//3:,} triangles, removed {omitted:,} zero-area")
    print(f"  {len(source_ids)} materials, local bounds {mins} .. {maxs}")
    print(f"  {len(raw):,} bytes -> {packed_size:,} gzip bytes", flush=True)


def cinema_geometry(sources, materials):
    """One shared VBO for actors, opening set and rescue rig. Child indices
    remain local to their own source graph until this final relocation."""
    target = {'nodes': [], 'meshes': [], 'vertexCount': 0, 'indexCount': 0}
    vertices, indices = bytearray(), bytearray()
    for source in sources:
        bundle, raw = pack_bundle(source, materials, raw_bytes=True)
        start, first = target['vertexCount'], target['indexCount']
        mesh_head, node_head = len(target['meshes']), len(target['nodes'])
        n = bundle['vertexCount'] * VERTEX.itemsize
        vertices.extend(raw[:n])
        idx = np.frombuffer(raw, INDEX, offset=n)
        indices.extend((idx + np.uint32(start)).tobytes())
        for node in bundle['nodes']:
            if 'mesh' in node:
                node['mesh'] += mesh_head
            if 'children' in node:
                node['children'] = [i+node_head for i in node['children']]
            target['nodes'].append(node)
        for mesh in bundle['meshes']:
            for section in mesh:
                section['first'] += first
            target['meshes'].append(mesh)
        target['vertexCount'] += bundle['vertexCount']
        target['indexCount'] += len(idx)
    require(len(set(n['name'] for n in target['nodes'])) == len(target['nodes']), 'Duplicate stage joint name')
    return target, encode_bundle(target, vertices, indices, 'OpenWater')


def compact_grid(vertices, index):
    """Mobile index-only LOD reuses the original Blender sea vertices.
    Preserve the matching row on either side of the dock / open sea seam."""
    first = int(np.min(index))
    points = vertices['position'][first:int(np.max(index))+1]
    faces = []
    for ids in np.split(np.arange(len(points)), np.flatnonzero(np.diff(points[:,2]) < -1) + 1):
        section = points[ids]
        cols = np.flatnonzero(section[:,2] != section[0,2])[0]
        rows = len(ids)//cols
        grid = ids.reshape(rows,cols)
        require(np.all(section[:,0].reshape(rows,cols) == section[:cols,0][None,:]), 'Unexpected sea grid')
        step = 3 if cols > 180 else 2
        xs = np.unique(np.r_[0:cols:step,cols-1])
        zs = np.unique(np.r_[0:rows:step,rows-1])
        g = grid[zs[:,None],xs[None,:]] + first
        a,b,c,d = g[1:,:-1],g[1:,1:],g[:-1,1:],g[:-1,:-1]
        faces.append(np.stack((a,b,c,a,c,d),axis=-1).astype(INDEX).ravel())
    return np.concatenate(faces)


def encode_bundle(bundle,vertices,indices,sea_name):
    sea = next(n for n in bundle['nodes'] if n['name']==sea_name)
    sections = bundle['meshes'][sea['mesh']]
    first = sections[0]['first']
    count = sum(k['count'] for k in sections)
    grid = compact_grid(np.frombuffer(vertices,VERTEX),np.frombuffer(indices,INDEX,count=count,offset=first*4))
    require(len(grid)%3==0 and grid.max()<bundle['vertexCount'], 'Bad compact ocean')
    bundle['mobileSea'] = dict(first=bundle['indexCount'],count=len(grid))
    indices.extend(grid.tobytes())
    bundle['indexCount'] += len(grid)
    vertices.extend(indices)
    bundle['packing']='FH02'
    bundle['decodedSha256']=hashlib.sha256(vertices).hexdigest()
    print('Ocean',sea_name,'full',count//3,'mobile',len(grid)//3,flush=True)
    return plane_gzip(vertices,bundle)


def aerial_lod(vertices, batch, materials):
    """An aerial view keeps roof lines, facades, street colour and lights.
    Group small fittings at the end of the same section to avoid a second
    city mesh. The playable camera always submits the complete section."""
    pos=vertices['position'][batch]
    a,b,c=pos[:,0],pos[:,1],pos[:,2]
    extent=np.ptp(pos,axis=1).max(axis=1)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    ids=vertices['color'][batch[:,0],3]
    lamps=np.isin(ids,[materials.index(key) for key in ('Weak','Glow','SirenRed','SirenBlue','Spark','Beacon')])
    coarse=(area>.42)|((extent>3.4)&(area>.1))|(lamps&(area>.018))
    medium=coarse|(area>.063)|((extent>1.7)&(area>.023))|(lamps&(area>.004))
    masks=coarse,medium&~coarse,~medium
    return np.concatenate([batch[m] for m in masks]),int(np.sum(medium))*3,int(np.sum(coarse))*3



def main():
    require(VERTEX.itemsize == 24 and [VERTEX.fields[n][1] for n in VERTEX.names] == [0, 12, 16, 20],
            "Unexpected host vertex layout")
    sources = [GLB(INPUT / name) for name in ("Harbour.glb", "Cast.glb", "Prologue.glb", "Rescue.glb")]
    materials = list(dict.fromkeys(name for scene in sources for name in scene.materials))
    require(0 < len(materials) <= 256, "Too many materials for one byte")
    print("Materials:", ", ".join(f"{i}={m}" for i, m in enumerate(materials)), flush=True)
    metadata = {"materials": materials}
    outputs = {}
    metadata["harbour"], outputs["harbour.bin"] = pack_bundle(sources[0], materials)
    metadata["cast"], outputs["cast.bin"] = cinema_geometry(sources[1:], materials)
    json_data = json.dumps(metadata, separators=(",", ":"), allow_nan=False).encode("utf-8")
    require(json.loads(json_data) == metadata, "Metadata round trip failed")
    outputs["geometry.json"] = json_data
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for filename, data in outputs.items():
        file = OUTPUT / filename
        file.write_bytes(data)
        require(file.read_bytes() == data, f"Write check failed for {file}")
    print(f"geometry.json: {len(json_data):,} bytes, total {sum(map(len, outputs.values())):,} bytes")


if __name__ == "__main__":
    main()
