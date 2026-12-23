# GRAVEBORNE — alpha

**▶ Play (desktop or phone): https://jeffersonpikejr.github.io/graveborne/**

Dark-fantasy mercenary squad tactics. **You will fight everyone you fail to protect**: soldiers whose bodies you abandon, sell, or bury in doomed ground come back as revenants carrying their exact builds and unfinished stories.

One page and a folder of sprites (`assets/`) — no build, no backend, no audio files; saves to your device's localStorage. Play at the link above, or run locally: open `index.html` (or `python3 -m http.server 8931 --directory .` → localhost:8931). Design docs live in the Obsidian vault: `1 - Projects ☑️/Graveborne/` (roadmap v2 is the source of truth).

## How to play
- **Title screen**: continue, or raise a new banner — pick an **origin** (who founded the company), a **difficulty**, and optionally a **seed** (same seed, same realm, same omen, same rolls).
- **The march** (strategy screen): the map is the whole screen — drag to move it, wheel or pinch to zoom, tap a hex to read it. The company, the caravan, contracts and the rest float over it as panels that fold away (`H` hides them all; on a phone they are tabs along the bottom). Take contracts (pay vs. danger vs. region pressure), hire, outfit soldiers from **the wagons**, buy provisions, rest to advance the week. The Blight pressure bars are the clock — a region at 100 is swallowed, and its buried graves rise. Renown buys **doctrines**.
- **Battle**: one **Move** + one **Action** per soldier per turn. Click blue tiles to move, gold to dash; click red-rimmed enemies to attack (the label is hit % and the damage band — a ☠ means the blow can kill); click any other enemy to **scout** its threat range. Small chests are **caches**: end a step on one. Retreating carries out only the bodies a living soldier stands beside — the rest are the Blight's.
- **Keys on the march**: `WASD`/arrows move the map · `+`/`−` zoom · `C` centre on the caravan · `H` panels · `Esc` close what is open.
- **Keys in battle**: `Tab`/`Space` next soldier · `1`–`9` abilities · `B` brace · `U` undo a step · `E`/`Enter` end turn · `WASD`/arrows pan · `+`/`−` zoom · `M` whole field · `C` centre · `V` inspect · `L` log · `R` retreat · `Esc` cancel · `?` help.
- **Rites**: bury (12c, safe unless the ground is taken), burn (free, permanent, the company watches — resolve cost), or sell to the Conclave (+30c; she *will* be back, improved, and everyone knows what you did).

## v0.76 (2026-12-22) — Everyone, Remade
Every figure, creature, prop and piece of ground in the game is a new model. The September-to-November art was built
from Blender primitives; this version models each piece in Claude 3D Builds and renders it with the same camera, light
and battle-worn materials, so it drops into the same field.

- **The company.** Fighter, Ranger, Cleric and Ash Acolyte in all their kits, commanders, veterans and revenants, with
  hands that have fingers, boots with soles, plate in overlapping lames and cloth that folds and tears. All 48 faces
  were remodelled from the same genes, living and risen, so every soldier in a saved campaign keeps the face she had.
- **Every enemy.** All fourteen foes and their tier and captain looks, and the villagers. The hound, the hound-rider
  and the troll, the roughest pieces of v0.72, are new animals.
- **The Shade, at last.** The Underkingdom Shade was the one class still drawn flat. She has a model now, with every kit
  and rank the others have and the same 48 faces. She carries the Acolyte's shortsword or spear, the weapons she fights
  with, in place of the twin daggers she was drawn with.
- **Maren has a face.** The princess on the story cards is a modelled figure, and the cards that show your Commander
  and a revenant's sworn swords show the soldiers themselves. The unit card in battle frames the face now; it used to
  cut the head off.
- **The field and the march.** Trees, rocks, walls, columns, wreckage, the wagon and the fallen; every ground sheet,
  the ragged edges between them, and the march's painted country. The grass, brambles, puddles, bloodstains and dead
  fires that were still flat drawings are models too.
- **Places on the map.** Towns, Karsk Gate, ruins, shrines, barrows, old battlefields and watchtowers are miniatures
  standing on their hexes, not line drawings.
- **The palace by night.** The break-in at Karsk Gate is played with the game's own guards, columns and flagstones. The
  rules, the paths and the light cones are the same.
- **Weapons are the ones you know.** Each weapon is the picture it already was, lifted off the old sprite and laid into
  the new hand. The paper grain on the panels is unchanged too.

**Settings → Art → Classic** still puts the drawn figures and the flat ground back.

**Known rough edges.** Villagers share an outline at the smallest zoom, and hooded women are hard to tell apart there.
Several foes still have no tier or leader look and draw their base one.

**Under the hood.** No rule and no save changed (shape stays 71). The models are text files in `art/builds` and the kept
weapon pictures are in `art/weapons`; `art/README.md` has the pipeline. The regression suite's sprite check covers all
five classes, and a new one covers the map's places, the cards and the palace (30 checks).

## v0.75 (2026-11-14) — Two Weeks' Warning
- **The Blight runs 30% slower.** Every week's advance, a horde's surge included, lands at 70% of what it was. The
  remainder carries over on the region, so the pace is exact and costs no extra roll. Left alone, the March now falls
  in weeks 27–40 (it was 20–27).
- **Two weeks' warning before the end.** When the last of the ground you have walked is about two weeks from being
  swallowed, *The Last of the Ground* stops the march. It says where the last ground is, how close the Blight stands
  and how long is left, and points at the story's next step with a button that finds it on the map; finishing the
  chapter is the way out. It also lists what buys time (purge/hold −6, shrines −12, Reconsecration −25, or crossing into
  new ground). The last region is never taken sooner than two week-turns after the warning, whatever the dice or a horde
  do. Push the Blight back past five weeks and the warning re-arms for the next approach. Until then the top bar
  carries **⚠ The last of the ground**, and the ground-held counter shows the weeks left once ten or fewer remain.
- **A campaign the old clock ended can be reopened.** Its end screen, and the title, offer **Reopen this chronicle**.
  The walked ground is replayed from the week the campaign began at the new pace; a region the company had kept lower
  keeps its own pressure; and at least six weeks of ground are left. Roster, coin, story and the dead stay as they were,
  and the run's death leaves the Hall of Banners. A death at week 22–27 under the old clock reopens with 3–5 of the 6
  regions standing and 12–17 weeks to go. Runs the new clock ends are final.
- **Kept Records.** A new banner now keeps the record it replaces. The title lists every record the browser holds
  (that one, and the copies taken before each save-format upgrade), and any of them can be put back; the current one
  is kept in its place.

No save change: the pace remainder, the warning and the end note are additive fields. Tests: the regression suite adds a
check for the pace, the warning, the hold, the re-arm, the reopen and kept records (29).

## v0.74 (2026-11-14) — The Blight's Clock, Said Out Loud
A run ends the week the Blight swallows the last region of the ground you have walked. Left alone, it takes the
March in about 20 to 27 weeks; won purge and hold contracts, shrines and Reconsecration push it back. Until now the
end came with one log line and an end screen that never said why, so a campaign seemed to die on its own.

- **The top bar counts the ground held** (☠ Ground held 4/6). It turns amber once a region is lost or one passes 70,
  and red and pulsing when the last one or two are close. Hover or tap it for every region's pressure.
- **Each swallowing of walked ground stops the march with a report**: what fell, how many regions still stand and
  their pressure, and what pushes it back.
- **The end screen says why**: the Blight took the last of the ground (which region, which week, and the order the
  rest went), or no one was left to carry the banner and the strongbox could not buy a sword (what was in it and what
  a hire asks). It also shows the last ten lines of the log. A run that ended before this version gets its cause read
  off the record.
- **The Chronicle opens by default again.** v0.73 folded it, and with it every warning the road gives.
- **Fixed: a Blight horde could swallow a region you had never walked.** That ground is meant to hold at 97 until
  you get there, and a fallen neighbour speeds up the regions next to it.

No save change: the cause is an additive note on a finished record. Tests: the regression suite adds a Blight-clock
check (28).

## v0.73 (2026-11-13) — The March Is the Screen
The strategy layer was three columns with the map boxed into the middle one. Now the map is the screen and
everything else floats over it.

- **The map fills the view.** Drag to move it, wheel or pinch to zoom, `WASD`/arrows and `+`/`−` on the keys, `C` to
  come back to the caravan. It opens close enough to read the ground, with the caravan in the middle of what is
  clear, and follows the caravan when a march carries it out of view. In Act I the camera roams one province and its
  borders, as the old frame did; after the reveal the 🗺 button switches between the province and the realm.
- **Panels fold away.** The Company, Sellswords for Hire, The Chronicle (left); Caravan, Contracts & Rumours, The
  Banner, Standing, The Dead (right). A folded panel keeps one line of what matters (heads, what is posted, renown,
  how many of your dead walk), a **!** when the caravan has something to do where it stands, and the game remembers
  which you left open. **Map only** (`H`) clears them all.
- **The company is a list.** One row a soldier: face, name, class, level, wounds, weapon. Tap a row for the whole
  card and its buttons.
- **A tapped hex opens This Ground** at the top of the right dock, with the march, the contract and the rites.
- **The clock is always in reach**: Rest a week, provisions and the wagons sit on a bar at the foot of the map; an
  earned doctrine shows in the top bar until it is chosen.
- **On a phone** the map is the screen too: a two-line bar, four tabs along the bottom (Company, Caravan, Work,
  Chronicle) that raise their panels as a sheet, and a tapped hex raises its own.
- Hover tips on this screen are laid over the page, so a dock's edge no longer cuts them off.

No save change. Tests: the regression suite adds a strategy-screen check (27); the fuzz bot opens the panels before it
looks for buttons.

## v0.72 (2026-11-13) — The Whole Field, Rendered
v0.71 put the rendered company on a field that was still flat colour and hand-drawn tokens. This version redraws
everything else so the game is one picture. **None of the new art has had a review pass** — it is wired so it can be
judged in the game (`art/ASSETS.md` lists each piece and where it falls short of the plan), and
**Settings → Art → Classic** puts every drawn figure and the flat ground back.

**Every enemy.** All fourteen foes are Blender sprites built from the company's own kit: the brigands, the Husk
and its Ironbound and Bloated looks, the Karsk deserters (Shieldman behind a scraped heater, Levy Pikeman, Deserter
in a cut tabard), the Conclave in ash robes and bone masks (Acolyte, Blight-Mage, Blight-Sorcerer), the Graveguard,
the Blight-hound, the Hound-Rider and the Blight-Troll. Each unit is dealt a look by its id, its tier's look when its
name carries one, and the captain's when it leads. The ring under its feet carries the side: red for the living,
green for the dead.

**The ground and what stands on it.** Each battlefield lies on painted earth for its theme (heath, forest floor,
marsh, scree, yard dirt, ashen Blight-ground, grave turf, crypt flagstones), with roads, mire, water, bridge planks
and the chasm painted too, and one ground running ragged over the next instead of meeting in a square edge. Trees,
boulders, brush, columns, standing stones and ruined walls are rendered and stand up the screen; so are the
Blight-nest and menhir, the escort wagon, the villagers, supply caches, the fallen, and a scatter of bones, barrels
and wreckage. Move, dash and threat highlights sit over the paint rather than replacing it.

**The march.** The hex map is painted country with the battlefield's own trees and rocks on it, and whoever walks it
stands on it as a miniature: brigands under their standard, a horde, the Conclave's hunters, your own dead.

**Faces and chrome.** Every soldier's card shows a portrait cut from her own sprite (the head she wears on the field);
panels and buttons carry a worn-leather grain; the title screen musters the company under the banner.

**Known rough edges.** The hound, hound-rider and troll are first passes of a new rig and read coarser than the
humanoids. The Graveguard is the Fighter's plate with no corpse flesh showing; the Conclave have no hood-down look;
several foes have no tier or leader look yet and draw their base look. The Karsk column on the map borrows the
Shieldman deserter. Story portraits (the princess, contacts) are still the drawn faces. Walls show a course line at
each tile when stacked north to south. The sprite folder is now about 9 MB.

**Under the hood.** No save change (shape stays 71). `art/tools/ground.py` paints the ground sheets, edge masks,
map sheets and UI grain (numpy and Pillow, no Blender). `art/tools/wire.py` takes groups
(`foe prop terr deco ground map ui`) and skips a sprite a render is still writing. Asset scripts for the new foes,
terrain and props are in `art/blender/assets/`, their shared pieces in `gb/karsk.py`, `conclave.py`, `risen.py`,
`beast.py` and `terrain.py`. The regression suite adds a rendered-field check (26).

## v0.71 (2026-11-13) — The Company, Rendered
Two pieces of work built on their own branches in September and October never reached `main`, and v0.70 was built
without them. This version merges both into v0.70.

