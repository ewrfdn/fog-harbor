"""Blender counterpart of shaders/asphalt.gdshader. Run after baking Basin.png.

blender --background Harbour.blend --python-exit-code 1 --python lookdev.py
    No trailing arguments: build and validate in memory only.
    -- --preview: also render two small JPEG proofs in dev/tmp.
    -- --apply: save only the command-line Harbour.blend in this directory.

Godot continues to use its own shader. No geometry, UVs, vertex colours,
gameplay anchors, surface files or GLBs are written by this module.
"""
from pathlib import Path
import argparse
import math
import sys

import bpy
from mathutils import Vector, Color


HERE = Path(__file__).resolve().parent
SURFACES = HERE.parent / "godot" / "assets" / "surfaces"
PROOFS = HERE.parent / "dev" / "tmp"
LIGHTS = "88  LIGHTS  •  Wet streets  /  Blender"
TAG = "fh_lookdev"
PREFIX = "FH  •  "
# Match foundry.gd rather than the basic UV fallback in studio.py.
MAPS = {
    "Binder": "asphalt_07_Diffuse.jpg", "Binder normal": "asphalt_07_nor_gl.jpg",
    "Aggregate": "asphalt_02_Diffuse.jpg", "Aggregate normal": "asphalt_02_nor_gl.jpg",
    "Crack depth": "road_damaged_2_Displacement.jpg",
    "Cracks": "road_damaged_2_Diffuse.jpg", "Crack normal": "road_damaged_2_nor_gl.jpg",
    "Gravel": "concrete_debris_Diffuse.jpg", "Gravel normal": "concrete_debris_nor_gl.jpg",
    "Erosion": "asphalt_02_Displacement.jpg", "Macro": "aerial_asphalt_01_Diffuse.jpg",
    "Basin": "Basin.png",
}
VECTORS = {"Position", "Fine", "Medium", "Dust UV", "Macro UV", "Ripple UV", "Normal", "Water normal"}
COLORS = {"Tint", "Albedo"}
CONTROLS = {
    "Paint": (0., 0., 1.), "Water level": (0., -.4, .4), "Paint wear": (-.082, -.3, .3),
    "Relief": (1.17, 0., 3.), "Rain phase": (0., 0., 1.),
}


def read_textures():
    """Share the already packed debris and crack images with their other materials."""
    paths = {key: SURFACES / name for key, name in MAPS.items()}
    missing = [p.name for p in paths.values() if not p.is_file()]
    if missing:
        raise FileNotFoundError(", ".join(missing))
    images = {}
    for key, path in paths.items():
        space = "sRGB" if "_Diffuse" in path.name else "Non-Color"
        # A second apply should pick up a rebaked field without writing the
        # previous packed version back to the gameplay texture directory.
        blob = path.read_bytes() if key == "Basin" else None
        im = next((im for im in bpy.data.images
                   if im.source == 'FILE' and im.packed_file
                   and im.colorspace_settings.name == space
                   and Path(bpy.path.abspath(im.filepath)).name == path.name
                   and (blob is None or im.packed_file.data == blob)), None)
        if im is None:
            im = bpy.data.images.load(str(path), check_existing=False)
            im.colorspace_settings.name = space
            im.pack()
            im.filepath = bpy.path.relpath(str(path), start=str(HERE))
        images[key] = im
    return images


def plug(tree, value, socket):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    else:
        socket.default_value = value


