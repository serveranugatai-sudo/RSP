# Gauri Savitri Heritage: tour plan

Draft, 26 December 2026. Sources: your 20 marked photos, 7 E block photos, 4 videos, the old site plan and satellite measurements.

## What each place gets

| Place | Outside | Ground level | Inside |
|---|---|---|---|
| Block F | full, turning | full: 3 driveways, parking, lobby | full: lobby, lifts, flats, roof |
| Club house | full, turning | lawn, pergolas, pool | full, floor by floor |
| Block E | better detail, turning | courtyard, temple, driveway through to D, basement ramp | no |
| Block D | better detail, turning | driveway and parking | no |
| Blocks A, B, C | realistic, turning | only what is seen from the road | no |

## Block F ground floor, as seen in the videos

- **Driveway 1** (Block E end): runs straight through. Cars and motorbikes on both sides, a staircase on the right. Comes out facing the play area.
- **Driveway 2** (middle): runs straight through, from the south drive beside the water plant room to the motorbike row on the north lane. The lobby's side door opens onto it.
- **Driveway 3** (Club house end): blocked by the lobby. North side: marble porch and the lobby's glass front door. South side: a parking bay ending at a wall with two windows.
- **Lobby**: dark marble floor, three kinds of lit ceiling, guard's desk, two lifts in a grey stone wall, a glass-walled room opposite, a window at the far end.

Built on 26 December: driveways, parking, staircase, lobby and lifts, checked in test pictures. Under F stand 18 cars and 29 motorbikes and scooters, placed from the videos where they show them. The lights under F stay on all day.
Guesses to confirm: the closed room at the north-east corner, the exact size of the room opposite the lifts, and what is in it.

### Parking

| Where | Spaces | How sure |
|---|---|---|
| Under F, row by the west edge | 6 | counted on the old map |
| Between driveways 1 and 2, two rows | 13 | counted on the old map |
| Between driveways 2 and 3, around the core | 8 | counted on the old map |
| Club house end | 11 | counted on the old map |
| **Under F, total** | **about 38** | bay boards 14, 24, 29 and 30 are where this count puts them |
| North lane, red brick strip | 10 on the map | videos: at least 3 cars and 8 motorbikes |
| South drive | none marked | videos: 7 cars parked along it |
| Basement (blocks D, E, F) | unknown | needs a video or a count |

### Size check

Bays 5 m deep and driveways about 5.5 m wide add up to 51.5 m along the building:
5 + 5.5 + 10 + 5.5 + 10 + 5.5 + 10. The satellite measurement is about 51 m, so F's length is well supported.
Six bays plus the staircase give about 18 m across the west end; the satellite gives about 19 m.

## Block F's flats

From the brochure's typical floor plan. The user says floors 1 to 12 all share it, so 8 flats a floor and 96 in all. Flats 05 to 08 face south, 01 to 04 north.

| Flat | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 |
|---|---|---|---|---|---|---|---|---|
| Type | 3 BHK | 3 BHK | 3 BHK | 3 BHK | 4 BHK | 3 BHK | 3 BHK | 3 BHK |
| Built-up, sq ft | 1345 | 1187 | 1142 | 1187 | 1385 | 1097 | 1197 | 1345 |
| Super built-up, sq ft | 1748 | 1543 | 1488 | 1543 | 1800 | 1426 | 1556 | 1748 |

**Flat 1105** has its own page, `/flat/1105/`, reached from floor 11. You can turn the whole flat with its ceiling off, press a room to stand in it, look all round, and walk on through the doors. A small plan shows the room and the way you look.

- **Files:** `render/flat.py` is the model, `render/flat.sh` makes the pictures, `src/lib/flat-1105.json` says where rooms and cameras are (both the model and the page read it).
- **From the plan:** walls, doors, windows and where the furniture stands. The south bedroom is drawn about 12.6 ft long but labelled 11 ft; the model follows the drawing.
- **Guesses until there are photos:** colours, floors, door style, window sizes, ceilings with hidden light, kitchen and bathroom fittings. The page says so.
- **Outside the windows:** the site's own model from the height of floor 11, in the morning. Each of the three balconies has its own view (`view-balcony*.exr`), because the Club house is close.
- **On the building:** Flat 1105 is the south corner facing the Club house. Choosing floor 11 outlines it and links to it (`outside` in `flat-1105.json`).
- **Colours:** no blue in the design (27 December). Menus are warm near-black glass with ivory text, gold only marks what is chosen, and at night the site takes the strong blue out of its pictures while they show (`toneAt` in `src/lib/day.ts`); by day they are untouched.
- **Floor maps:** `/flat/1105/maps/` shows the same flat three ways: Realistic (rendered from straight above), Generated (coloured plan) and Builder's drawing (sizes, doors, windows, points to settle; prints on one A3 sheet). It is not linked from the public pages and asks search engines to leave it out. `src/lib/flat-1105-plan.json` holds the walls, doors and windows for both the model and the drawings, `src/lib/plan.ts` turns them into shapes and sizes, and `flat.py`'s `map` view makes the picture.
- **To settle with the builder:** the South bedroom is printed 11'0" × 10'2" but drawn 12'8" × 9'9"; also heights, wall thickness, columns, beams and pipes.
- **Another flat** needs its own plan traced in the same way: `flat-1105-plan.json` holds 1105's walls, `flat.py` its furniture.