**The rendered company.** The Blender pipeline's sprites now draw the Fighter, Ranger, Cleric and Ash Acolyte on the
field: every soldier is her kit's body — the weapon kit if her class has one for what she carries, the Commander's
banner, the Veteran's mismatched dead-men's armour from level 5, the Revenant's rot — under **a head of her own**,
dealt when she signs on and never shared with anyone alive. Sworn swords and your risen dead are drawn the same way.
The figure stands a tile and a half tall on a ring in the team's colour (gold when selected, violet for your dead).
Enemies keep the v0.70 top-down figures until the enemy art is done, and the Shade (no sprites yet) keeps hers.
**Settings → Company art → Classic** puts the hand-drawn company back. The Ranger, Cleric and Acolyte are wired while
their art is still in review (`art/ASSETS.md`).

**The trust patch (v0.68)** lands with it: the finale fields *every* soldier you lost and never laid to rest (it
quietly capped at three), earned ranks show on any foe's name, the region panel draws its Blight bar again, the muster
names the sworn swords who stay with the baggage, and the copy that still promised acts already shipped is gone.

**Under the hood.** Save shape 70 → 71: every soldier, sword and grave is dealt a head matched to the face it has worn
all along (the skin first, then the hair), and a hollow released-oath record that a buy-back had already carried onto
the roster is swept out (v0.70 only swept the deserters). Heads are dealt from the run's seeded stream, so a seed
draws the same faces. `art/tools/wire.py` ships re-rendered sprites in one step and keeps the page's manifest equal to
the files on disk. An empty banner's cheapest hire is now priced against the strongbox *plus* what the wagons would
fetch — the same sum the game-over check uses (the fuzz bot found the one seed where they disagreed). Tests: the
branch's four save checks and the trust suite are merged in; the regression suite adds a sprite-wiring check (25).

## v0.70 (2026-11-13) — A Run, a Road, and Somewhere to Put the Loot
The biggest build since the realm opened. Four things at once: the engine stops having dead ends, the battlefield becomes readable and playable from the keyboard, loot gets somewhere to live, and every campaign becomes a *run* that is different from the last one.

### Nothing strands you (each reproduced by a headless bot before it was fixed)
- **A wiped squad away from a town was the end of the game without a game-over.** No soldiers meant no travel, and no town meant no hiring: the only button left was "Rest a week", forever. The fuzz harness hit this in **5 of 6 campaigns** on v0.67. Now the wagoners drive for the nearest town, and an empty banner always finds one sellsword it can afford.
- **Losing — or retreating from — the Magister's Courier or an heir's price deleted the story.** A fought contract was consumed whatever the outcome, and nothing re-posted it: stage 4 with no purple mark, permanently. The spine's contracts now survive a loss, are never culled when their region is swallowed, and **a campaign already stranded by an older build re-posts its contract on load**.
- **Releasing an oath-holder filed a hollow "deserter"** (a name and a level, no soldier behind it). Buying her back put that stub on the roster and broke the company screen.
- **The Retinue Step was skipped** whenever the turn ended by itself — sworn swords only ever acted if you pressed End Turn with moves to spare.
- **Standing menhirs counted as survivors.** "No Survivors" on a menhir field did not end when the last enemy died, and a slain leader's rout never finished.
- **"Not yet" at the muster was a free exit from every interception.** Running is still allowed; it now costs what it should (a wagon to brigands, blood to anything else).
- **The muster roll ran dry.** 24 names, two burned every week on sellswords nobody hired: by week 12 the hiring line was "Nyra II" and "Maerin II". 72 names now, and a name is only taken while someone is wearing it.
- **Three ability kills paid nothing.** A Bone-Spear or Shield-Bash kill fed no Reaper stack, no Cold Count, no Trollfeller. Eight hand-rolled kill payouts are now one `creditKill()`.
- Smaller: the scout overlay under-reported diagonal melee reach; the same Ash relic could be grafted twice; a "Dread Dread Graveguard"; three scenes still promising acts that shipped months ago; the header said v0.65.

### The battlefield
- **The fight opens close on the squad** at 1:1 instead of fitted to a field that is nine-tenths unexplored dark. The camera glides, and only moves when the active soldier leaves the middle of the screen. **⤢ / `M`** shows the whole field.
- **Lit ground is clearly lighter than remembered ground, which is clearly lighter than the unknown** — inside a frame, so the field has edges. Each battlefield type has its own earth, and each fight its hour (dawn, day, dusk, night).
- **Everything is drawn from above now.** The company has been top-down since v0.45 while everything it fought was still a portrait in a coloured square. All fourteen enemies have top-down sprites wearing the weapon they actually carry. Round tokens, a side-coloured ring, a health number, a pulse on the selected soldier, and **soldiers with nothing left to do go grey**.
- **The forecast is honest and complete**: hit chance *and* the damage band after the target's armor, with ☠ when the blow can kill — read from the same function the roll uses.
- **Hover shows the route; soldiers walk it** (around the wall, not through it). **A step can be undone** as long as it revealed no enemy, woke no patrol, and rolled no die.
- **A full keyboard** (see above). `Space` no longer ends the turn — it was one slip from handing the enemy a round. End Turn asks first if a soldier was forgotten entirely.
- Lunges, blood, a jolt on crits, stains where the dead fell, phase banners, and **sound** — synthesised in the browser (no files), driven by the same events that draw the hits. Off switch and volume in Settings.
- **Three new battlefields**: the **crypt** (delves now go *down*: rooms, two-wide passages, short sightlines), the **graveyard** (headstones that break sight — and open graves that are not all empty), and the **camp** (a palisade, a fire, and a strongbox beside it).

### The wagons
- **Loot goes into the wagons** instead of demanding an answer the second it drops. Outfit a soldier from her card; **what she puts down goes back in**. Sell in towns.
- **Rarity** you can read at a glance: common, fine (one temper), masterwork (two), relic.
- **A third tier of steel** (Longsword, Partisan, Headsman's Axe, Bardiche, Warhammer, Yew Greatbow) and a fourth armor (Brigandine) — **only a master forge works them**: Karsk Proper's court smiths and the Underway's deep ones. A reason to cross a border.
- **Charms**: a third slot. Fourteen of them — a Saint's Knucklebone, a Pouch of Grave-Salt, the Last Breath (once a battle, the blow that should have killed her doesn't). A fallen soldier's charm comes home if her body does.
- **Seven named weapons** with lore and a rule of their own. *Widow's Tithe* drinks from every kill. *The Quiet Word*'s first arrow cannot miss.
- **Field supplies** any soldier can use, one each per battle: Healing Draught, Firepot (the ground burns two rounds — friend and foe alike), Blessed Salt.
- **Caches** on the battlefield: a reason to send someone into the fog. What the named dead carried, they drop. One page after every fight says what was won, who fell, and what went into the wagons.

### Every campaign is a run
- **Seeds.** One random stream, stored on the record. A seed draws the realm, the omen, and every roll after it.
- **Origins** — who raised the banner. Six: the Broken Levy, the Gravediggers' Guild, the Ash-Bitten, the Fifth Column, Undercrown Runners (in debt from day one), the Inherited Banner. Five are unlocked by things you *did* under an earlier banner.
- **Omens** — the year it was raised in. The Long Rain, the Plague Year, the Hungry Dead… one per run, two on Grim.
- **Three difficulties**: A Tale Told, Mercenary (the game as tuned), Grim.
- **Doctrines.** Renown used to be a counter. At 3, 6, 10, 15, 21 and 28 the company now chooses what it is known for — one of three, from sixteen. Forced March. Corpse-Bearers. Grave-Wardens.
- **The road has stories of its own**: seventeen events drawn from who and where the company is.
- **Unfinished business.** Every backstory's hook — *never answered for Vesshold*, *the debt outlives her* — now comes due once, as a choice: pay for it, let her try it herself, fight for it, or leave it. Settle it and it is a deed to her name. **Leave it, and it is exactly what her revenant will say to you** — a settled soldier's revenant has nothing to shake her bonded with.
- **Named heads.** The realm produces a nemesis with its own steel. Beat it and the weapon is yours. Lose, and it grows, remembers who it killed, and **takes the best blade off the body** to use on you next time.
- **The Hall of Banners.** Every ended run leaves a line — and if it left someone walking, **the next banner inherits her**: by name, by face, with her blade.
- **The whole realm is clickable.** One handler finds the nearest hex, so provinces you have not walked can be selected and marched on, with a province/realm toggle.
- A **title screen**, settings, and how-to-play.