class Graph:
    """Typed shader groups, one stage of the road surface per group."""
    def __init__(self, name, inputs, outputs):
        name = PREFIX + name
        t = bpy.data.node_groups.get(name)
        if t:
            if not t.get(TAG):
                raise RuntimeError(f"Name reserved by another node group: {name}")
            t.nodes.clear()
            t.interface.clear()
        else:
            t = bpy.data.node_groups.new(name, 'ShaderNodeTree')
            t[TAG] = True
        self.t = t
        self.keys = inputs
        for kind, keys in (('INPUT', inputs), ('OUTPUT', outputs)):
            for key in keys:
                typ = "Vector" if key in VECTORS else "Color" if key in COLORS else "Float"
                socket = t.interface.new_socket(name=key, in_out=kind, socket_type="NodeSocket"+typ)
                if key in CONTROLS:
                    socket.default_value, socket.min_value, socket.max_value = CONTROLS[key]
        self.i = self.node('NodeGroupInput', "Inputs").outputs
        self.o = self.node('NodeGroupOutput', "Surface").inputs

    def node(self, kind, label="", **props):
        n = self.t.nodes.new(kind)
        n.label = label
        n.select = False
        for attr, value in props.items():
            setattr(n, attr, value)
        return n

    def finish(self, *values):
        if len(values) != len(self.o) - 1:
            raise RuntimeError(self.t.name + " output count")
        for i, value in enumerate(values):
            plug(self.t, value, self.o[i])
        # Place connected nodes in dependency order with enough space for
        # image pickers and expanded controls in the Blender shader editor.
        depth = {}
        def rank(n):
            if n not in depth:
                depth[n] = 1 + max((rank(link.from_node) for x in n.inputs for link in x.links), default=-1)
            return depth[n]
        columns = {}
        for n in self.t.nodes:
            columns.setdefault(rank(n), []).append(n)
        for x, nodes in columns.items():
            heights = [64 if n.hide else 338 if n.type == 'TEX_IMAGE' else
                       120 + 24 * (len(n.inputs) + len(n.outputs)) for n in nodes]
            y = sum(heights) / 2
            for h, n in zip(heights, nodes):
                n.location = (x * 290, y)
                n.width = 224 if n.type in {'GROUP', 'TEX_IMAGE'} else 175
                y -= h
        return self

    def stage(self, other, values):
        n = self.node('ShaderNodeGroup', node_tree=other.t)
        for k in other.keys:
            plug(self.t, values[k], n.inputs[k])
        values.update({s.name: s for s in n.outputs})

    def math(self, op, *args, label=""):
        n = self.node('ShaderNodeMath', label, operation=op, hide=True)
        for i, value in enumerate(args):
            plug(self.t, value, n.inputs[i])
        return n.outputs[0]

    def vec(self, op, a, b, c=None, label=""):
        n = self.node('ShaderNodeVectorMath', label, operation=op, hide=True)
        plug(self.t, a, n.inputs[0])
        plug(self.t, b, n.inputs['Scale' if op == 'SCALE' else 1])
        if c is not None:
            plug(self.t, c, n.inputs[2])
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    def mix(self, a, b, amount, label=""):
        n = self.node('ShaderNodeMix', label, data_type='VECTOR', hide=True)
        for value, idx in ((amount, 0), (a, 4), (b, 5)):
            plug(self.t, value, n.inputs[idx])
        return n.outputs[1]

    def xyz(self, a, b, c):
        n = self.node("ShaderNodeCombineXYZ", hide=True)
        for i, x in enumerate((a, b, c)):
            plug(self.t, x, n.inputs[i])
        return n.outputs[0]

    def split(self, v):
        n = self.node("ShaderNodeSeparateXYZ", hide=True)
        plug(self.t, v, n.inputs[0])
        return n.outputs

    def tex(self, key, uv, label=""):
        n = self.node('ShaderNodeTexImage', label or key, image=IMAGES[key])
        n.extension = 'EXTEND' if key == "Basin" else 'REPEAT'
        plug(self.t, uv, n.inputs[0])
        return n.outputs[0]

    def smooth(self, x, a, b, name, invert=False):
        n = self.node('ShaderNodeMapRange', name, interpolation_type='SMOOTHSTEP', clamp=True)
        for i, value in enumerate((x, a, b, float(invert), float(not invert))):
            plug(self.t, value, n.inputs[i])
        return n.outputs[0]

    def clamp(self, x, a, b):
        n = self.node('ShaderNodeClamp', hide=True)
        for i, value in enumerate((x, a, b)):
            plug(self.t, value, n.inputs[i])
        return n.outputs[0]

    def linear(self, offset, *terms):
        for variable, gain in terms:
            offset = self.math('MULTIPLY_ADD', variable, gain, offset)
        return offset


