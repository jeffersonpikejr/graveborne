# The models: Claude 3D Builds

Every figure, creature, prop and piece of terrain in Graveborne is modelled in Claude 3D Builds. This folder holds the
part files (Partdown, `<family>/<part>.part.txt`); the scripts in `art/blender/assets` write them, and Blender renders
them with the battle-worn materials. The Fighter (`art/blender/assets/fighter.py`) is the style anchor: read it first.

## How a sprite is made

1. The asset script works in **figure space**: metres, Z up, facing -Y (the camera), the figure's left on +X, feet on
   z = 0. `gb/body.py` gives the body's joints (`Frame`), in a male and a female form.
2. It lists shapes for one part per material (`gb/pd.py`: `ball`, `limb`, `slab`, `group`, `cut`, `keep`, `raise_`), often
   through the shared forms (`gb/forms.py`: rings, tubes, lames, fists, gauntlets, open hands, cloth, wraps, straps,
   pouches, heater shields). `Sculpt.mesh(material)` writes the part file, builds it in 3D Builds and loads the mesh.
   An unchanged part is not rebuilt.
3. `art/blender/render.py <asset>` renders the variants to `art/renders/<asset>/`.
4. `art/tools/post.py ship` shrinks a render to 384 px, lays its kept weapon over it (below) and writes the WebP.

    .bvenv/bin/python art/blender/render.py <asset> --only <variant> --draft     # a quick look, 384 px
    .bvenv/bin/python art/blender/render.py <asset> --only <variant>             # the real thing, 768 px
    .bvenv/bin/python art/tools/preview.py out.png <variant> [<variant> ...]     # old | new, large and at game size

## No weapons

**3D Builds never models a weapon here: no blade, axe, mace, spear, pike, halberd, bow, arrow or knife, nor a part or a
stand-in for one, whatever it is called.** A figure's weapon is the flat picture it already had, lifted off the old
sprite into `art/weapons` (`art/tools/weapon_layer.py`) and laid over the new render. So:

- A script holds no weapon geometry and calls no weapon function. Leave the hand closed on nothing.
- The hand stays where it was. The old picture's grip is at `fr.fist(side)` (or the script's own hand point), so keep the
  old `pose()`, the old joints, scale and turn, or the weapon will float beside the fist.
- Quivers, belt knives in their sheaths and the blightmages' bone staff are part of those pictures too: don't model them.
- Shields, armour, helms, tools of a trade that are not weapons (a lantern, a book, a censer), banners and their poles are
  modelled. A pole's tip is a ball or a ring, never a point.

## What good looks like

- Judge a sprite first at 45 and 60 px (`preview.py` shows both), then zoomed. At game size a figure is a silhouette and
  three or four values: one light mass, one colour, one dark. Keep the old sprite's silhouette and colours closely enough
  that a player still knows the unit at a glance; make everything inside it richer.
- Overlap everything. Plates in lames with a lit lip, cloth in deep folds with torn hems, straps that press on what they
  cross, buckles, stitches, rivets, patches, dents. Nothing is a bare tube, ball or flat board.
- Hands have fingers. Boots have soles and wrinkles. Cloth hangs from something.
- Asymmetry and wear: one strap lower, one knee patched, one plate dented. The game is grim: campaign-worn, never clean,
  never cute, no gore beyond what the old sprite had.
- Him and her: build both on `BD.Frame(sex)`; her kit fits her body, and is not his shrunk.

## Numbers

- A pixel of the render is about 4 mm of a figure. `detail` 0.0026 to 0.0032 for clothes and plate, 0.0016 to 0.002 for
  buckles and rivets. Finer costs time and shows nothing. Big creatures: 0.004 to 0.006.
- `blend` 0.0015 to 0.003 keeps an edge between plates; 0.005 to 0.02 melts cloth and flesh together.
- A shape's own `blend:` is how it melts into what comes before it in the list. Put a cut in a `group` with what it cuts.
- One part, one material. Split a very large part in two rather than pass 30 seconds.
- Materials come from `gb/grit.py` (steel, brass, maille, cloth, leather, wood, skin, hair, bone via `cloth(kind='bone')`,
  ...). `b3d.load` measures each part's relief, so edges wear bright and hollows fill with grime by themselves. Steel
  reads best with `edge` about 1.5 and `dirt` about 0.4 (see the Fighter's).
- Part names end in the form (`_m`, `_f`) and name what differs (`cloth_cmd_f`): two different shapes never share a name.