### Under the hood
Save shape 67 → 70 through the v0.67 registry: old records get a stream, a company name, empty wagons, and credit in the Hall for what they already did. `test/` gains a **fuzz harness** (a bot plays whole campaigns — 29 campaigns and 551 battles over this build's verification, the last 11 campaigns on the shipped code, the authored spine through to the reveal, zero errors) and a **regression suite** (24 checks; the six that test a v0.67 bug were each confirmed failing on v0.67).

An independent read of the diff then found eleven things random play had not, all fixed and each now a regression check where it can be: a lost story contract could be re-fought at once for XP and a fresh cache (it now goes to ground for a week, and the field stays picked clean); game over ignored a wagon full of sellable steel; marching into an event's fight could be interrupted — and replaced — by an arrival modal queued behind it; a nemesis that took a trophy destroyed its own named weapon; First Blood was never used up by Cleave, Trip, Disarm or a riposte; the Wedding-Iron Ring healed three real hit points a battle; two weeks turning at once sent two debt collectors; backing out of an event fight was billed as a brigand robbery.

## v0.68 (2026-09-04) — Every Word the Game Says Is True
_Built on its own branch in September and merged with the graphics overhaul in v0.71. Where it and v0.70 fixed the same thing (a lost story beat), v0.70's version won: the contract stays on the map with a one-week cooldown, rather than being re-posted fresh — a fresh re-post reopened the retry farm v0.70's review closed._

No new systems. Six places the game printed something it did not deliver, made honest.

**The spine cannot dead-end.** A fought contract is consumed whether you won, lost, or fled — and two beats of the main story rode on ordinary contracts: the Magister's Courier, and the heir's price. Flee either, or lose it, and the posting was simply gone; the hint on the map kept pointing at a purple mark that no longer existed, forever. Worse, a region swallowed by the Blight took its story posting down with it. Now a story beat outlives its region, and whenever the stage says a beat is owed and nothing carries it — after any battle you did not win, and at every weekly refresh — it is posted again, with a line in the log that says so. A won heir beat advances the story the instant the field resolves — not when its epilogue modal runs — so a reload in the middle of the post-battle modals can never leave the record saying "owed" with nothing to claim it.

**The finale keeps its promise.** v0.14 said *every* soldier you lost and never laid to rest walks in Vell's colors. The code fielded three, and the throne-room callout named three. Now the reckoning fields the whole graveyard: the revenants first, every one of them, up to the engine's ceiling; then their sworn and their risen in the same order with whatever room remains — and the throne room's own reinforcements leave that room open instead of filling to the ceiling first. If the room runs out the field log says how many wait beyond the doors — staged waves and budget pricing for this fight are a later version; until then the room is the bound and it says so. The callout names them all.

**No more ghosts.** The satchel and the ledger both closed with "Act III arrives in a future build" — it shipped fifty versions ago — and the in-game act numbering contradicted the realm's (the whole March is Act I; the realm is what follows). The ghost lines are gone, the beats now point forward to what actually comes next, the "Act I — Proven" card no longer talks about where alpha v0.1 ends, and the ending card signs off as Act I: The March.

**Elite foes wear their rank.** The power budget's top-up promoted foes to Veteran and Elite by rewriting their name — but only if the name was still the bare stock one. A foe that had already earned a tier tag took the power silently and fought as an elite while reading as chaff. The rank now rides in front of whatever the name already is; a named leader keeps its name and takes the power.

**The clock reads as a clock.** The manual's first line calls the Blight pressure bars "the clock." The bars had been dead CSS for a while; pressure was a bare number. The region panel draws the bar again.

**Two swords ride, and it says so.** Sworn swords take no muster slot — but only two of them march, in muster order, and a third banneret's sword simply never appeared. The muster now names which swords ride and which stay with the baggage, and the field log says it again when the fight opens.

**Verified headless** (`test/trust.mjs`): the pressure bar renders; a fled Courier re-posts with its stage intact; a story posting survives a swallowed region; a fled heir quest re-posts and a won one does not; three swords on one banneret → muster names the one that stays, the field benches it and logs it; five risen graves → the reckoning fields all five under the ceiling, with retinue behind them.

## v0.67 (2026-09-04) — One Record, One Road Through It
Nothing you can see. Everything the next twenty versions stand on.

**The save spine.** Every save now carries a version stamp (`ver`), and there is exactly one ordered list of migrations and exactly one function that walks it — called from the normal load *and* from the mid-battle resume. Before this, those two paths kept separate migration lists by hand, and the comment reminding you to keep them in sync was the only thing keeping them in sync (it failed once: a version landing while a fight was stashed resumed into a company with no deeds). The whole v0.1→v0.66 gauntlet is the registry's first entry, verbatim and in its original order — every check in it tests for presence, so a record of any age walks through exactly as it always did, once, and is stamped so it never walks again. To change the save shape from here: bump the number, append an entry. Never touch a shipped one.

**A restore point that is actually recent.** The recovery offer used to reach for one snapshot: the pre-realm record from before v0.62, taken once and never again. For anyone whose campaign survived the realm and ran for months, that "restore" would have handed back a company from before all of it. Now a snapshot is taken per migration target, the moment before that migration first runs on your record, and the recovery modal offers the newest one. And a record so damaged it will not even parse no longer boots to a blank page — the modal draws with no company loaded behind it, and both of its doors work from there (restoring, or raising a new banner), so the way back is on screen where it belongs. The resume-from-a-stashed-battle path takes the same snapshot before it migrates, from the clean pre-battle record on disk.

**Smaller:** two headless smokes now live under `test/` (see `test/README.md`) — the seed of the harness session, nothing that ships in the page. The battle carries its own map dimensions now (the resume path used to smuggle them beside the save); a stash written by an older build still resumes, and adopts them so its next stash does too. The founding grave gets its face at birth instead of on the first reload. Verified headless: a fresh record is born stamped and writes no backup; a stripped legacy record walks the gauntlet once, is stamped, saved, and backed up untouched; a second legacy load does not overwrite that backup; both stash shapes resume; a corrupt main record reaches the recovery modal and restores.

## v0.66 (2026-09-04) — The Field Moves at Your Pace, and Nothing Fails in Silence
Two small changes aimed at the two cheapest quits: the wait, and the mystery freeze.

**Battle speed — 1× / 2× / instant.** The enemy phase has always held a fixed beat on every acting foe (1.3s after each action lands, plus a 380ms wind-up before it moves, plus 400ms per staggered foe) — right for a first fight, brutal arithmetic by the time a ☠☠☠ field plus a revenant retinue puts a dozen bodies across the line: 20–30 seconds of watching, every round, growing exactly as your company does. A new button in the battle's floating controls (under the zoom keys, thumb-reach on a phone) cycles ▶ 1× → ▶▶ 2× → ⚡ instant, scaling every one of those beats and the walk glides through one throttle. Instant skips the *waiting*, never the *information*: a foe that only marches takes no time at all, but any action that draws blood holds a short beat so the damage numbers and hit flash land before the focus moves on — you always see what each blow did. The choice lives in the save and rides the battle stash, so it survives a reload mid-fight; old saves need nothing and read as 1×. While rebuilding the pacing chain, two of its latent seams got closed: the phase-advance timer now lives in one slot (two resume paths converging can no longer skip a foe), and an enemy is stamped per queue slot (a modal closing mid-phase against a still-pending retry can no longer make the same foe move twice).

**Nothing fails in silence.** There is no backend and no telemetry — by design. The cost was that a thrown exception in a click handler or the enemy-turn timer chain simply stalled the game with no trace: "it froze on my phone," unanswerable. Now any uncaught error (rejected promises included) raises a small dismissible banner naming the error and line, so a freeze becomes a report you can actually send. Banners cap at two and clear themselves; a clean game never shows one.

## v0.65 (2026-08-31) — Every ⚑ Answers to the Road, and Steel Learns Its Names
Two changes: one closes the last holes in "no work you can't reach", one opens the armory.

**No ⚑ beyond the road's end.** v0.64 gated the Quartermaster commissions (and every special posting) to provinces you've opened — but the *hex* inside the chosen region was still picked blind, and the road network wasn't consulted at all. Two ways that went wrong. First, terrain generation grows mountain blobs, and a blob can wall a pocket of perfectly pleasant plains off from every road (measured: about a quarter of fresh worlds carry at least one such pocket); a contract anchored there sat on the map answering "No road leads there" until it expired. Second, `travelTo` demanded a chokepoint *directly* between the caravan's province and the destination's — so after the reveal, a commission in a walked province two crossings away showed a working Travel button and then refused the click with "the realm does not fold that way." Both are gone. Contract anchors now draw only from the **known travel component** — a flood-fill of everywhere the caravan can be routed *today*, over opened ground — cached and recomputed only when a new province opens (the component only ever grows, so an anchor once valid stays valid). And the caravan's router is knowledge-aware: it threads multi-crossing marches through walked provinces, never routes wagons through ground you haven't answered for at a border, and when a route enters an unknown province it raises the crossing you'd actually arrive at — the Pilgrim Stair if you're coming through Karsk, not a shrug because the March shares no border with the Cinderlands. Brigand and horde spawns run through the same reachability sieve, so nothing in the world sits where the world can't get to it. Verified over 60 fresh realms with every province opened: 2,040 postings, all reachable by the same router the Travel button uses; the old code failed the identical probe.

**Forged affixes — prefixes temper the numbers, suffixes carry an ability.** Weapons and armor stop being interchangeable tiers. A blade can now come out of the world as a *Keen Arming Sword of Biting Steel*: six prefixes (Keen +10 hit · Tempered +1 damage · Cruel +2 on the high roll · Heavy and Brutal, damage bought with accuracy · Blessed vs the dead) and seven suffixes (Biting Steel ignores 2 armor · of the Wolf bites the wounded · of the Pyre burns the dead · of Warding guards its wielder · of the Vigil steadies resolve · of Long Flights extends a bow · of the Swift Hand quickens the feet), plus five armor tempers (Warded · Fleet · Grim · Padded against arrows · Thorned, which bleeds every melee blow its wearer takes — 1 damage, and it never kills). Where they come from: **battle salvage** rolls affixes scaling with the danger skulls (☠ 35%/15% prefix/suffix up to ☠☠☠ 65%/35%), harder fields can yield **armorer's work** worth stripping onto your own harness, the settlement armorer's **good batch** (1 in 5 fittings) comes tempered, and a **reforge** carries the old affixes into the new steel — with a 1-in-4 chance the smith's best work adds a name of its own. The dead keep theirs: a grave snapshot carries its affixes, so a revenant comes back swinging the named blade she died holding, and the Gear Echo hands it on with its temper intact. And none of it is free: every affix has a power price wired into the v0.58 budget, on your side and theirs — elite foes at ☠☠+ can spend their top-up budget on named steel, and a company draped in it buys itself a proportionally harder war. Old saves need nothing: soldiers without the new fields read as unadorned and play exactly as before.

## v0.64 (2026-07-19) — No Work Rides In From a Border You Haven't Opened
v0.62 drew the line at the province: you start knowing only The March, and work is meant to keep to ground you've actually walked. The ordinary contract loop honored that — `genContracts` skips any region whose province you haven't opened. Two *special* postings did not.

The Quartermaster commissions and the hunted-stranger rescue both chose their region the same lazy way — the calmest region in the whole realm — with no check on whether you could reach it. And the realm's calmest ground is almost always the Crownseat, deep in Karsk Proper, so a green company's very first Quartermaster commission would plant its ⚑ across a border it had no road to cross. Over 200 fresh starts the mission spawned outside The March in **69% of them** — the frontier equivalent of being handed a job in a country you're not allowed to enter.

Both postings now carry the same gate the ordinary loop uses: they draw only from provinces you've opened. Before the reveal that means The March and nowhere else; cross a chokepoint and the newly-walked province becomes fair game like any other. The border holds both ways — it closes what you can't reach and opens what you can.

## v0.63 (2026-07-16) — The Whole Map, and the Moment You're Allowed to See It
v0.62 built a continent and then hid it: the map only ever drew the province you stood in, so the realm existed as seven chips in a strip and nothing else. This is the rebuild — **the entire world is drawn now**, all seven provinces on one sheet, and the reveal is a change of *frame* rather than a change of content.

Through Act I the view is cropped to the March, widened just enough that the neighbours' coastlines bleed off every edge where you can see them but never follow them. Then the King dies, Vell falls in the throne room, and the frame comes off: the map pulls back over 1.5 seconds to the whole of Vhal — **THE CINDERLANDS** above, **THE UNDERWAY** and **KARSK PROPER** and **THE BARROWLANDS** across the middle, **THE WESH REACH** and **THE THORNWOOD** below, and your March a small ringed square in the centre of it. Act I no longer ends the run; closing the chronicle there is now a choice you make, not one the game makes for you.

Fog became a three-rung ladder. Provinces bordering ground you've walked are **rumoured** — drawn in drained colour with their names legible — and word reaches you about them four times more often than about somewhere two crossings away. Everything else is a shape with `? ? ?` written on it. Rumour is stale and drifts by up to eight points; a garrison's report, or work you do on the border, is marked **seen** instead of **said**, because someone actually looked. New **Far Work** posts one contract at a time out of a province you've only heard of — fought on your own side of the crossing, paying 1.4×, and winning it buys true word of what's over there.

Under the hood the full continent costs **fewer** SVG nodes than v0.62's single province (791–933 against 950): the expensive part was never the hexes, it was a `<title>` and a click handler on each one. Non-focus provinces batch into one path per terrain, hex geometry is computed once, and the frame transition animates a wrapper rather than tweening the viewBox.

**Hardening.** A full adversarial audit of v0.62 turned up real damage, now fixed: `nearestSettlementHex` was reading province-local coordinates, so **every Blight horde in the game was frozen solid**; the weekly rot ran over all 31 regions from turn one and **swallowed the entire Barrowlands by week 10**, before the player was allowed to look at it; the Barrow Causeway joined two provinces that share no border, stamping its marker on the Treaty Gate's; the Act I barrow meeting could roll into a province you couldn't reach against a three-week deadline; the Blight-loss condition needed all 31 regions; deserters fled somewhere unreachable; and `hexDesc`/`hexTitle` crashed on realm-edge hexes the instant anything drew them. Migration is now guarded by sheet **shape** rather than a flag (a stripped flag used to turn the March into a 176-hex mountain slab), your save is backed up untouched before anything is rebuilt, and a failed load offers recovery instead of quietly starting a new company over your campaign.

## v0.62 (2026-07-16) — The Realm Opens: One March Among Seven
The camera pulls back. The March — the whole of Act I — turns out to be **one province of seven** on the continent of Vhal: Karsk Proper and its Crownseat, the Cinderlands where the Faith musters, the Underway's sealed dwarven gates, the Wesh Reach's smuggler coasts, the half-swallowed Barrowlands, and the Thornwood that has no towns at all. Thirty-one regions against Act I's six, on one continuous sheet the hordes and armies can cross.

**The realm exists from turn one — you just can't see it.** Provinces you have never walked are fogged: no hexes, no contracts, no truth. What you get instead is **rumour** — a carter's story, a drunk courier, word that arrives three weeks stale and drifted by up to eight points from the real number. The realm strip above the map shows each province and how old your information is, so you always know whether you're reading a fact or a story.

**Getting out is the whole problem.** Provinces are stitched together by eight named **chokepoints**, and each one is held by somebody who wants something: the Gate Road reads your letters (show Karsk standing, or buy papers that are almost genuine), the Deep Gate and the Treaty Gate charge tolls, the Barrow Causeway and the Rotting Weir are held by things that have to be fought through, and a couple of tracks are simply open because nobody has ever needed to guard them. Crossing a chokepoint for the first time is what opens a province — and only then does work start appearing on its board.

**Garrisons.** Leave a soldier holding a province and she sends true word every week instead of rumour, and grinds its Blight pressure down a little — but she cannot march while she does it. The twelve-soldier roster finally has to be *allocated*: the A-squad rides, the bench holds things.

Under the hood the map view windows onto the province you're standing in, so a world seven times larger still draws in about a millisecond — the same cost as the old six-region March. Existing campaigns migrate in place: your March is shifted into the middle of the continent with its terrain, blight, roads, settlements, agents, contracts and story markers exactly as you left them, and the other six provinces are built around it.

## v0.60 (2026-07-16) — Deeds & Name Levels: the Banneret and the Sworn
The first Realm Arc milestone: what happens past level 5. XP dies at veterancy — what comes after is earned by **Deeds**, ten earn-once acts detected from things the game already does (putting one of your own dead back in the ground, felling a Blight-Troll, bringing every charge home breathing, bleeding to the edge and walking back). Deeds are biography, not counters: they show on the roster card with the story attached, and most soldiers never earn enough to matter. Three deeds — **one of them hers alone** — and a town to hear them, and you can raise her banner.

**Level 6 — Banneret.** At a settlement, a ceremony: her deeds read out with their receipts, a bond-partner ties the first knot in the banner cord, and you choose the sword who kneels to it from three faces, each with a hook of her own ("owes the Undercrown a debt with interest", "buried a village and kept the bell-rope"). The sworn sword takes no muster slot — she is *hers, not yours* — and fights autonomously at her banneret's shoulder in a new **Retinue Step** between your turn and the enemy's, with a Guard/Loose stance. She earns no XP; she advances Green → Proven → Oathkept by surviving won fields at her side. When the banneret falls, her sword breaks or plants her feet over the body — and the swords who die beside her **rise with her**, by name and by face: *"Ysolt walks at her left hand still. 'Still Sworn' is not a title any more. It is a diagnosis."*

**Level 7 — Sworn.** Her name draws suitors. Oaths to the Banner, the Crown, or the Folk — offered by *her* history, not picked from a menu, with the perk **and** the strings printed before you click. The patron says exactly what it will ask ("The crown calls its sworn. It always does. Expect the rider."), and two weeks later it asks. Selling a body to the Conclave strains a Folk-sworn oath, and the rites screen warns you by name before you sell. At full strain she stands at the wagon-tongue and refuses to march — make it right, march one short, release her, or refuse her and make her Forsworn, which she wears on her card forever.

Every gift is a hook: sworn swords draw wages and eat, and they price into the enemy budget **unconditionally** — including a benched banneret's — so you can never promote your way into a cheaper fight.

## v0.59 (2026-07-16) — Difficulty Is Priced to Your Best, Not Your Choices
Follow-up to v0.58's correction from the field: the budget was reading the *deployed* squad's power, which quietly rewarded under-deploying — bring your B-team or a lone wounded soldier and the fight scaled down to match. That's backwards. Fielding a weak squad is a *strategic* decision, and it should be punished, not discounted. The budget now calibrates to the **strongest squad you *could* field** — the top `partyCap()` (4–6) soldiers in your roster by power — no matter who actually marches. Bench the A-team and the enemy is still priced to the A-team. (Current HP was never a factor either, so fielding the wounded was never a discount and still isn't.) The calibrated power is always ≥ any real deployment, so sub-optimal musters get harder, never easier. Verified: identical enemy budget whether you deploy your best six, your worst six, or one weakling.