def projection():
    g = Graph("01  Metres  /  world XY", [],
              ["Position", "Fine", "Medium", "Macro UV", "Dust UV", "Ripple UV", "AO", "Depth", "Dirt"])
    pos = g.node("ShaderNodeNewGeometry", "World metres").outputs['Position']
    v = g.vec
    # Godot XZ = Blender (X,-Y). Image texture V in Blender starts at
    # the bottom of the PNG, so field.v = 1 - ((-Y + 165) / 416).
    xy = v("MULTIPLY", pos, (1., 1., 0.))
    field_uv = v("MULTIPLY_ADD", xy, (1/416, 1/416, 0.), (.5, 251/416, 0.), label="416 m field")
    ao, depth, dirt = g.split(g.tex("Basin", field_uv, "R shade   G depth   B soil"))
    fine = v("MULTIPLY", xy, (.193, -.193, 0.))
    mx = v("DOT_PRODUCT", xy, (.952, -.305, 0.))
    my = v("DOT_PRODUCT", xy, (-.305, -.952, 0.))
    med = v("SCALE", g.xyz(mx, my, 0.), .106, label="Aggregate · 17.76°")
    macro = v("MULTIPLY_ADD", xy, (.0455, -.0455, 0.), (.51, -.09, 0.))
    dust = v("MULTIPLY", xy, (.29, -.29, 0.))
    ripple = v("MULTIPLY", xy, (.38, -1.62, 0.))
    return g.finish(xy, fine, med, macro, dust, ripple, ao, depth, dirt)


def weather():
    g = Graph("02  Drainage  /  paint loss",
              ["Fine", "Medium", "Depth", "Dirt", "Water level", "Paint wear"],
              ["Fleck", "Broken", "Sand", "Damp", "Wet", "Pool", "Mark", "Coverage"])
    i, v, m, line = g.i, g.vec, g.math, g.linear
    grit = g.split(g.tex("Erosion", v("SCALE", i["Medium"], .76), "Stones"))[0]
    fleck = g.split(g.tex("Erosion", v("SCALE", i["Fine"], 1.67), "Flecks"))[0]
    scar = g.split(g.tex("Crack depth", i["Medium"]))[0]
    broken = g.smooth(line(1-.26*.44, (scar, -1.), (i["Dirt"], .26)), .32, .43, "Exposed cracks")
    sand = g.smooth(line(-.37*.51-.36*.55, (i["Dirt"], .97), (fleck, .37), (grit, .36)),
                    .28, .79, "Loose gravel")
    depth = line(-.60*.37-.57*.13-.58*.15, (grit, .37), (fleck, .13), (scar, .15),
                 (i["Depth"], 1.), (i["Water level"], 1.))
    wet = g.smooth(depth, .505, .645, "Specular film")
    pool = g.smooth(depth, .60, .681, "Standing water")
    damp = g.smooth(depth, .12, .68, "Dampness")
    wear = line(1.12, (fleck, -.53), (grit, -.29), (scar, -.25),
                (i["Dirt"], .31), (broken, .19), (i["Paint wear"], 1.))
    paint = g.smooth(wear, .52, .63, "Surviving marking", invert=True)
    # Road markings are offset a few centimetres to avoid game z-fighting.
    # Let light through those decals so the paint does not cast a raised lip.
    shadow = g.node("ShaderNodeLightPath", "Flush paint", hide=True).outputs["Is Shadow Ray"]
    mask = m("SUBTRACT", m('GREATER_THAN', paint, .06), shadow)
    return g.finish(fleck, broken, sand, damp, wet, pool, paint, m("MAXIMUM", 0., mask))