### Ideas not used yet

1. Press a floor and the floors above lift away, so you look down into the flat.
2. The hour stays the same inside and outside.

## The three gates and Blocks A, B, C

| Gate | Where | What to model |
|---|---|---|
| 1 | Block A, on Pragati Path | tall gate arch, barred gates, stone guard room with one window, hedge and palms behind black railings, shops under A |
| 2 | Block C, on the side lane; B is across the entrance | low green gate, small guard hut with a red tiled roof, slate planters either side |
| 3 | between C and E | wide gate arch, name wall, barrier, stone wall with three water panels |

- **Order from the lake, left to right:** C, B, A. E stands behind C, and F behind B. The model already has this order.
- **Heights:** A has 5 floors above open parking, B and C have 6 (`render/blocka.py`; B counted again in the photos of 28 December). The bottom level of A and B is hidden in the pictures.
- **Built on 28 December:** Block C from the Gate 3 photos (arched bays, brown crowns with two vents, ribbed strip, tan lower floors), and Block D's right side and far end, which no photo shows.
- **Turning, floor by floor:** Blocks A to E have 36 views each, like the Club house, and clickable floors like Block F: 5, 6, 6, 6 and 10. `src/lib/blocks.json` holds their walls and floors, for the site and the renderer; `scene.py` renders them with `around:A` and `shape:blocks`. Neighbours in front of a block are left out of its views. Since 28 December they have Block F's look at the user's wish: a low camera with sky behind, clean plaster, curtained windows, floodlights, light strips and uplights (`render/lights.py`). These lights are for looks; the photos do not show them. Since 29 December the air view, Block F's turn and the Club house's show them too.
- **Corrected on 28 December, from the user's photos:** Block C stands on open parking on every side; the drive from Gate 3 to Gate 2 runs behind it along a hedge; the waste house and Block E's ramp side are in place; the temple has a carved door and only yellow lamps. Between Blocks C and E, measured on the photo from Block E's roof: the basement ramp, a planted wall, the lawn (its corner by the temple left out), benches on the lawn's edge, the paved court, and the temple in Block E's corner (`LAWN` and `COURT` in `render/around.py`, `TEMPLE` in `render/gate3.py`).
- **Block E's end by Block C** is 2.65 m longer than on the old plan (`LONGER` in `render/gate3.py`), so the planted wall of the basement ramp runs in one line into Block E's planter, as the user marked on four photos. The drive to Block C is 3.8 m at its narrowest.
- **Block E rebuilt on 28 December** (`render/blocke.py`): front, side facing Block D, lawn side and the wall beside the temple, from the user's photos, in grey taupe and cream. Its end by Block C is not in any photo and is a guess.
- **The site plan is the truth for A, B, C and the lake's curve** (the user, 28 December): the uncropped plan, kept privately in `new picture/site-plan-full.webp`, is about 98% right there. It is wrong on Block C's side towards the temple and Block E, and behind the Club house; the photos decide there. `ground()` in `render/gate3.py` turns its pixels into metres. Block A is 37.7 m long (48 m before) and Block B bends round the lake. The wall beside A and B stands about 2 m further out than drawn, so that the drive is wide enough for a car.
- **The plan's Blocks A to E are turned** (29 December): against Block F they stand about 18° further round than the old plan draws them, and Blocks D and E about 7 m further from Block C. Distances on the satellite view showed it, and the user's photo from Block E's roof agrees: 17 m from E's corner to F's planter, 21 m to Block C, seven cars and then the waste house along the garden wall. `printed()`, `places()` and `true()` in `render/gate3.py` correct it; shapes and sizes of the blocks stay as on the plan. The wall beside Block D is 8 m from Block E (the user's figure), D's front about 13 m. The drive beside Block B is 5 m clear (the user's figure).
- **Block E's ways out** (the user's video of 29 December): towards Block D, straight across the paving; towards the garden, straight at the waste house. Each has a shrub on both sides and a drain across the threshold.
- **Lake, from the 16 photos of 28 December:** a paved walk, red and cream steps down to the water, a painted wall with trees in cages, a spiked fence on top. The paintings are our own drawings (`render/murals.jpg`), not copies. The curved wall on the drive's side has a brown planter.
- **Done from the photos:** arched balconies on the top floor, brown piers and crowns with small square holes, dark red ribbed strips on C, on every side the photos show.