## v0.58 (2026-07-16) — Power-Budget Encounters: Every Battle Prices Itself Off Your Company
The first slice of the Realm Arc roadmap. Enemy comps were static per danger rating — tuned for a fresh squad, so by level 3–4 the story, quartermaster, and escort battles (all on the weaker "flat" spawn path) had gone trivially easy while you kept growing. Now **every battle** — contracts, story set-pieces, ambushes, hordes — buys its enemies from a budget computed off your company's power (levels, weapon tier + mods, armor, feats). _(v0.59 refines the basis to your best possible muster rather than the squad actually deployed.)_ The danger skulls keep their meaning as *relative* difficulty: ☠ ≈ 0.5× your power (a day's work — comfortable, but it scales forever), ☠☠ ≈ 0.85× (earn your pay), ☠☠☠ ≈ 1.25× (the pressure test). Ratios are anchored so week-one battles are unchanged — the correction lands exactly where the flatness lived, from level 3 on. Count ceilings keep the skull identities legible (skirmish / warband / horde); budget the ceiling strands is spent making spawned foes *harder* — Veteran and Elite units with upgraded steel, capped per-unit so no husk becomes a god. Authored story comps always spawn whole, then reinforce with comp-consistent bodies (a bigger Coven is more husks, never a second Blight-Mage). Revenants and their retinues ride on top of the budget — the premium threat already scales itself. Measured: enemy power lands within 2% of target ratios at both fresh and maxed company strength, zero errors across ~500 spawn samples.

## v0.57 (2026-07-16) — Fog Hides Blight You Haven't Seen
Blight tiles were drawing their purple outline everywhere on the map — including across ground your squad had never laid eyes on — because the outline is a CSS `outline` (rendered outside the tile box), so neither the never-seen tile's black fill nor the explored-tile's dimming shadow covered it. The blight marker now respects fog of war: it shows only on tiles you can currently see or have already scouted, and dims along with the terrain on remembered ground. No more reading the blight map from the far dark corner your line-of-sight never reached.

## v0.56 (2026-07-16) — Revenants Come Back Stronger, and Not Alone
A revenant used to rise frozen at the level it died — so a soldier you lost early came back as a puny recruit against a company that had since grown, undercutting the whole "you will fight everyone you fail to protect" premise. Now a revenant **scales up to your company**: it comes back at roughly **+2 levels above your highest soldier** (and higher still each time the Conclave has improved her), grafting HP, skill, damage, and armor per level beyond its death-snapshot, gaining **Double Strike** at veterancy if it was a martial class, and filling out its old build along the class branch it favored in life. And it no longer walks alone — every revenant now leads a **Revenant Retinue**, its own pod detachment of 2–4 buffed risen dead (a Dread Graveguard bulwark, greataxe Husks, a Hound outrider on the deeper retinues), mustered around it and coordinating as a unit. The battle-start callout now reads the scaled threat: *"Level 6 now, grown past what you buried… 3 of the risen march at her back."*

## v0.55 (2026-07-16) — Enemy AI: Pathing Around Barriers & Dropping Unreachable Targets
Enemies used to steer by straight-line distance, so a wall, river, or ruin between them and their target would trap them — they'd shuffle into the barrier and waste the round, and two foes could sit stuck behind a wall the whole fight. The AI now navigates on a real **BFS distance field** that respects walls, cliffs, chasms and impassable ground (and refuses to cut diagonally through a wall's corner), so it routes *around* obstacles toward whatever it's chasing. And it no longer fixates: if the assigned target is walled off — or so far around a detour that something else is already in reach — the enemy **switches to the easier, closer target**. In practice a foe standing next to one of your soldiers, with its real objective sealed behind rubble, now just kills the soldier instead of pacing at the wall. Patrols and investigators use the same pathing, so they detour around terrain instead of stalling on it.

## v0.54 (2026-07-16) — Level-up label hotfix
The branch tags on the level-up screen were showing their raw `<span>` markup as text (the modal escaped the whole label). Modal buttons can now carry a styled HTML label while everything else stays escaped, so the **BATTLEMASTER / CRITKNIGHT / …** chips render as intended.

## v0.53 (2026-07-16) — Class Build-Trees
Every class now levels down one of two branches (or splashes a utility). At each veterancy you're offered **one feat from each branch + one utility**, labelled, with prerequisites gating the deeper feats — so you climb toward a signature payoff on purpose. Every old feat is preserved, and the level-5 capstone forks by build where it matters.

- **Fighter** — *Battlemaster* (Riposte → Disarm → Trip: counter the whiff, weaken the heavy blow, sweep them off their feet) vs *Critknight* (Keen Edge → Deep Cut → Killing Blow: crits that bite past armor and rip a bonus strike).
- **Ranger** — *Harrier* (Sure-Foot, Harrier, Windrunner: ignore rough ground, dodge on the move, loose a second arrow after you reposition) vs *Sharpshooter* (Marksman, Take Aim: a guaranteed critical aimed shot).
- **Cleric** — *Aegis* (Vigil auto-mend, Bulwark of Faith armor ward) vs *Radiance* (Blessed Edge & Smite; **Zealot** turns the capstone into **Battle Hymn** — bless the whole line — instead of Healing Aura).
- **Ash Acolyte** — *Pyre-Caller* (Ember-Veins, Blight-Reach, Pyre-Heart: the ranged glass cannon — bigger blightfire that **sears you** and stacks corruption each cast, but chains on a kill) vs *Vein-Dancer* (Serrated, Blood-High: a melee **crit** blade-dancer that drinks life back; **Serrated** turns the capstone into **Marrow Reap** — crit every foe around you — instead of Blight Storm).
- **Shade** — *Assassin* (Assassinate: crit a reeling foe) vs *Evasion* (Elusive: harder to hit when you move).

New under the hood: a crit system (chance-based and guaranteed aimed shots, capped), Ash-Acolyte burnout, and reactive Riposte. Designed and adversarially reviewed by a multi-agent pass; a mid-fight level-up now survives a reload.

## v0.52 (2026-07-15) — Subtler Move Tiles & More Vertical Scroll Room
Battle-camera and readability.

**Move/dash tile outlines are much subtler.** The blue (move) and gold (dash) grids were loud enough to wash out the terrain; their outlines are now ~60% more transparent, so they read as a quiet indicator and you can see the ground underneath.

**More vertical scroll room, and the top stops clipping under the HUD.** Zoomed in, the map's top rows could jam under the roster with nowhere to scroll, and zooming with the +/- buttons made it worse. The +/- zoom now pivots around the clear band between the panels (not the raw screen centre), and there's far more black margin to scroll into — you can pull any edge well clear of the HUD.

## v0.51 (2026-07-15) — Charges on Solid Ground & the Maren-Proof Fix

**Charges no longer spawn adrift in a chasm or a lake.** On maps with a chasm or deep water through the middle, "Protect the Charges" (and the "seize this point" objective) used to drop the villagers/wagons on a single grass tile ringed by impassable void. They now land on solid, reachable ground near the centre — verified across dozens of chasm and water maps.

**The main-quest RNG wall is gone.** "Bring Maren proof — win purge or delve contracts to intercept Conclave letters" advanced on only a flat 35% chance per win, with no pity, so an unlucky company could sit on it for many weeks. The odds now climb with every purge/delve win *and* with how deep into the war you are: early game keeps the ~35% first-try flavour, but by the late weeks the letters surface at ~75%+ on the next win and are guaranteed shortly after. (There was never a time limit on this stage — it was recoverable all along, just badly gated.)

_(The mire darkening tried in v0.50 is reverted — back to the dark muck.)_

_On the ash-haze bow question: an enemy two diagonal squares away is at shooting distance 2 (diagonals count as 1 for line-of-fire, unlike the 1.5 they cost to walk), which is inside the ash-haze range of 3 — so it is in range. If a shot isn't offered, it's because that soldier has already spent their action (the readout shows "Action —") or something breaks line of sight._

## v0.49 (2026-07-15) — Framed Map, Actions Dropdown & Paced Enemy Turns
Battle-UI feel.

**The map is framed, not jammed.** The battlefield now fits into the clear band between the top bar and the action bar, so there's a proper buffer of black above and below it — the top and bottom edges are always reachable instead of hiding under the HUD.

**Actions are a dropdown.** The row of spell/graft buttons is gone; there's a single **✦ Actions ▾** that opens a menu of everything the soldier can do (spells, grafts, brace). And once a soldier has moved or struck, a **Next ▶** button appears right after the scout eye, so advancing to the next soldier is a single tap where your thumb already is.

**Enemy turns breathe.** After each enemy finishes its move or attack, the camera now holds on it for about a second — long enough to read what happened — before focus jumps to the next one. No more instant, hard-to-follow enemy phase.

## v0.48 (2026-07-14) — Battles Survive a Reload, Enemy Hit FX & Mobile Portrait Fix
Mobile robustness and combat feedback.

**Your fight is no longer lost on a rotate or refresh.** A battle was never written to the save, so when a mobile browser reloaded the page on an orientation change (they do this under memory pressure), the whole fight vanished — and re-entering felt like your party's turn had reset. Battles are now stashed when the page is hidden or unloaded and resumed exactly where they stood on the next open — same round, same positions, same actions spent (the map dimensions ride along, and the enemy AI is re-kicked if it was mid-phase).

**Enemy hits animate now.** Enemy attacks were queuing their arrows, damage counters and "dodged/blocked" tags, but a double-redraw in the enemy turn wiped them before they drew. They're now deferred to draw on the settled frame — you'll see the arrow fly, the number pop, and the miss register, for foes as well as your own soldiers (spell effects included).

**Portrait loads correctly the first time.** On some phones the map fit to a not-yet-settled viewport on first paint and only corrected after flipping to landscape and back. A viewport observer now re-fits the moment the real size is known (and on URL-bar show/hide), so the battlefield frames correctly from the start.

**Also:** the "Next" button now consistently skips soldiers with less than a full step of movement left (matching the Move-0 rule).

## v0.47 (2026-07-14) — Everyone Walks, Spell FX & Combat-Clarity Fixes
A polish pass on motion, feedback, and clarity.

**Enemies walk too.** The glide now works for the enemy AI, not just your soldiers — a rendering quirk (enemy moves fire two redraws back-to-back) was cancelling their animation. Walkers also ride **above** the ground and elevation tiles for the whole step, so they never disappear behind a wall or slope mid-move.

**Every spell has its own animation.** Ashfire hurls a fiery orb; blightbolt a violet one; Bone Spears erupt as a starburst of shards; Blight Storm and War-Cry roll out expanding shockwaves; Healing Aura blooms a green ring with rising motes; Smoke Bomb puffs a grey cloud; Sanctuary, Protection, Ashen Ward and Rally each settle a coloured ward-ring onto their target (gold / steel / violet / green). Cleave and Shield Bash land with an impact ring.

**Combat-clarity fixes.**
- **Hit % is hidden once a soldier has no action left** — no more phantom to-hit numbers on a soldier who can't strike.
- **Second attacks stay locked** until the level-5 Double Strike: a soldier who has moved, or who isn't yet level 5, can never swing twice (verified).
- **No more dead stops on a fraction of a step.** A soldier with less than one full point of movement left now reads **Move 0**, shows no move tiles, and the "Next" button skips them instead of stranding you on a soldier who can't do anything.

**A frame of black around the map.** You can now scroll a little past the map edge, so the corners are easy to bring into view instead of being pinned against the screen edge.

## v0.46 (2026-07-14) — Walking Tokens, Solid-Filling Walls & Cleaner Ground
Battlefield feel and legibility.