def pigment():
    g = Graph("03  Bitumen  /  mineral  /  markings",
              ["Fine", "Medium", "Macro UV", "Dust UV", "Fleck", "Broken", "Sand", "Damp",
               "Pool", "Mark", "AO", "Tint", "Paint"], ["Albedo"])
    i, v, m, line = g.i, g.vec, g.math, g.linear
    road = g.tex("Binder", i["Fine"])
    macro = g.split(g.tex("Macro", i["Macro UV"]))[0]
    stone = g.tex("Aggregate", i["Medium"])
    dust = g.tex("Gravel", i["Dust UV"])
    split = g.tex("Cracks", i["Medium"])
    luma = v("DOT_PRODUCT", road, (.30, .59, .11))
    binder = g.mix(luma, road, .23, "Bitumen")
    base = g.mix(v("MULTIPLY", binder, (1.12, 1.22, 1.33)),
                 v("MULTIPLY", stone, (.91, .98, 1.05)), .49, "Exposed mineral")
    macro = g.clamp(line(.325, (macro, 5.3)), .47, 1.42)
    fleck = g.clamp(line(1.06-.584*1.68, (i["Fleck"], 1.68)), .36, 1.82)
    base = v("SCALE", base, m("MULTIPLY", macro, fleck))
    split = g.mix(split, g.split(split)[0], .54)
    base = g.mix(base, v("SCALE", split, .79), m("MULTIPLY", i["Broken"], .89), "Cracked")
    base = g.mix(base, v("SCALE", dust, .65), m("MULTIPLY", i["Sand"], .83), "Road dust")
    darken = m("MULTIPLY", line(1., (i["Damp"], -.46)), line(1., (i["Pool"], -.42)))
    base = v("SCALE", base, darken, label="Water absorption")
    # The unpainted road is neutral at the original Foundation vertex colour.
    # Keep Tint live so hand-painting the source can still grade the surface.
    neutral = v("DIVIDE", i["Tint"], (.84687346, .82278597, .79910296))
    tinted = v("MULTIPLY", base, neutral)
    brushed = v("SCALE", i["Tint"], line(.51, (i["Fleck"], .45)))
    brushed = v("SCALE", brushed, line(1., (i["Damp"], -.34), (i["Pool"], -.21)))
    painted = g.mix(base, brushed, m("MULTIPLY", i["Mark"], .82), "Revealed bitumen")
    return g.finish(v("SCALE", g.mix(tinted, painted, i["Paint"]), i["AO"]))


def reflections():
    g = Graph("04  Rain film  /  roughness", ["Fleck", "Wet", "Damp", "Sand", "Broken", "AO"],
              ["Roughness", "Specular"])
    i, m, line = g.i, g.math, g.linear
    grain = g.clamp(line(-.59*.57, (i["Fleck"], .57)), -.17, .17)
    dry = line(.69, (grain, 1.), (i["Damp"], -.28), (i["Sand"], .09))
    wet = line(.183, (grain, .3))
    rough = line(dry, (m("SUBTRACT", wet, dry), i["Wet"]), (i["Broken"], .057))
    spec = m("MULTIPLY", line(.23, (i["Wet"], .095)), line(.26, (i["AO"], .74)))
    return g.finish(g.clamp(rough, .139, .88), spec)


def rings():
    g = Graph("05  Raindrop  /  instantaneous ripple", ["Position", "Rain phase"], ["Normal"])
    i, v, m, line = g.i, g.vec, g.math, g.linear
    # One still phase of the game's animated ripples. A 2D F1 cell substitutes
    # for the per-cell GLSL hash. Animate Rain phase manually for a Blender shot.
    cells = g.node("ShaderNodeTexVoronoi", "Rain impacts", voronoi_dimensions='2D', feature='F1')
    for k, value in (('Vector', i["Position"]), ('Scale', 1.7), ('Randomness', .5), ('Detail', 0.)):
        if k in cells.inputs:
            plug(g.t, value, cells.inputs[k])
    t = m("FRACT", m("ADD", g.split(cells.outputs['Color'])[0], i["Rain phase"]))
    wave = line(cells.outputs['Distance'], (t, -.58))
    falloff = g.smooth(m("ABSOLUTE", wave), .012, .054, "Ring edge", invert=True)
    strength = m("MULTIPLY", g.smooth(t, 0., .047, "Impact"),
                 g.smooth(t, .06, .5, "Decay", invert=True))
    angle = m("SINE", m("MULTIPLY", wave, 137.))
    direction = v("SUBTRACT", i["Position"], cells.outputs["Position"])
    norm = g.node('ShaderNodeVectorMath', "Outward", operation='NORMALIZE', hide=True)
    plug(g.t, direction, norm.inputs[0])
    intensity = m("MULTIPLY", m("MULTIPLY", angle, falloff), m("MULTIPLY", .048, strength))
    return g.finish(v("SCALE", norm.outputs[0], intensity))