## Roads and walking routes

Built on 26 December from the public map and the satellite picture, in the model; in the website's walk since 28 December.

- **Roads:** Pragati Path with traffic, poles and wires; the back lane past Gates 2 and 3; the lakeside drive; the lanes north and east. The lake has its real shape.
- **From Gate 1:** lakeside drive past A and B, to the paved square inside Gate 2.
- **From Gate 2:** between B and C, to F's front.
- **From Gate 3:** courtyard between C and E, past the temple, to F.
- **Outside, joining the gates:** back lane, round the north of the lake, Pragati Path.
- **Houses:** along the real lanes, but invented; they are not copies of the neighbours.
- **Still to check:** whether the lane behind D is a way in (now walled off, since there are three gates).
- **Credit:** the website must show "Map data © OpenStreetMap contributors".

## Walls

Built on 26 December:

- **Inside F:** white walls round the lobby, lifts, staircase and meter room; low walls where parking bays face outwards.
- **Round the site:** plaster wall with posts, about 2 m high, from Gate 2 past C to Gate 3, round E and D and the lane garden, and behind A and B to the play area. It follows the line on the old site plan; the height and finish are my guess where no photo shows them.
- **Still to add:** cream lattice on the ramp wall.

## Around Block F

Built on 26 December from your photos and videos, checked in test pictures:

- **Gate 3:** flat-topped gate with a sliding gate and lit guard room, the lit wall with three niches and granite basins, panel walls with lamps, hedge, palms, speed bump.
- **Way past Block E:** panel wall, mirror and curved planter at the turn, "DRIVE WAY" board, second lit wall, then the lane between E and D. At least 3.2 m clear all the way; narrowest at the mirror corner.
- **Block E ground floor:** open parking, driveway through to the lane facing D, lobby door, windows and planters. Block C's parking is open too, where it shows from the gate.
- **Temple:** steps, tiled path, benches, potted palms, twin lanterns, lawn with hedge and railing.
- **Both drives by F:** small square paving with red slabs, covers, water tanks, more parked cars.
- **Added for looks, not there today:** lights on the temple's spire and roof edge; Block E's light lines, window surrounds and extra floodlights.
- **Block D, for its own step:** your photo of 26 December shows framed balcony groups, corner balconies, brown recesses with pipes, roof floodlights and open parking.

## Corrections of 26 December, evening

From your two marked photos of the north lane:

- **Club house, lawn and pool:** moved about 9 m towards the south drive. The Club house now stands off the end of Block F, which hides most of it from the lane.
- **Block F's front:** steps back about 3 m after the lobby porch, not before it (the user's video of 8:09). Along the north front there are three openings (driveways 1 and 2, the lobby porch) and a **fourth** in the set-back wall, 2.4 m wide, with a planter curving round to it (corrected on 27 December, below: it is on the Club house end).
- **North lane:** at first built 7.3 m wide with the parking; too narrow, see the correction of 27 December below. The bays, planting and wall moved in to match, all along the long front; past the last bay the palms step in, opposite the set-back.
- **Daylight pictures** in `new picture/` (private, not in the repository) show Blocks C, D and E, the mirror corner and the drives. They are the reference for step 5.
- **Speed breakers:** six, placed from the user's video: ramp mouth (Block F's corner to the ramp wall), Block E's corner towards Block D, beside Block E before the mirror, past Block E's front, inside Gate 3, and across the south drive by the play area.
- **From Block E's roof** (three photos, later the same day): an open basement ramp runs beside the lawn, between Block C's drive and the temple garden, and goes down under Block E. The lawn is a strip, not a square. A tiled-roof cottage, a grey cabinet and two cars stand past Block C. Block D's front (`render/blockd.py`): brown wall, wide middle balcony in a cream frame, corner balconies with crossed railings and grilles, sloped slab, crown with two vents, floodlit corners, roof terrace with stair room; six floors of flats, counted in the photo. Its long side towards Gate 3 follows the night photo from the lane; the corner balconies are still flat on that side. The website's pictures do not show this Block D yet: they come from the render of 26 December, 3:30 am, and change with the next full render. Both breakers at Gate 3 match. The neighbour's house beyond Gate 3's right wall is outside the site (the red line) and is left out.
- **Block F from Block E's roof and from Pragati Path** (three photos): the red line confirms the set-back after the porch. The south side has four equal bays with shafts between and a window column at each corner; the end facing Block E has two bays side by side; a long plain room with a mast stands behind the middle crowns.
- **Block F's Club house end** (27 December: photo and video from the Club house window, photo from below, brochure plan): from the south, open corner balconies with rails on two sides, hooded windows, a brown recess with pipes, then three columns of balconies, each further out than the last: one of flat 05, two of flat 04. On the south side a pipe recess stands between the kitchen window and the main balcony. It is `EAST_END` and `CORNER` in `render/model/building.ts`. The website's turning pictures show it only after the next full render.
- **Block F's end, ground level** (video of 27 December, 1:50 am, from the Club house window): the opening with the yellow sheet is under the middle balconies on the Club house end, over a low wall with stepped slate planters. At the user's wish the model shows a **designed yellow cover** there instead of the sheet: ochre slats and lattice in slim brown frames, lit from above. South of it the ground floor is a closed cream room up to the corner, with a slit window, a barred window under the pipes and a louvred window on the south side; the north corner is a blank cream wall. The brown band follows the balconies, a brown strip runs up between the first and second balcony columns, and the pipes are light tan.
- **Under Block C** (video `E block C block gate no 3 temple area.mp4`): the wing beside the temple court stands on open parking, and a drive runs straight through it to the lane by the lake, Gate 2 to the right and Block B to the left. Opposite stands a tall curved wall with panels, a long planter, a railing and Ashoka trees; two speed breakers beside it. The basement ramp has red posts and black railings on both walls.
- **Way in at Gate 3:** open drive between the gate and Block C, with no wall across it (user's note, 27 December); the panels and long planter stand on the boundary wall by the lane, as in the user's video. about 8 m clear between the wall's hedge and Block C; the breaker there is about 3.8 m and leaves more than half open on Block C's side (user's note, scaled off the SUV in the photo from Block E's roof).
- **Block F at its full size** (29 December): the model drew it 22 m deep, then squeezed it to 14 to 19 m to fit an outline from the satellite picture. The brochure's floor plan (5.14 pixels a foot, checked on its 7 ft corridor) shows 22 to 23 m, and about 20 m at the Club house end. The user noticed it on the two parking bays beside the porch. Now `corners` in `src/lib/turn.json` gives 22 m, the bays are 4.6 m wide between wall and pillar, the south drive is 7.2 m at Block E's end, and the north lane keeps the user's sizes, with its wall about 3 m further out.
- **North lane, corrected on 27 December** (the user's marks on two porch pictures): between the foot of the ramp and the parked cars there is room for almost 1.5 more cars, so 5.8 m clear, then 4 m for the parked cars: two and a half cars of a Swift's length in line from the planting, checked with test cars. In four frames of the video of 8:09 the gap measures 1.25 to 1.37 lengths of the white WagonR. The slopes end level with the planters' front. The drive is plain grey setts and the bays, 3.6 m deep, the same small bricks in red. Block F is drawn as a rectangle and then fitted to the plot (`parking.fit`), so measure after that step; `sizes-block-f` does. Only the ground tour shows this so far; the turning view, the air view and the flights follow with the next full render.
- **Short memory leaves black pictures** (29 December): Blender then writes layers that are black or missing, without a word. `whole()` in `render/hours.py` now rejects them and renders again. Look at every new picture before it goes live all the same.
- **Gate 1 and Blocks A, B** (three photos of 27 December, in `new picture/gate-1/`): `render/blocka.py` builds both blocks whole, and `render/roads.py` the gate. Block A reaches 12 m nearer to Pragati Path and has shops at that end; Gate 1 stands about 8 m before it with planked posts, white cut-metal panels, pale beams, a split-stone guard room and a low sliding gate. The drive is about 5.5 m clear between Block A's pillars and the planter under the tall wall (`DRIVE_WALL`). Not photographed, so guessed from the drive side: the back of both blocks and Block B's ends. Left out: the picture of a deity, the signs on the gates, shop names. Every picture and small map uses the new outlines since 29 December (`places.json`, `views.json`, `blocks.json`).
- **Gate 1 may show on the live site** (the user, 28 December). This replaces the earlier "Gate 1 stays off the site".
- **Gate 1 is higher** (the user's mark on the photo along the drive, 27 December): the drive runs downhill from the gate. In all three photos Block A's ledge is at the eye's height from the gate, so the gate, its forecourt and Pragati Path before it stand 0.95 m above the parking (`RISE` in `render/roads.py`), and the drive comes down in about 9 m. The planter steps down with it; the wall's top stays level.
- **No house by the lane at Gate 3** (the user's mark, 27 December): the ground between the lane and Block C's wall is kept open (`OPEN_GROUND` in `render/scene.py`). The other houses along the lane are invented.
- **Maps:** `render/map.py` draws the site map and two numbered size sheets from the model's own numbers. Real measurements replace estimates by their number.

## Left out of the model

Not copied: number plates, people, laundry, shop names and adverts. Google's pictures are used only to look at, never on the website.

## The site

Opens with a choice: **Gate 3** (main entrance) or **From the air**. Gates 1 and 2 are marked on the small map and can be tapped to start there. Three ways round, always one tap apart:

1. **Aerial tour**: what exists now, with every block turning.
2. **Ground tour** (`/tour/`): 18 standing points, in `src/lib/ground.json`. Look all round at each one and tap an arrow to move on.
3. **Guided tour** (`/guided/`): plays by itself for about 2 minutes, from the air to Gate 3, the temple, F's lobby, the lifts, Flat 1105, the roof, the Club house and the pool, from morning to night. Twelve scenes with captions, in `src/lib/guide.ts`; pause, skip or step off anywhere.

Desktop: the picture fills the screen and small frosted glass menus sit in its corners, so nothing covers the building (changed on 26 December at the user's request; before, a panel took a third of the screen). Phone: picture on top, one dark strip of menus below, no scrolling. Both keep the day and night bar and a small map showing where you are.

## Steps

Agreed goals: F and the Club house in full with their insides, D and E good-looking, A, B and C real and turning, three tours starting at Gate 3 or from the air, a premium design that works on phones.

1. **Finish what is open**: Club house 360 onto the local site and tested; test pictures of Blocks F, D and C, the garden, the ramp and Gate 3 compared with the photos and corrected. *Club house 360, its flight and Flat 1105 are on the local site (26 December). Block D's front and its long side are rebuilt from the photos and checked by day and night. Step 1 is finished.* Block F and the Club house have flights from the air; Blocks A to E fade in.
2. **Ground tour trial**: Gate 3, the temple court and Block F's lobby, linked and tried on a phone. It settles look, speed and render time for all 24 points. *Built on 27 December at `/tour/`: nine stops from Gate 3 to the lifts, with the same sliding time bar as the rest of the site (ten hours mixed from the layers, blended in between; the user asked for it back on 27 December in place of four buttons), tested at computer, phone and tablet sizes; not yet on a real phone. All 18 stops are rendered and live since 28 December. A stop takes about 4.6 minutes at 4096 × 2048. `render/hours.py` renders each picture in two halves, because a whole one does not fit in memory; `render/tour.sh` joins them and makes the web pictures. Run neither beside another render.*
3. **New design**: built on 26 December for what exists now: full-screen picture with frosted glass menus (smoked over the buildings, clear in the flat): blocks in a row top right with a small picture on hover, Block F's floors down the right edge, map and time bar bottom left, turn arrows bottom right; the flat's rooms behind a Rooms button. Ideas from springs.estate, era.estate and the Aurelia demo. Keep the middle of the picture clear: wide screens already trim its top and bottom. Still to come: the start screen with Gate 3, once the ground tour exists. `render/thumbs.sh` makes the small pictures in the list.
4. **The rest of the model**: finish D and E, then A, B, C with Gates 1 and 2; insides of the Club house and Block F's flats once photos and flat plans arrive. **Outsides done 28 Dec 2026**: Blocks A to E turn with clickable floors, the aerial view and the flight to the Club house are redone. Insides still wait for photos.
5. **Final render and launch**: run `scene.py` with `shape` first, then the render, then `images.sh` to the end: pictures and shapes from different renders make the turning view ghost, as on 26 December. Everything once (about 4.5 hours for the present views, more with the 24 points), with the Club house (8.7 m south) and Block D's height put right in `places.json`; then the guided tour, phone testing and publishing. *Rendered with the corrected Blocks A to E, tested at computer, phone and tablet sizes and put live block by block, finished on 29 December. Still to do: a check on a real phone.*

Needed from the user: Block F flat plans and photos of a flat; photos or a video inside the Club house; logo, phone number, RERA number and which flats are available. Step 4's interiors and step 5's launch wait for these; nothing before them does.

## Two laptops

- **This laptop** (graphics card): the 3D model and all rendering.
- **HP ProBook**: website design and code, texts, phone testing. Not rendering.
- Share work through GitHub, one branch each, never the same files at once.
- Both use the same Claude account, so they also share its usage limit.
- The GitHub repository is public. Site photos and videos stay out of it.