**Soldiers and enemies walk now.** When a unit changes tiles it glides from its old square to its new one instead of teleporting — a short, distance-scaled slide (a two-tile step is quicker than a long dash). Works for your soldiers and the enemy alike, at any zoom.

**Walls fill in solid.** Wall autotiling was reworked: any 2×2 or larger chunk of wall now fills with packed rubble in a mid gravel tone, framed by coursed stone and weathered merlons only on the *outer* exposed edges. Blocks read as solid ruined masonry instead of a ring of hollow frames, and adjacent walls merge seamlessly with no internal seams.

**Cleaner ground.** Removed the checkerboard tint on ground tiles and softened the per-tile grime so open terrain reads as one cohesive surface rather than a grid of squares.

**Movement colour cue.** Once a soldier has spent its action — dashed, attacked, or cast — its remaining movement tiles now show **gold** instead of blue, so you can tell at a glance that moving there won't cost an action you no longer have.

## v0.45 (2026-07-14) — Top-Down Sprites, Contiguous Walls & the Ash-Acolyte Capstone
A visual overhaul of the battlefield, plus a new endgame spell.

**Soldiers are now top-down sprites.** The front-facing portrait busts are gone from the battle map. Each class is drawn from a high angle — crown of the head, shoulders, gear projected onto the ground — grittier and more legible in the tactical view: the **fighter's** kite shield, sword and steel helm; the **ranger's** hood and longbow arc; the **cleric's** white cross-tabard and mace; the **acolyte's** hood, blight-veined robe and floating ashfire; the **shade's** twin daggers. The commander still flies the banner. (The pre-battle roster keeps the face portraits, so you always know *who* you're mustering.)

**Ruin and fortress walls connect.** Wall tiles now autotile — an adjacent wall makes the masonry join, so ruins read as continuous fortifications instead of scattered blocks. Each wall shows the coursed outer stone, packed-rubble core, and weathered parapet merlons (some crumbled away) of a top-down rampart. Runs, corners, T-junctions and broken sections all form correctly.

**Blight Storm — Ash-Acolyte level-5 capstone.** A 3×3 blight-nova hurled at range 5. Every enemy caught takes 5–8 damage that **ignores armor**, and the ground itself festers into blight. Once per battle, +1 corruption — the acolyte's answer to a clustered enemy line.

## v0.44 (2026-07-14) — Double Strike as a Choice, Cleric Kit, QM Economy & Polish
A batch of fixes and reworks.

**Double Strike is now a real decision.** A level-5 martial (fighter, ranger, shade) no longer just swings twice automatically. You may strike twice **only if you haven't moved** — plant your feet for two blows, and you can't reposition after. Move, and you get a single attack. Strike once and you can still move (forgoing the second). Rangers double-shoot the same way. It's the honest trade-off: two attacks, or move and one.

**Cleric spellbook reworked.** Sanctuary and Ward are now distinct: **Sanctuary** shelters an ally so *no enemy can attack them* until your next turn (it does not stack with the Ashen Ward's +armor). **Protection** is a new cleric blessing — +1 armor to an ally for the rest of the battle. The old team-heal is now **Healing Aura**, a level-5 cleric capstone (heal all allies nearby). Every level-up now names the capstone you unlock.

**Quartermaster economy fixed.** Rescuing the Quartermaster no longer hands you a free squad slot — it *opens the baggage train*: after that you can **pay** for a fifth sword (100c) and a sixth (200c), and lay in one-time supplies. **Consumables (kits, horns) are locked until the Quartermaster is rescued.**

**Elevation gained its low end.** The z-level engine now has **shallows (z−1)** and **pits (z−2)** below ground level — wadeable fens, deep quarry floors, sinkholes — reached down the same one-level slopes.

**Cleaner map.** Removed the gridlines (the move/attack tile outlines are enough), and the battle action bar now scrolls horizontally on every screen so nothing hangs off the edge.

## v0.43 (2026-07-14) — Z-Levels: Slopes & Cliffs
Elevation is now a real, Dwarf-Fortress-style z-level system rather than a flat modifier. Every tile sits at a discrete height, and the difference between neighbours decides how you move:

- **Level (Δ0)** — flat ground, normal cost.
- **One level (Δ1) = a slope.** You can walk it, but crossing that threshold costs the extra movement.
- **Two or more (Δ2+) = a cliff.** Impassable on foot — you path around it, climb a ramp, or get shoved off it.

Terrain now builds in these steps. **Stepped hills and crags** rise z1→2→3 as walkable slopes (the ritual field's shrine now sits atop a proper climbable crag; ruined keeps are sometimes fortified heights). **Bluffs and mesas** stand with sheer cliff sides and a single ramp up — high ground you have to earn. The quarry's terraces, the causeway, and the pit all obey the same rules.

The map reads the terrain for you: higher ground catches light, low ground sinks into shadow, each terrace edge shows a lit lip and a shadow, and **cliff faces are drawn as thick dark drops**. Inspect any tile to see its z-level and which sides are slopes vs cliffs.

Height still helps in a fight — attacking downhill hits harder, archers see and shoot farther from high ground, and a hill blocks line of sight past it. And a **shield-bash can now shove an enemy off a cliff** for a hard fall (heavy damage; a chasm is still an outright kill). Every generated map was checked to remain fully traversable.

## v0.42 (2026-07-14) — Mobile Battle UI Pass
The immersive battle HUD was built desktop-first; this pass makes it right on a phone.

**Portrait phones** get a proper stacked layout instead of overlapping desktop corners:
- A slim single-line title bar (contract · round · objective) with the **☰ Log** button beside it.
- The squad roster becomes a horizontal, swipeable strip below the title.
- The field log opens as a full-width sheet under the roster (not a cramped corner box).
- The bottom is a clean stack — a compact soldier card (no wall of instructions), the move/action readout, then a swipeable action row with **End Turn pinned to the left so it's always in reach** and Retreat tucked at the far end.
- Zoom ＋/－ moved to the right edge, mid-screen, at a thumb-friendly 44px.

**Landscape phones** keep the desktop corners but drop the verbose hint and tighten the cards so nothing overflows or collides on a short screen.

Also fixed touch-scrolling on the roster and action strips (the map's gesture-capture had been swallowing it), and confirmed tap-to-select, tap-to-move, and the log toggle all work by touch. Desktop is unchanged.

## v0.41 (2026-07-13) — Grimdark Company: Class Character Tokens
Your soldiers no longer read as interchangeable faces on the board. Each is now a **class-distinct grimdark figure** — their own face framed in the armour, helm/hood, and weapon of their calling:

- **Fighter** — steel plate, red surcoat, a great-helm, sword and kite shield.
- **Ranger** — a green hood and cloak, longbow at the ready.
- **Cleric** — chainmail coif and a white tabard marked with a red cross, mace in hand.
- **Ash Acolyte** — dark ashen robes shot through with blight-violet, a hood, and a coil of ashfire.
- **Underkingdom Shade** — black hood and leathers, twin daggers.
- **Commander** — whatever their class, they carry a tattered banner over the shoulder.
- **Revenants** rise as a corrupted version of exactly what they were — same kit, violet glow, dead-eyed.

They read by silhouette and colour when zoomed out and by detail when you zoom in, and the same figure now heads the unit card. Individual faces are preserved inside the armour.

## v0.40 (2026-07-13) — Immersive Battle Map: Pan, Zoom, Floating HUD
The scrolling grid-in-a-box is gone. The battlefield now fills the screen and everything else floats over it.

- **Pan & zoom.** Drag to pan, scroll-wheel or pinch to zoom, or use the ＋ / － buttons. The map opens framed to fit the whole field and follows whichever soldier's turn it is; once you take the camera, it's yours.
- **Floating HUD.** Contract/round/objective sit top-left, your squad roster top-right, the selected soldier's card bottom-left, and the action bar bottom-center — all as translucent overlays on the map.
- **Field log minimized.** The log is hidden by default behind a **☰ Log** button; pop it open when you want the play-by-play, close it to see the field.
- **"Next ▶" button.** Jumps to the next soldier who still has a move or action left, and greys out once the whole squad is spent — quick to run your turn without hunting the roster.
- **Rain now bites.** Rain shaves 1 off ranged range (bows and thrown weapons), where before it was pure atmosphere. Fog and ash-haze still cap range harder.

Works on desktop and phone (pinch-zoom, compact mobile HUD).

## v0.39 (2026-07-13) — Graphics Depth: Atmosphere & Built Ruins
A cinematic pass to bring the battlefields closer to grimdark tabletop art.

**Vignette.** The viewport is now framed in darkness — edges fall off to shadow, drawing the eye to the fight. It stays fixed as the map scrolls.

**Weather you can feel.** Fog and ash-haze, which used to share one generic veil, now read as their own thing: fog drifts in pale banks; ash-haze hangs warm and brown with embers sifting down. And a new **rain** — diagonal streaks sweeping the field — falls on some clear-weather maps. Rain is pure atmosphere (no combat penalty); fog and ash-haze still cap sight and bowshot as before.

**Built ruins, not icons.** The stone tiles were redrawn to read as made things: **walls** are broken courses of dressed masonry with mortar lines and stones fallen at their feet; **columns** are fluted drums with capitals; **standing stones** are weathered, cracked, moss-flecked; **bridges** are heavy timber decking; **boulders** got naturalistic shading. Corrupted ground carries a faint violet edge.

## v0.38 (2026-07-13) — Hazard Maps: Spreading Blight & Killing Falls
Two more tactically distinct battlegrounds, each with a hazard that reshapes the fight.

- **The Blight-Menhir Field** — the map itself turns against you. Cracked standing stones seed a corruption that **spreads across the ground every round**, searing anyone who ends a turn on it (2 damage) and steadily swallowing your safe footing. The menhirs are attackable: **crack them and the creep halts** — but the ground you've already lost stays lost. Race to kill the enemy, or spend blows silencing the stones. A clock you can fight.
- **The Cliffs** — narrow ledges above a sheer **chasm**. It's a brutal funnel: cross the land-bridges or take the long way round the ends, with archers duelling across the gap. And a **shield-bash lands a foe over the edge — a clean kill, gone into the dark.** (It cuts both ways: mind your own footing near a drop.)

New terrain: **chasm** — impassable, but you can see and shoot across it, and a shove sends you over.

Also hardened the connectivity guarantee: the whole battlefield is now verified as one walkable component (a stray unit sealed in a wall-pocket gets pulled to reachable ground), checked across 120 generations of all 13 map types.

## v0.37 (2026-07-13) — Four Tactically Distinct Battlegrounds
Four new map types, each built around a genuinely different tactical problem, plus a new terrain: **mire** — soft ground that's passable but slow (costs double to cross).

- **The Causeway** — a raised stone road cutting through a drowned fen. The road is the fast, dry, high-ground chokepoint; the flanks are slow mire and black pools. Take the causeway or slog through the muck the long way.
- **The Fever Marsh** — broad slow mire from edge to edge, strung with black pools and reed beds, broken only by a few dry hummocks. Safe, fast footing is the scarce resource; who holds the hummocks holds the fight.
- **The Quarry** — a terraced stone pit: a high spoil-rim rings a floor that steps *down* through levels. Each level change costs movement, the rim commands the pit, and boulders and cut stone give cover. Vertical fighting.
- **The Boulder Field** — open killing ground broken by boulder cover-islands and low ruined walls. Cover is scarce and precious; a ranged-duel map where positioning between the rocks decides it.

New maps roll into the pool automatically (marshes and causeways in wet country, quarries in the hills, boulder fields anywhere). Every one is guaranteed reachable and was verified across 70+ generations with clean AI battles.

## v0.36 (2026-07-13) — Grimdark Ground: Texture, Debris, Cover
The battlefields were clean and barren between their centerpieces. Now they're grimed and lived-in.

**Textured ground.** Open ground is no longer a flat colour swatch — every tile gets procedural mud, dirt speckle, and grime, so the earth reads as trodden and filthy. The palette went muddier and darker overall.

**Ambient debris.** Non-blocking clutter now dresses the ground, themed to each map: bones and skulls, broken planks, mud puddles, blood stains, scattered rocks, marsh reeds, ferns and stumps in the woods, and — in the pillaged hamlets — barrels, crates, cart wheels, and gore. Purely visual; it doesn't change how anyone moves or fights.

**More honest cover.** Each map now scatters extra passable brush, a few trees, and the odd boulder in sensible places, so there's more to fight around without clogging the travel lanes. The thematic centerpieces (river, fort, hilltop, well) are untouched.

**Every battle winnable.** Added a connectivity guarantee: the game now checks that the company can actually walk to every enemy, and drags any foe stranded behind sealed walls out to reachable ground. (This also clears the way for the walled map types coming next.)

## v0.35 (2026-07-13) — Cinematic Battlegrounds + Diagonal Movement
A battle-map overhaul plus a movement upgrade.

**Bigger, square maps.** Battlefields are now roughly square (~20–26 per side) instead of short-and-wide — a proper arena with room to maneuver.

**Muster on a random edge.** The company no longer always starts on the left. On open battles (slay/hunt) you deploy on a random edge — a corner or the middle of some side — and the enemy pods deploy in the quarter farthest from wherever you landed. Directional missions (escort a wagon, guard charges, seize a point) still start you on the west edge with your objective.

**Cohesive battlegrounds with a centerpiece.** Maps are built around one honest feature and clear lanes rather than scattered noise: a **river** with two bridges, the walled **ruins of an old fort** (rubble walls, corner columns, a raised keep) with gate gaps, a **hilltop** ringed with standing stones, a mountain **pass**, dense **woods** around a central clearing, or a pillaged **hamlet** of ruined houses around a well. Cover comes in clean clumps, so travel lanes read clearly.

**Plateaus.** Elevated ground now plateaus properly: stepping up onto it costs one extra movement at the single-tile slope edge, and the flat top is normal-cost ground you can cross freely (and it can hold its own terrain). No more paying a climb tax on every tile of a hill. High ground is drawn more legibly, too.

**Diagonals cost 1.5.** Movement is now 8-directional — a diagonal step costs 1.5 movement (an orthogonal step still costs 1), so your reach forms an octagon. You can't cut a diagonal corner between two solid walls, and melee now strikes any of the 8 neighbors (diagonals included), so standing corner-to-corner is a real engagement. Enemies use it too, closing the distance on the diagonal instead of the long way round.

## v0.34 (2026-07-13) — Enemies Double-Move to Close (When They Have a Reason)
Corrects the previous turn's over-caution. Enemies now **can** double-move — a melee foe that's engaged or pursuing but can't reach anyone this turn spends its turn on a **second move** to close the gap (a dash, like the player's, no attack after). It only happens when they have a reason: it's gated to the combat body, so a foe that's **on patrol never double-moves**, and a foe that can already reach an attack just moves and strikes. Patrols are back to **full-speed** wandering (the earlier gentle-cap was a mistake). Net effect: distant enemies commit and run you down once they're onto you, instead of ambling one move at a time — but unaware patrols still move at a normal, non-aggressive pace.

## v0.33 (2026-07-13) — Softer Move Tiles, Cleaner Scout Mode, Gentler Patrols
Polish + an AI check.
- **Softer movement outlines.** The blue (move) and gold (dash) tile rings are now more transparent for a lighter touch, and the **gold ring is solid** like the blue rather than dashed — the two are distinguished by colour, not line style.
- **Scout mode hides the action outlines.** With the 👁 inspect toggle on, the blue/gold move rings and the red attack markers disappear, so it's obvious that tapping a square only reads it — it won't move or attack.
- **Enemies don't double-move — confirmed, and patrols now idle.** Checked: enemies never dash (they use a single movement budget, never move twice), and protect/caravan missions correctly field enemies that pursue the objective. But patrolling squads were wandering at *full* speed, which read as purposeful. **Unaware patrols now wander gently (a capped idle drift)**; full-speed movement is reserved for a charge (once they've spotted you) or an alerted search.

## v0.32 (2026-07-13) — Movement-Color Fix & Honest Bow Range
Two follow-ups to the squad-tactics rework.
- **Once your action is spent, movement stays gold.** Previously, if you dashed (spending your action to move into the gold tiles) and had movement left over, the remaining tiles reverted to blue — implying you could still act. They now stay **gold** whenever the action is gone (from a dash or an attack), so the color always tells the truth: blue = you'll keep your action, gold = your action is/was spent.
- **The bow "range 6" now reads honestly.** The archer's range was never wired to movement — it's line-of-sight and weather. Two clarity fixes: (1) **fog and ash-haze cap ranged attacks to 3**, and the unit card now says so — e.g. "range 6 (3 in this fog)"; (2) an enemy that's **in range but behind a tree/hill** (visible because a frontline soldier spotted it, but with no clear line from your archer) is now flagged with a dashed red outline and an "IN RANGE but no line of sight — move for a clear shot" tooltip, instead of just looking un-shootable. High ground shows its "+1 on high ground" bonus too.

## v0.31 (2026-07-13) — Squad Tactics: One Player Turn, Split Movement
A ground-up rework of the tactical layer into proper squad tactics, plus a difficulty tightening.
- **One Player Phase, then the Enemy Phase.** Individual initiative is gone. On your turn you command **your whole company in any order you choose** — tap a soldier (on the map or in the roster strip up top) to make them active, move/act them, switch to another, come back. Move the soldiers on the outside first to clear a lane for the one boxed in. When you're done, **End Turn** and the whole enemy line moves.
- **Movement is a pool you spend around your action.** Each soldier has movement points and one action. **Blue tiles** are reachable with your remaining movement and keep your action free; **gold-dashed tiles** are reachable only by dashing (which spends your action). Crucially, movement **splits around your action** — with Speed 3 you can move two tiles, strike, then move the last tile. Move, attack, move.
- **Skirmisher** now refreshes your movement to a full budget (+1) after you attack — strike and fade, in the new economy.
- **No more easy-XP farming.** Danger-1 contracts dry up by **week 4** (a green company gets three weeks to blood itself on the frontier, then the war moves on and the softest work available is danger 2).

Verified end-to-end and run through a multi-agent adversarial review (turn engine, movement, control, status timing, stale-reference sweep) — no softlocks; three confirmed issues fixed (roster-tap selection, brace-while-aiming, ability fog-of-war guard).

## v0.30 (2026-07-13) — Milestone Hardening (Adversarial Review Fixes)
A multi-agent adversarial review of the v0.26–v0.29 milestone surfaced five confirmed bugs, all fixed here:
- **(major) Raising the dead no longer restarts the round.** The Blight-Mage's and Blight-Sorcerer's raise called `buildQueue()` mid-turn, which reset the initiative index and cleared everyone's move/action flags — replaying the round and handing bonus turns to both sides. The raised unit now simply joins the tail of the current round. (This was a latent bug in the mage since v0.17, caught because the new sorcerer reproduced the pattern.)
- **(minor) Set-piece elites stay off the easy contracts.** The new Conclave Circle (Blight-Sorcerer) and Blight Warhost (Blight-Troll) doctrines now require danger 2+, so they never spawn on the deliberately-safe danger-1 frontier fight.
- **(minor) Cleave kills count.** A kill via the Cleave ability now credits Reaper stacks and the battle-kill tally, like any other kill.
- **(minor) No unlock from a failed rescue.** Quartermaster commission rewards (party/armour) are no longer granted if the protect/escort charges all died.
- **(minor) The frontier floor respects fixed contracts.** The danger-1 guarantee no longer overwrites the pay/danger of a Quartermaster, Cinderling, or story contract — it clamps a plain contract instead.

## v0.29 (2026-07-13) — The Cinderling: a Rare Underkingdom Recruit
Sometimes, from **week 4 on**, a rumor surfaces (rare, ~7%/week): a stranger who "moves by ashfall and smoke" is cornered by grey riders. Take **The Hunted Stranger** contract and an **Underkingdom Shade** fights at your side as a guest you control — and if they're **alive when you win**, they join the company for good. Lose, retreat, or let them fall, and they're gone (a guest leaves no grave).

The Shade is a new class — a glass skirmisher (high SKL/SPD, thin HP/armour, **no Ash graft, no corruption**): the anti-Conclave craft to the Ash Acolyte's bargain. Their kit:
- **☁ Smoke Bomb** (starter, once/battle): drop a choking cloud — enemies within 2 are **blinded (−10 to hit)** until their next turn.
- **Underkingdom Garrote**: **+15 hit and +2 damage** against an **isolated** target (no ally adjacent to it) — punishing anyone who strays from the line.
- Plus Skirmisher/Fleet/Duelist/Executioner from level-ups, and (being martial) **Double Strike at level 5**.

Only surfaces when you have room in the company (roster < 12).

## v0.28 (2026-07-13) — A Bigger Company & Earned Upgrades
Progression is less "pay coin, get stronger" and more "do the work, unlock the capability."
- **Bigger company.** The roster cap is now **12** (was 6), so you can keep a bench — rotate the wounded out, hold reserves against your own rising dead. You still **muster at most 6** to any single battle.
- **Weapon & armour upgrades are unlocked, not assumed.** Reforging weapons and fitting armour start **locked**. Recover the **Blacksmith's Anvil** (a ruin-forge you seize) to unlock reforging, and the **Armorsmith's Tools** (a stranded wagon you escort home) to unlock fitting — both posted as **Quartermaster commissions** you take like any contract. Soldier cards show 🔒 chips until you've earned each. (Existing campaigns are grandfathered — you don't lose access mid-run.)
- **Party size comes from a rescue, not a purchase.** The +1-field upgrades are gone from the coin shop; instead, **Rescue the Quartermaster** on a protect-the-convoy commission to widen your battle line (up to the field cap of 6). The Quartermaster panel now splits into mission **Commissions** and coin **Supplies**.
- **Ash grafts only where the Blight is.** Relic grafts were dropping on any purge/delve/reclaim — including clean, low-pressure frontier jobs. Now they only appear where the Blight actually bites: swallowed or high-pressure regions, blighted ground, or burn/reconsecrate objectives. Steel companies stay Steel unless they go looking in the dark.