def relief():
    g = Graph("06  Chippings  /  water normals",
              ["Fine", "Medium", "Dust UV", "Ripple UV", "Position", "Broken",
               "Sand", "Pool", "Relief", "Rain phase"], ["Normal", "Water normal"])
    i, v, m = g.i, g.vec, g.math
    def xy(key, uv):
        return v("MULTIPLY_ADD", g.tex(key, i[uv]), (1., 1., 0.), (-.5, -.5, 0.))
    normal = v("ADD", xy("Binder normal", "Fine"), v("SCALE", xy("Aggregate normal", "Medium"), .81))
    normal = g.mix(normal, xy("Crack normal", "Medium"), m("MULTIPLY", i["Broken"], .69))
    normal = g.mix(normal, xy("Gravel normal", "Dust UV"), m("MULTIPLY", i["Sand"], .78))
    glint = m("SUBTRACT", g.split(g.tex("Erosion", i["Ripple UV"], "Directional ripples"))[0], .59)
    ripples = {k: i[k] for k in ("Position", "Rain phase")}
    g.stage(rings(), ripples)
    wave = v("ADD", v("SCALE", (.049, .172, 0.), glint), ripples["Normal"])
    norm = g.mix(v("SCALE", normal, .979), wave, m("MULTIPLY", i["Pool"], .949), "Flooded surface")
    # These decals can have no UV layer at all. Compute a world-space
    # normal for each horizontal road face rather than relying on a tangent.
    norm = v("SCALE", norm, m("MULTIPLY", i["Relief"], 2.))
    z2 = m("SUBTRACT", 1., v("DOT_PRODUCT", norm, norm))
    z = m("SQRT", m("MAXIMUM", .02, z2))
    out = g.node("ShaderNodeVectorMath", "World normal", operation="NORMALIZE")
    plug(g.t, v("ADD", norm, g.xyz(0., 0., z)), out.inputs[0])
    surface = g.node("ShaderNodeVectorMath", "Pothole water", operation="NORMALIZE")
    plug(g.t, v("MULTIPLY_ADD", wave, (2.34, 2.34, 0.), (0., 0., 1.)), surface.inputs[0])
    return g.finish(out.outputs[0], surface.outputs[0])


def road_group():
    outputs = ["Albedo", "Normal", "Roughness", "Specular", "Coverage", "Water normal"]
    g = Graph("Wet asphalt  /  雨后路面", ["Tint", *CONTROLS], outputs)
    values = {key: g.i[key] for key in g.keys}
    for part in (projection, weather, pigment, reflections, relief):
        g.stage(part(), values)
    return g.finish(*(values[k] for k in outputs)).t


