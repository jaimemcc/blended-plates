# blended-plates

Builds blended-meal images (carb on the left half of the plate, protein on the right) at fixed meal totals, for a slider-based experiment. See `PLANNING.md` for the design.

## Setup

Dependencies are managed with [pixi](https://pixi.sh):

```
pixi install
```

The source photos are **not** in the repo. They live in the folder set by `BLENDED_FOODS_DIR` in `pixi.toml` (currently `C:/Users/jmc010/Data/blended-foods`). Each carb or protein set is a subfolder (e.g. `fries_261119`, `fusilli_261119`, `meatballs_261120`), and `empty_plate.JPG` sits at the top level. Keep a backup of that folder elsewhere.

To check the photos against the recorded checksums:

```
pixi run photo-check
```

`photo_manifest.csv` records the SHA-256 of every photo. Re-run `pixi run python scripts/photo_manifest.py write` only when you deliberately change the photo set.

## Regenerating the outputs

`out/` and `masks/` are generated and git-ignored. To rebuild them:

```
pixi run compose-fries
pixi run compose-fusilli
pixi run gifs-fries
pixi run gifs-fusilli
```

To combine different sets, call the script directly with any set names from the data folder:

```
pixi run python scripts/compose_pilot.py <carb_set> <protein_set> out/<name> 200 400 600 750
```

Each composite run skips any split whose photo is missing (e.g. the all-protein 750 split, since the meatball photos stop at 725 kcal).

## Checking the results

```
pixi run gui
```

Opens the slider viewer on `out/`, with a set dropdown and a meal-total dropdown.
The window initially fits the screen; the plate image scales to the available
space when you resize it.
The ternary plot shows the percentages of carbohydrate, fat and protein by
total macronutrient mass (not by calories). Check the two food dropdowns: the
default `pilot` and `pilot_fusilli` sets are preselected; for other sets choose
the foods on the carb and protein sides. Selections last until the viewer closes.

Edit `macronutrients.csv` with grams of each nutrient per gram of the **prepared
food in the photos**, then restart the viewer. The current values are estimates;
in particular, the fusilli entry describes dry pasta and needs replacing for
cooked pasta. Food weights are estimated from the photo calories using energy
densities calculated from the CSV macros (4 kcal/g carbohydrate and protein,
9 kcal/g fat). This approximation can differ from actual label calories.

For an interactive comparison of all nine carb/protein pairings:

```
pixi run ternary
```

Checkboxes show or hide individual lines and independently control two overlays:

- **Blue, pairing envelope:** the convex hull of the selected line segments,
  including arbitrary mixtures between pairings.
- **Orange, average-choice range:** the possible equal-weight averages of one
  independent choice from *each* selected pairing. At 50% this is a single
  point; with only one pairing selected it is a line segment.

The scale limits each segment symmetrically by its carb-side share of meal
calories: 50% uses only the 50/50 blend, 55% uses 45-55%, and 100% uses the
entire 0-100% line. Both overlays assume a continuous range; actual photos may
only be available at discrete portions.
Unlike the image viewer, this figure shows each macronutrient's **percentage of
total macro energy**, using 4 kcal/g for carbohydrate and protein and 9 kcal/g
for fat. The CSV remains in grams per gram of food.

## Scripts

- `scripts/photo_manifest.py`: write or check the SHA-256 manifest of the photo folder.
- `scripts/measure_plate.py`: plate centre and radius, for checking alignment.
- `scripts/food_masks.py`: food masks by differencing each photo against the empty plate, with QC overlays in `masks/`.
- `scripts/compose_pilot.py`: builds the composite meals for one carb/protein pair.
- `scripts/make_gifs.py`: animated GIFs of the blend for chosen totals.
- `scripts/slider_viewer.py`: simple slider GUI for checking the images.
- `scripts/blend_ternary.py`: interactive ternary plot of all nine pairings.