## v0.27 (2026-07-13) — Double Strike & Cleave-as-a-Choice
Two combat-depth changes.
- **Martial capstone — Double Strike.** At **level 5**, Fighters and Rangers strike **twice** on a basic attack (two independent hit/damage rolls — a Ranger looses two arrows). It kicks in mid-battle the moment they ding 5, and it never wastes the second swing on an already-dead target. Clerics (support/heal) and Ash Acolytes (casters) are excluded by design. The soldier's battle card shows a **⚔ Double Strike** flag.
- **Cleave is now a decision, not a freebie.** Axes/great-axes/halberds no longer auto-splash into a neighbour on every hit. Instead they get a **🪓 Cleave** ability: strike your target for **reduced** damage and carry the blow into one enemy standing adjacent to it — you choose the trade of single-target power for hitting two. A plain attack is clean single-target. (Enemies lost their free auto-cleave in the bargain, which the v0.26 escalation more than makes up for.)

## v0.26 (2026-07-13) — The World Hardens: Time-Based Escalation & New Blight Horrors
Mid/late game was flattening out — danger 2 and 3 felt only mildly worse than 1, and easy contracts vanished by week 5. This makes the world escalate on a clock, not just on region pressure.
- **World tier** rises every ~3 weeks (`worldTier()` = floor(week/3)). It's the new difficulty heartbeat, independent of where you fight.
- **Randomized enemy upgrades over time.** Each spawned foe rolls tier-gated buffs whose odds ramp the deeper you are: husks become **Ironbound** (+armor) then **Bloated** (+HP); brigands/cutthroats/deserters carry upgraded weapons and turn **Hardened**; graveguards become **Dread**; blight-mages become **Elders**. By tier 3 a "Veteran Ironbound Husk" can pack 23 HP against the 10 it started at — the power creep is deliberate, so your levelled heroes keep meeting a rising floor.
- **Elites scale with tier too.** Pods reach their full 4-unit comps mid-game, and the promoted elite's buff grows with the tier (Veteran → Elite).
- **Two new enemies, gated to tier 2+ (≈week 6+):** the **Blight-Sorcerer** — an offensive caster that erupts an armor-ignoring **blight nova** when two of your soldiers cluster, raises **graveguards** (not mere husks), and snipes with a longer, harder blightlance; and the **Blight-Troll** — a 34-HP bruiser that **regenerates 4 HP every round**, so you have to burst it down, not chip it. They ride in two new pod doctrines, the **Conclave Circle** and the **Blight Warhost**, still capped to one set-piece pod per battle.
- **Frontier floor:** there's now always at least one danger-1 contract open on the softest region you still hold, so a green company always has somewhere to blood itself — the rest of the map keeps escalating around it.

## v0.25 (2026-07-13) — Every Ability Usable, Skirmisher Fixed, Terrain Inspector
Three combat-clarity fixes.
- **Multiple abilities are all usable now.** The action bar only ever showed one ability button (the highest-priority one), so a soldier who knew, say, both Sanctuary and an Ash graft could only reach the Ash one — the heal was stranded. It now shows **one button per ability**; you still get one action a turn, but you choose which. Toggle the ability you want, or press F for the first.
- **Skirmisher no longer costs you mobility.** The old "free step" was a single tile *and it overrode your normal move* — so attacking first with a Skirmisher gave you **less** reach than a plain soldier. It's now a proper **full move at +1 speed** after you attack (even if you already moved) — strike and fade, the way it should read.
- **New terrain inspector (👁).** There was no way to see what a square actually did. A new eyeball toggle in the action bar turns on inspect mode: tap any square to read its **terrain effects** — cover values, movement cost, line-of-sight blocking, blight damage, high/low-ground bonuses — and, if occupied, the **occupant's stats** (visible units only; fog still hides the unseen). Works on any turn; the inspected tile is highlighted.