def connect_material(name, tree):
    t = bpy.data.materials[name].node_tree
    nodes = t.nodes
    # glTF asks Blender for the ALL output. Leave that shader, the Tint
    # link and its UV maps intact. Both render engines get a dedicated output.
    original = t.get_output_node("ALL")
    if not original or original.target != "ALL":
        raise RuntimeError(f"Missing original GLB branch: {name}")
    own = {n[TAG]: n for n in nodes if TAG in n}
    def use(role, kind, x, y):
        n = own.get(role)
        if not n:
            n = nodes.new(kind)
            n[TAG] = role
        n.location = (x, y)
        n.select = False
        return n
    if not own:
        original_nodes = list(nodes)
        frame = use("Archive", "NodeFrame", 0, 0)
        frame.label = "Export  •  GLB  /  original UV shader"
        frame.label_size = 23
        for n in original_nodes:
            if n.type == 'VERTEX_COLOR':
                n.location.x = -1130
            if not n.parent:
                n.parent = frame
                n.location.y -= 1110
            n.select = False
    tint = use("Tint", "ShaderNodeVertexColor", -1020, 100)
    tint.layer_name = "Tint"
    node = use("Asphalt", "ShaderNodeGroup", -700, 100)
    node.node_tree = tree
    node.width = 268
    node.inputs["Paint"].default_value = float(name == "Stripe")
    plug(t, tint.outputs['Color'], node.inputs["Tint"])
    shader = use("Wet BSDF", "ShaderNodeBsdfPrincipled", -265, 100)
    shader.label = "Rain  /  " + name
    if name == "Standing":
        plug(t, tint.outputs['Color'], shader.inputs["Base Color"])
        plug(t, node.outputs["Water normal"], shader.inputs["Normal"])
        shader.inputs["Roughness"].default_value = .124
        shader.inputs["Metallic"].default_value = .18
        shader.inputs["IOR"].default_value = 1.333
    else:
        for src, dst in (("Albedo", "Base Color"), ("Normal", "Normal"), ("Roughness", "Roughness"),
                         ("Specular", "Specular IOR Level")):
            plug(t, node.outputs[src], shader.inputs[dst])
    if name == "Stripe":
        plug(t, node.outputs["Coverage"], shader.inputs["Alpha"])
    for target, y in (("CYCLES", 100), ("EEVEE", -150)):
        out = use(target, "ShaderNodeOutputMaterial", 200, y)
        out.target = target
        plug(t, shader.outputs[0], out.inputs["Surface"])
        assert t.get_output_node(target) == out
    original.is_active_output = True
    nodes.active = node
    node.select = True


def preview_lights():
    """Illuminate the existing preview cameras using a subset of game anchors."""
    scene = bpy.context.scene
    layer = bpy.data.collections.get(LIGHTS)
    if layer is not None and not layer.get(TAG):
        raise RuntimeError(f"Reserved collection name: {LIGHTS}")
    if layer is None:
        layer = bpy.data.collections.new(LIGHTS)
        layer[TAG] = True
        scene.collection.children.link(layer)
        # Like the existing camera collection, leave the eye closed to keep
        # the editing viewport uncluttered. F12 renders the lights either way.
        bpy.context.view_layer.layer_collection.children[LIGHTS].hide_viewport = True
    existing = {o[TAG]: o for o in layer.objects if o.type == 'LIGHT' and TAG in o}
    subjects = []
    for cam in scene.objects:
        if cam.type != 'CAMERA' or cam.data.type != 'PERSP':
            continue
        d = cam.matrix_world.to_quaternion() @ Vector((0., 0., -1.))
        orig = cam.matrix_world.translation
        if d.z < -.01:
            subjects.append((cam.name[:2], orig + d * ((.65 - orig.z) / d.z)))
    recipe = {
        # radiant watts / anchor power unit, source radius in metres
        "fire": (127., .79), "lamp": (155., .39), "headlamp": (115., .22),
        "red": (72., .21), "blue": (148., .21), "neon": (125., .72), "steady": (182., .69),
    }
    candidates = [a for a in scene.objects if a.get("anchor_type") == "lights"]
    chosen = []
    for obj in candidates:
        kind = obj["kind"]
        if kind not in recipe:
            continue
        x, y, z = obj.matrix_world.translation
        if not any(math.hypot(p.x-x, p.y-y) < 12 and
                   (name == "00" or kind in ("neon", "fire") or name == "06" and kind == "steady")
                   for name, p in subjects):
            continue
        ordinal = int(obj["ordinal"])
        chosen.append(ordinal)
        if ordinal in existing:
            source = existing[ordinal]
        else:
            title = f"Preview  {ordinal:03d}  •  {kind}"
            lamp = bpy.data.lights.new(title, 'POINT')
            source = bpy.data.objects.new(title, lamp)
            source[TAG] = ordinal
            source.hide_select = True
            layer.objects.link(source)
        lamp = source.data
        source.location = (x, y, z)
        gain, radius = recipe[kind]
        lamp.color = Color([int(obj["tint"][k:k+2], 16) / 255. for k in (0, 2, 4)]).from_srgb_to_scene_linear()
        if kind == "fire":
            lamp.color = (1., .21, .035)
        lamp.energy = float(obj["power"]) * gain
        lamp.shadow_soft_size = radius
        lamp.use_custom_distance = True
        lamp.cutoff_distance = obj["radius"] * 1.4
    # A cold opening in the cloud cover. Give the pooled water a broad,
    # off-centre reflection without adding an HDR image or touching the world.
    sky = existing.get(-1)
    if sky is None:
        lamp = bpy.data.lights.new("Open sky  •  Crossroads", 'AREA')
        sky = bpy.data.objects.new(lamp.name, lamp)
        sky[TAG] = -1
        sky.hide_select = True
        layer.objects.link(sky)
    chosen.append(-1)
    sky.location = (-1., 10.2, 9.)
    sky.rotation_euler = (Vector((2.2, 0., 0.)) - sky.location).to_track_quat('-Z', 'Y').to_euler()
    sky.data.shape = 'RECTANGLE'
    sky.data.size, sky.data.size_y = 12., 6.
    sky.data.energy = 680.
    sky.data.color = (.245, .55, 1.)
    # Disable obsolete preview lights if an artist has moved the cameras.
    for num, lamp in existing.items():
        lamp.hide_render = num not in chosen
    return len(chosen)


