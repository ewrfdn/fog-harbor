"""Publish the currently open, hand-edited .blend without rebuilding it.
Run: blender --background Harbour.blend --python-exit-code 1 --python publish.py
     blender --background Cast.blend --python-exit-code 1 --python publish.py
Optional '-- --check' validates the file and does not write anything.
"""
from pathlib import Path
import sys,os,bpy,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from anchors import read_guides
OUT=HERE.parent/'godot'/'assets'/'models'
f=Path(bpy.data.filepath)
if not f.is_file():raise ValueError('Choose an existing .blend to publish')
city=bpy.data.objects.get('Foundation') is not None
stem='Harbour' if city else 'Rescue' if bpy.data.objects.get('Lift') else 'Prologue' if bpy.data.objects.get('Prelude_Arcade') else 'Cast'
if stem in ('Rescue','Prologue'):
    check=['LiftRotor','LiftTail','LiftSlide'] if stem=='Rescue' else ['Prelude_Facade_Brazier','Prelude_Slat29','Prelude_DeadTide','Prelude_RoomWalls']
    for name in check:
        if name not in bpy.data.objects:raise ValueError('Missing '+name)
elif not city:
    for name in ['Ranger','Patient','Drifter','Clerk','Rigger','Deputy','Runner','Brute','Cog','Medic','Shells','Ammo','Flash','Colossus','Breaker','WarningRing','OilBarrel','SupplyCrate','CharredDrum','DrumPetal']:
        if name not in bpy.data.objects:raise ValueError('Missing '+name)
else:
    payload=read_guides()
    if not bpy.data.objects.get('RescueBoat'):raise ValueError('Missing rescue boat')
    print('Gameplay records',[(k,len(v)) for k,v in payload.items()])
    for im in bpy.data.images:
        if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).exists():
            raise ValueError('Texture is missing: '+im.filepath)
    if '--check' in sys.argv:
        ref=json.loads((OUT/'Layout.json').read_bytes())
        for k in payload:
            assert len(ref[k])==len(payload[k]),k
            for a,b in zip(ref[k],payload[k]):
                if not isinstance(a,list): assert a==b;continue
                for i,(m,n) in enumerate(zip(a,b)):
                    if isinstance(m,str):assert m==n
                    elif i==4 and k=='barriers' and abs(m-n)>6.28:continue
                    else:assert abs(m-n)<.0006,(k,m,n)
if '--check' not in sys.argv:
    tmp=HERE/('Transfer_'+stem+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(tmp),export_format='GLB',export_image_format='NONE',
        export_extras=False,export_vertex_color='ACTIVE',export_animations=False,export_cameras=False,
        export_lights=False,export_yup=True,export_texcoords=True,use_renderable=True)
    if tmp.stat().st_size<10000:raise ValueError('No scene exported')
    os.replace(tmp,OUT/(stem+'.glb'))
    if city:
        (OUT/'Layout.json').write_text(json.dumps(payload,separators=(',',':')),encoding='utf8')
        exec((HERE/'bake_field.py').read_text(encoding='utf8'),{'__file__':str(HERE/'bake_field.py')})
print('Checked' if '--check' in sys.argv else 'Published',stem,len(bpy.data.objects),'source nodes')