## v0.24 (2026-07-13) — Initiative Tracker Respects Fog of War
The turn-order strip listed *every* unit by name — including enemy squads you hadn't spotted yet, spoiling what waited in the fog. It now applies the same fog gate as the map: an enemy only appears in the tracker once it's in your line of sight. Your soldiers and any discovered foes show; undiscovered pods stay off the strip until a scout catches sight of them, then they populate in real time. No count, no names, no free intel.

## v0.23 (2026-07-13) — Nest Births 3× Rarer
Cut the Blight-nest birth-rate to a third across every difficulty. It still scales with the skulls, just far slower now: **danger 3 every 3rd round** (was every round), **danger 2 every 6th**, **danger 1 every 9th**. Burning the nest is about closing on it, not out-attriting an endless tide.

## v0.22 (2026-07-13) — Blight-Nest Birth-Rate Scales with Danger
On "Burn the Nest" contracts the nest disgorged a fresh husk/hound **every single round** regardless of the skull rating, which made even a 1-skull burn a grind against an endless tide. The birth-rate now tracks difficulty: **danger 3 still births every round** (the old rate, kept as the ceiling), **danger 2 every 2nd round, danger 1 every 3rd**. Same 7-mobile field cap and same "it won't stop until it burns" win condition — you just aren't drowned on the easy ones while you close on the nest. (Battle now carries its `danger` so objectives can scale off it.)

## v0.21 (2026-07-13) — Pod Count Tracks the Skulls (Honest Danger)
The pod count now matches the danger rating on the tin. It was fixed at **danger + 1** (a 1-skull fight *always* fielded 2 pods, a 2-skull always 3), so an "easy" 1-skull contract could put 5-6 bodies on the field. Now it's a **range that tracks the skulls: N skulls → N or N+1 pods** — danger 1 → **1–2** (often just a single pod of 2-3 foes), danger 2 → **2–3**, danger 3 → **3–4**. The Scout Report preview shows the range to match. The other half of "why did my 1-skull fight have seven enemies": a **revenant** — your own risen dead — is injected into ~72% of fights in a region where it walks, and it carries a full soldier's build, a real threat the skull count never showed. That's now **telegraphed on the contract** ("⚰ Your dead walks {region} — it may rise into this fight, beyond the skulls"), both on the map hex panel and the muster prompt, so a hard fight in a haunted region reads as hard before you ride out.

## v0.20 (2026-07-13) — Pods Spawn Spread Out (No More Turn-One Swarm)
Fixes a real "I got overwhelmed by seven at once" problem. Enemy pods were placed by rejection-sampling with a spacing floor as low as 4 tiles — but the shout that wakes a *neighbouring* pod carries 6 tiles, so on a 3-pod fight (a danger-2 purge) **~69% of the time two pods spawned within shout range** and co-aggroed the instant you were spotted: you'd trip one squad and its shout would drag a second onto you. Pod homes are now chosen by **farthest-point placement** — each pod is seated on the open tile farthest from every pod already placed, spreading them as far apart as the battlefield geometry allows. Result: 2- and 3-pod fights now spawn pods a **median 11 tiles apart with 0% inside shout range** (down from ~69%), and even 4-pod danger-3 fields drop from 99% to ~13%. You can pull and fight squads **piecemeal** again — which is the whole point of the patrol/alert/charge system. It's still fine for pods to *patrol into* each other over the course of a fight; they just no longer start on top of one another. (Verified: a danger-2 purge leaves all three pods patrolling and unaware while your line holds its deploy zone.)

## v0.19 (2026-07-13) — Starting Feats, Bigger Company & the Quartermaster
The opening is fairer and the strategy layer got a shop. **Every soldier now starts with a feat** — no more a blank turn-one build: Fighters open with **Shieldwall** (+1 armor beside an ally), Rangers with **Deadeye** (+10 hit & +1 range), Clerics with **Sanctuary** (the team heal), Ash Acolytes with **Ashfire** (armor-ignoring blightfire at range). **The founding company is four** now — one of each archetype — so you can field a full line from the first contract, and the deployable party caps at **4, upliftable to 6**. **New Quartermaster** at any settlement — one-time purchases:
- **Party size** — permanently field more soldiers: 4→5 for 100c, 5→6 for 200c.
- **Scout Report (40c)** — reveals the enemy pods waiting on *every* posted contract (pod count, doctrines, and a warning if a Blight-mage coven might ride along), shown right in the contract list. Spent the moment you begin any mission — buy it when you're choosing where to march.
- **Chirurgeon's Kit (35c)** — a consumable you choose at muster: your squad deploys at **full HP**, wounds and all.
- **War Horn (30c)** — a consumable that opens the battle with the **enemy line shaken** (−10 to hit on round one), buying you the first exchange.

Consumables are toggled on the Muster screen and only spent if you actually march, so you can carry them for the fight that needs them. (Design note: "max party 5" was extended to 6 to fit both the +1 and +2 upgrades — trivially capped back to 5 if preferred.)

## v0.18 (2026-07-12) — Tactical UI Polish & Player-Favored Rebalance
A pass on feel and fairness, all verified in-browser (and adversarially reviewed for regressions). **Initiative tracker** left the obstructive right-sidebar column and became a compact **horizontal strip** that sits right of the Move/Action tracker above the map, scrolling sideways as the turn order runs long — the active unit is chip-highlighted. **The camera no longer betrays the fog**: on enemy turns it used to scroll straight to whoever was acting, revealing foes you hadn't spotted; now it only follows your own units and enemies you can actually *see* — during a hidden enemy's turn it holds exactly where you left it instead of snapping away. **Action bar is sticky**: Brace / End Turn / Retreat / your ability now pin to the bottom of the battle screen on desktop as well as phone, always in reach. **Rebalance, tilted back toward the player**: the Blight-Mage's **Ebon Coven is now a rare set-piece** — barred entirely from danger-1 and danger-2 fights, and even on the hardest contracts it's at most **one** pod and only shows up in a minority of them. Typical pods are now **two foes (sometimes three)** of lower level rather than three-to-four, especially on easy contracts; a Coven fields the mage plus **two** husk guards (down from three melee); and **husks are softened** (14→10 HP) so a 15-HP starting soldier drops them in a couple of hits instead of grinding. **Clerics start with Sanctuary** — a once-per-battle team heal (all allies within two tiles, including the cleric, +4 HP) — so the squad has real sustain through multi-pod fights from turn one; it takes priority over a mace's Shield Bash so a cleric always has the heal in hand.

## v0.17 (2026-07-12) — Classes, Commanders & Pod Doctrines
Both sides of the field grew a spine. **Your soldiers now have classes** — Fighter, Ranger, Cleric, or **Ash Acolyte** — and the class drives everything: starting weapon and stat ranges, and the **feat pool you level into**. A Fighter builds toward duelist/shieldwall/bulwark/berserker/reaper; a Ranger toward deadeye/fleet/skirmisher; a Cleric toward medic/bonecarver/stalwart; an Acolyte only ever grafts Ash powers (ashfire/veindrink/bonespears/ashward). No more picking a random feat that fights your kit. **Backgrounds are class-matched** — a shieldbearer reads as a Fighter, a huntsman as a Ranger, a field-chirurgeon as a Cleric, an ash-touched as an Acolyte — so who a soldier *is* fits what they *do*. **The Commander is singular now**: only the banner-bearer can take **War-Cry** and **Rally**, and standing within two tiles of the Commander grants a **+hit banner aura** to the soldiers around them. Old saves migrate cleanly — a classless veteran infers their class from their kit (Ash feats → Acolyte, medic → Cleric, a bow → Ranger, else Fighter).