def preview():
    scene = bpy.context.scene
    PROOFS.mkdir(exist_ok=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    scene.cycles.samples = 6
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 896, 504
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 95
    scene.camera = bpy.data.objects["00  Crossroads"]
    for shot in ("crossroads", "paint"):
        if shot == "paint":
            # In memory only. The .blend's original preview camera is preserved.
            aim = Vector((-4.1, -2.35, .04))
            cam = scene.camera
            cam.location = aim + Vector((3.5, -7.4, 4.45))
            cam.rotation_euler = (aim - cam.location).to_track_quat('-Z', 'Y').to_euler()
            cam.data.lens = 35.
        scene.render.filepath = str(PROOFS / f"lookdev-{shot}.jpg")
        bpy.ops.render.render(write_still=True)


def main():
    global IMAGES
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--apply", action="store_true")
    sep = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    args = cli.parse_args(sys.argv[sep+1:])
    blend = Path(bpy.data.filepath).resolve()
    if args.apply:
        on_command_line = any(a.lower().endswith(".blend") and Path(a).resolve() == blend
                              for a in sys.argv[1:sep])
        if (not bpy.app.background or not on_command_line or blend != HERE / "Harbour.blend"
                or not blend.is_file()):
            raise RuntimeError("--apply is restricted to the original command-line Harbour.blend")
    if not bpy.data.objects.get("Foundation") or not bpy.data.objects.get("RescueBoat"):
        raise ValueError("Load Harbour.blend first")
    before = {o.name: (o.type, o.data) for o in bpy.data.objects}
    materials = set(bpy.data.materials.keys())
    IMAGES = read_textures()
    tree = road_group()
    for name in ("Tarmac", "Stripe", "Standing"):
        connect_material(name, tree)
    n = preview_lights()
    bpy.context.view_layer.update()
    assert all(bpy.data.objects[k].data == data for k, (_, data) in before.items())
    assert all(o.name in before or o.type == "LIGHT" for o in bpy.data.objects)
    assert set(bpy.data.materials.keys()) == materials
    assert all(im.packed_file for im in IMAGES.values())
    assert all(link.is_valid for t in bpy.data.node_groups if t.get(TAG) for link in t.links)
    print(f"Lookdev: {len(IMAGES)} packed maps, {n} preview lights, {len(materials)} original materials", flush=True)
    if args.preview:
        preview()
    elif args.apply:
        bpy.context.preferences.filepaths.save_version = 0
        result = bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True, relative_remap=False)
        if "FINISHED" not in result:
            raise RuntimeError("Could not save the Blender scene")
    else:
        print("In-memory check complete. No files written.")


if __name__ == "__main__":
    main()