**Enemy pods fight as real formations** now, each running a named **doctrine** that keeps them clustered and executing one plan: **Brigand Warband**, **Hound Outriders**, **Karsk Shieldwall**, **Risen Tide**, and — the big one — the **Ebon Coven**. A Coven is led by a **Blight-Mage** who backs away from your blades, slings **blightbolts** at your softest target, and **raises the dead** — clawing fresh husks up from the ground on a cooldown (capped per battle) to replace the ones you cut down. Its **husks become bodyguards**, interposing themselves between you and their mage. New **Hound-Riders** are mounted archers that **kite** — they ride clear of anyone who closes and shoot from range, never letting you pin them. Pods converge on a **shared quarry** and hold a **cohesion leash** (verified: a charging Coven's members stayed within ~4 tiles across a full engagement), so you fight a squad that moves like a squad, not a crowd of individuals. Doctrines are drawn from the contract type — undead Covens and Risen Tides answer purge/delve, brigand warbands and outriders roam patrols. Scout a pod and its tooltip now names its doctrine and shows whether it's unaware, alerted, or engaged.

## v0.16 (2026-07-12) — Enemy Pods, Robustness Audit & Art Unification
Reviewed the last two builds with a multi-agent audit (3 robustness finders + adversarial verification, a graphics reviewer, a pod designer). **Enemy pods**: on generic hunts (slay/capture/generic-assassinate), foes now deploy as **patrolling squads (2–4)** that wander their home ground and look around with *their own* field of vision — one tile shorter than yours, so you out-scout them by a hair. A pod stays unaware (grey ◦ badge) until a member actually **sees** a soldier; then it **charges** and **shouts**, waking nearby pods to *alert* (they march on the noise, red `!` badge) — one bounded hop, no instant map-wide aggro. Shooting a patroller from stealth wakes its pod too. Easy maps field 2–3 pods; the hardest 4–5, with a `Veteran` elite promoted per pod at high danger. You can now flank, avoid, or rush the objective past sleeping squads. Set-pieces (finale, courier/barrow, burn, protect/escort, ambushes) stay full-aggro. **7 verified bugs fixed**: `tileAt` had no bounds check (Shield Bash could shove an enemy off-grid into an unwinnable stall — now bounds-guarded, also fixing edge cover-wrap); low ground (elev 0) was silently coerced to normal by `||1`; the reclaim objective had no win handler (six-round hold now wins); a wounded revenant double-moved (fled cover then re-charged same turn); escort wagons crawled 1 tile/round on the big maps (now ~2); skittish-leader guards could spawn on impassable tiles; the palace stealth cone was drawn as a triangle but detected as a sector (now a true arc, so the red cone tells the truth). **Art unified**: retired off-palette teal (hunters→blight-purple, deserters→steel, shrine→green), collapsed five near-duplicate reds to a two-red system, unified four near-black outline colors to one, pulled battle water into the steel family, fixed the archer's out-of-convention gold eyes, and — the big one — replaced `filter:brightness` tile shading (which was dimming the portrait *inside* each tile) with inset shadows that paint under the token; deleted dead v0.14 CSS.

## v0.15 (2026-07-12) — Battle Maps II: Terrain, Elevation & Fog
The tactical map is rebuilt at a finer scale — single-tile features (a wagon now fills ~3×3) on **much larger maps (~19–24 × 13–16, ~280–380 tiles)** that **scroll**, auto-centering on the acting unit. **Fog of war is default**: your soldiers reveal a radius (blocked by trees, walls, hills), enemies are hidden until seen — and actual fog/ash-haze weather shrinks the sight radius further and caps ranged range. **Elevation**: high ground gives archers +range and everyone +hit downhill (and blocks line of sight past it — climb it to see over); low ground/dig-pits leave you exposed from above. **Themed generators keyed to mission, with procedural variation for replays**: a river arcing corner-to-corner with just **two bridge bottlenecks**; ancient **ruins** (rubble walls, fallen columns) that break sight, with dig-pits and mounds for elevation; a **ritual hilltop** ringed with standing stones (Weathertop) for capture/reclaim/reconsecrate; mountain **passes**; dense **woods**; open **fields**. Feature tiles carry real rules — brush (soft cover), trees (cover + LOS block), boulders/rubble/columns/stones (impassable, block sight), water (impassable), bridges/roads (fast crossings), blighted ground (2 dmg/round). Line-of-sight, movement cost (climbing and dense terrain cost more), and cover all key off the new tiles.

## v0.14 (2026-07-12) — Act III Update, Part 2: The Finale & Live Stealth
**The spine has an ending now.** Three weeks after you name an heir, the King dies and Magister Vell seizes the throne room — you're summoned to Karsk Gate for **The Throne of Karsk**, the finale set-piece. Vell fights as a boss, and the **reckoning** is literal: every soldier you lost and never laid to rest walks in *his* colors, carrying the builds you gave them — "you will fight everyone you failed to protect," at the climax. Lay all your dead to rest beforehand and he stands with only his own. Victory ends the campaign on a proper **ending screen** that reads your whole run: which heir sits the throne (three distinct epilogues), whether you won on Steel or Ash (corruption/graft count), and your graveyard reckoning (how many of your dead still walk vs. rest). **The palace stealth is now real-time**: guards patrol continuously and sweep red vision cones you must dodge live — tap a spot or use WASD/arrows to glide, pillars break line of sight, reach the gold door before a cone catches you (caught = cells + lost days, same as before). Replaces the old turn-based grid.

## v0.13 (2026-07-12) — Act III Update, Part 1: Blades, Ash & Shrines
A big tactical & content pass (the combat half of the Act III update). **Weapons have identity now**: spears/pikes/halberds get *reach* (hit diagonally and poke two tiles straight over the front rank); war axes/greataxes/halberds *cleave* into foes beside the one you strike; mace & shield grants +1 armor and a **Shield Bash** ability (knockback + stagger, skip their next turn). Weapons tier up — **reforge** them at settlements. **Novel-action feats** beyond "hit it": Grapple-Hook (yank + off-balance), War-Cry (AoE shaken), Skirmisher (free step after attacking), Rally (steady an ally). **More Ash**: Bone Spears (ranged root), Ashen Ward (ally shield) join Ashfire/Veindrinker — all on the corruption clock. Full status system (rooted / staggered / warded / off-balance) with a unified ability-targeting UI. **Smarter enemies**: threat-weighted targeting means they gun for your archers and wounded; Cutthroat flankers beeline the backline; Shieldmen anchor; the assassinate leader is now either a **Butcher** (tough, charges, cleaves) or the **Quarry** (skittish, flees, ringed by shield-guards). **Shrines**: kneel to donate coin and push back regional Blight, or take a **Reconsecrate** contract that reverses Blight across a whole region on victory. **QoL**: keyboard hotkeys (Space end · B brace · F ability · R retreat · Esc cancel) and a mobile fixed bottom action bar. *Deferred to Part 2: the real-time palace stealth rework and the Act III finale itself.*

## v0.12 (2026-07-12) — The Deserter & the Banner (story never dead-ends)
Fixes a real soft-lock: when the Commander deserted (e.g. from a provisions-zero morale collapse) or fell in battle, the authored spine gated on `cmdr()` and became unreachable. Now **the banner always passes** — a "The Banner Passes" beat promotes the senior survivor and the story continues under new leadership; story progress lives on the campaign, not the person, so nothing is lost but the one who carried it. And desertion is now **recoverable**: deserters flee to a named town (teal ⚐ marker on the map, a Deserters rumor list with a countdown, and a buy-back button when you reach that settlement). Pay back-wages (40c + 10/level) to bring them home — and if it was your Commander, choose whether to hand them back the banner or take them on as a common sword. You have **4 weeks** to find them before they're gone for good (another company, another road, or the Blight) — a consequence that still moves the story forward. Total-wipe safety: a lone deserter with enough coin no longer triggers game-over.

## v0.11 (2026-07-12) — Mobile Pass & Public Release
The game is now phone-playable and live at https://jeffersonpikejr.github.io/graveborne/ (GitHub Pages, public, no personal data — saves stay in your own browser). On narrow screens the three-column company view collapses into a **tab bar** (March / Company / Camp), the hex map goes full-width with the selected-hex panel inline beneath it, battle tiles scale down to fit all 13 columns on a 375px screen, and the palace stealth grid scales too. Hover tooltips (weapons, feats, stats, standing) become **tap-to-reveal** toasts on touch. Tactical views re-render on rotate/resize. Desktop layout unchanged.

## v0.10 (2026-07-11) — Act III Part 1: The Succession
**The heir choice.** With the ledger (or without it, on the missed path), the palace at Karsk Gate opens onto *Three Doors*: the dying King's three heirs, each demanding a different quest and offering a different company future. **Prince Aldric** the soldier — hold the ford road against a Blight surge (survive); perk: a second royal column patrols the March at strength 16, and armor comes at quartermaster's rates (−20%). **Princess Maren** the knife — seize the Collegium archive and drag Vell into the light (capture); perk: +15 Karsk standing and a 10c weekly palace stipend. **Prince Casmir** the dealmaker — hand him the evidence quietly through fog and Hunters, your own wagons on the field (protect); perk: +15 Conclave standing, bodies and relics sell +10c, and the Folk hear of it (−5). Each posts an authored set-piece; winning it closes Act III part 1 with the heir in your debt and the King's bedside candles lit. The choice is permanent, the perks run for the rest of the campaign, and all three paths converge on the finale hook.

## v0.9 (2026-07-11) — The Barrow Meeting & The Grafts Negotiate
**Act II finale — timed and missable.** The courier's satchel schedules a meeting under a real barrow hex, three weeks out, marked on the map with a pulsing week-stamped ring and a countdown in the caravan panel. Be standing on that hex during that week and you descend into "Lanterns Under the Barrow": an ash-haze assassination of **The Grey Envoy** — the Magister's man meeting the Conclave's, trading names for bodies, yours among them. Kill him for the Envoy's Ledger (+150c, +3 renown, Act II closed: *"the King is dying, and three heirs are listening"*). **Miss the week and it happens without witnesses** — Act II closes on the failed path, and the Hunters ride in force (str 14, up to two bands) either way. **Corruption loyalty events**: grafted soldiers at corruption 4 get *The Whisper* (indulge it: +1 SKL, +1 corruption / help her fight it: −2 RES, −1 corruption / excise at a settlement: 30c, −2 max HP, graft gone); at 7, *The Demand* — promise the Ash +2 permanent damage, and her hook becomes *"a promise to the Ash, unkept"*: her revenant rises a full iteration stronger. The Ash keeps its side of the bargain.

## v0.8 (2026-07-11) — Act II Part 1: The Courier
**The story continues past the proof.** With the letters in hand, Maren receives you at Karsk Gate openly (side door, quiet steward) and posts the game's first **authored set-piece contract**: *The Magister's Courier* — a purple mark on the map, a fog-locked mountain-pass assassination with a fixed Collegium escort and a named elite, **The Magister's Blade** (♛-marked, crowned on his token). Kill him and the escort scatters. The satchel scene pays 80c and +2 renown — and costs you anonymity: *"The mercenaries. Find what they love."* From then on, **the Magister's Hunters** (⚚, grey riders, Collegium steel) walk the March as a roving agent that stalks the caravan harder than brigands and respawns while Act II stands open. **Two new objectives** power it and enter the regular rotation: **Cut Off the Head** (patrol contracts can roll a marked leader whose death routs the rest) and **Burn the Nest** (purge contracts against a Blight-nest that births a husk every round until destroyed — clearing the field is not winning). Set-piece tech is general: contracts can carry authored names, fixed enemy comps, locked weather, and forced layouts.

## v0.7 (2026-07-11) — Battle Maps & Objectives
Battles are composed scenarios now, not arenas. **Mission objectives** are rolled at the contract level and advertised on the map panel before you ride out: **No Survivors**, **Protect the Charges** (villagers or your own wagons — if they all die the contract fails, whatever else you kill), **Hold the Line** (survive 6 rounds against reinforcement waves), **Escort the Wagon** (it creaks forward on its own; keep the road clear), **Seize the Ground** (hold the marked tile at round's end, twice). Objective bonuses on success; failed charges = no pay + rep hit; brigand caravan raids put your actual wagons on the field (each lost = −5 provisions). **Scenario dressing**: hill/mountain hexes generate walled mountain-pass maps; protect maps get huts and cowering villagers; capture maps ruin-ringed objective tiles; escort maps a cleared road. **Weather**: fog and ash-haze cap sight and bowshot at 3 and hide enemies beyond 5 tiles as shapes in the murk, under a drifting fog veil. **Line of sight**: ranged fire is blocked by rocks and wagons — wagons literally limit sightlines. **Smarter enemies**: flank deployments on protect/escort, archers keep their distance, and the revenant reads the field — she goes for what you're paid to keep alive, hunts your isolated and bonded, and slips behind cover when wounded.

## v0.6 (2026-07-11) — Art Pass I
**Enemies have faces now**: procedural SVG portraits per archetype — leather-capped brigands, hooded archers, scarred deserters in kettle helms, beast-skull Blight-hounds, sunken-eyed husks, Conclave acolytes as glowing eyes in a deep cowl, riveted graveguard greathelms — on battle tokens and the inspector. **Drawn terrain everywhere**: the hex March renders pine clusters, snow-capped ridges, marsh reeds, hill lines, settlement house clusters, broken ruin columns, shrines/barrows/watchtowers, and blight tendrils that curl off corrupted ground, under a vignette. Battle tiles get boulders, pines, grass tufts, and pulsing blight pools with checkerboard shading. **Chrome**: banner emblem, ornamented headers, gradient buttons with hover glow, textured page background, log-line icons, torch-flicker in the palace, arrowheads on arrows, ☠ marks on deaths, and portrait shading (neck + cheek).

## v0.5 (2026-07-11) — Scale, Scars, Ash & Standing
**Tactical screen scales to your window** (tiles up to 84px — no more quarter-screen battles), and map agents are now real tokens: backed discs with faction colors, revenants get a glow ring, stacked agents fan out. **Battle traits**: fights leave permanent marks, good and bad — Scarred (+3 RES, and the portrait literally gains the scar), Cold-Blooded (+5 hit after a 3-kill battle), Pack-Bound, Nervous, Blight-Marked, Grieving (until their dead is laid to rest). Max 3, one per battle. **Ash begins**: purge/delve victories can yield relics — Ashfire Graft (ranged 4–7, ignores armor: the anti-archer answer) and Veindrinker Graft (melee lifesteal) — permanent surgery with a **corruption clock** that takes resolve back at 4 and 7... and what dies grafted comes back grafted. Archers rebalanced: **no point-blank shots** (someone must hold the line) and enemy archers back away from blades. **Dash**: skip your attack to move twice. **Faction standing** (Karsk / the Folk / the Conclave, −60..+60): moved by contracts kept and broken, rites (burying pleases the Folk, selling bodies pleases only the Conclave), road-clearing, and relic sales; ±25 shifts contract pay, hire prices, and body/relic prices.

## v0.4 (2026-07-11) — Faces, Roads & the Princess
**Modular character portraits**: procedurally composed SVG faces (skin/hair/eyes/mouth/scars/eyepatch/hood) on every soldier, hire, and grave — and the same face returns **corrupted** on her revenant (pale, purple-lit eyes, cracks) in callout modals, battle tokens, and the inspector. Recognition is now visual, not just textual. **Roads** drawn as clear dashed tracks between towns. **Inline tooltips** (hover the dotted underlines) on weapons, armor, feats, statuses, and every stat; **level-up screen** shows the full character sheet with the raised stat highlighted. **Authored spine begins**: your first soldier is the Commander; the princess Maren pays for discreet swords in Karsk Gate, but the nameless don't get an audience — so you **sneak into the palace** (turn-based stealth minigame: patrol routes, torchlight vision cones, pillars, 2-tile moves; caught = a night in the cells and two lost days). She reveals High Magister Vell — the crown's arch-mage — secretly corresponds with the schismatic order behind the Blight, and sets the proof-hunt objective (purge/delve victories can surface sealed Conclave letters → Act II hook).

## v0.3 (2026-07-11) — Hex March module
The strategy layer is now played ON the map. 176-hex world: terrain with movement costs (plains/roads fast, forest/hills slow, marsh slower, mountains impassable), settlements (hire and buy provisions only in towns; Karsk Gate is cheap), landmarks (ruins draw delve contracts, barrows, shrines, watchtowers, old battlefields), and hex-level Blight creep — corruption spreads tile by tile as regional pressure climbs; a Swallowing turns the whole region purple. **Roving agents** move daily, even while you rest: brigand warbands (stalk the caravan within 3 hexes), Blight hordes (march on towns and raid them, +10 pressure), a Karsk column (patrols the roads and auto-resolves fights against hostiles — losable), and your risen dead as named ⚰ tokens that walk their ground and can be hunted directly (put-down pays 60c + 20c/improvement). **Contracts are gold ! markers on the map** — click to inspect, take, and ride out with a dashed path preview; interceptions happen mid-route where the agents actually are. Old saves migrate (world generates once, then locks in).

## v0.2 (2026-07-11) — World Map module (superseded by v0.3's hex March)
Six regions on a spatial road graph (SVG map, caravan position, per-node pressure). Distance is real: contracts show days-by-road, pay scales with hops, travel advances the day clock (wages/provisions/Blight tick when the week turns — in camp or on the road). Roads through dying ground (pressure ≥60 or swallowed) roll ambushes: an unpaid fight en route, then choose to see the contract through or abandon it. Blight pressure now spreads along road corridors from hot regions and swallowed neighbors — fronts, not a global timer. Karsk Gate sells cheap provisions (geography matters for logistics). Old saves migrate automatically.

## v0.1 (2026-07-11)
Core loop: contracts → permadeath → corpse decisions → revenants with inherited builds → callouts that shake bonded survivors → lay-to-rest resolution (gravetempered + gear echoes). Founding-grave prologue guarantees a revenant by ~week 3. 19 verified bug-hunt fixes + playtest patch (action economy, combat FX, threat scouting, hit odds).

## Backlog
- **Faiths and far factions**: the Cindered Faith, the Thornwood Compact and the Undercrown as standings of their own (today only Karsk, the Folk and the Conclave are tracked); their combat grammars.
- **The realm's own spine**: named heads and events carry the game past Act I, but the six far provinces still have no authored arc.
- Travel shown on the map (the caravan still arrives rather than walks); a canvas renderer if the DOM grid ever becomes the bottleneck.
- Memento save posture (deaths always commit even if a battle is replayed); more charms, more named steel, more roads.
