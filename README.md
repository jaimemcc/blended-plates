# blended-plates

Builds blended-meal images (carb on the left half of the plate, protein on the right) at fixed meal totals, for a slider-based experiment. See [planning notes](docs/PLANNING.md) for the design.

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

`data/photo_manifest.csv` records the SHA-256 of every photo. Re-run `pixi run python -m stimuli.photo_manifest write` only when you deliberately change the photo set.

## Regenerating the outputs

`outputs/` contains generated, git-ignored files. To rebuild the meal images and GIFs:

```
pixi run compose-fries
pixi run compose-fusilli
pixi run gifs-fries
pixi run gifs-fusilli
```

To combine different sets, call the script directly with any set names from the data folder:

```
pixi run python -m stimuli.compose_pilot <carb_set> <protein_set> outputs/stimuli/images/<name> 200 400 600 750
```

Each composite run skips any split whose photo is missing (e.g. the all-protein 750 split, since the meatball photos stop at 725 kcal).

## Checking the results

```
pixi run gui
```

Opens the slider viewer on `outputs/stimuli/images/`, with a set dropdown and a meal-total dropdown.
The window initially fits the screen; the plate image scales to the available
space when you resize it.
The ternary plot shows the percentages of carbohydrate, fat and protein by
total macronutrient mass (not by calories). Check the two food dropdowns: the
default `pilot` and `pilot_fusilli` sets are preselected; for other sets choose
the foods on the carb and protein sides. Selections last until the viewer closes.
All ternary plots place 100% carbs at the left vertex, 100% fat at the right,
and 100% protein at the top. Regenerate exported ternary `x` and `y` values
created with the previous orientation before comparing coordinates.

Edit `data/macronutrients.csv` with grams of each nutrient per gram of the **prepared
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

To explore individual choices and a shared target:

```
pixi run ternary-target
```

Enable the desired pairings and drag each colored dot along its rail. The radio
buttons select a pairing, which helps when dots overlap. The displayed fraction
is the first food's share of meal calories; the plotted coordinates are percentages
of total macro energy. Food labels at the rail endpoints and dashed perpendiculars
can be shown or hidden.

Use **Load foods CSV...** to replace the foods and pairings. The CSV must have
`food`, `group`, `carbs_per_gram`, `fat_per_gram`, and `protein_per_gram`
columns. Each food needs a unique name and a group of `A` or `B`; every A food
is paired with every B food. Values are nonnegative grams per gram of food, must
sum to at most 1, and must provide some energy. Paired foods must have different
macro compositions. Loading a new file resets the blend selections. Use
`data/two_macro_foods.csv` for six hypothetical examples, two for each combination
of exactly two nonzero macronutrients. These are not real nutritional data.

`data/uk_foods_cofid.csv` is an alternative set of familiar prepared foods: rice,
chips and fusilli paired with cod, salmon and chicken. Its per-gram values come
from [UK CoFID 2021](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid);
the file includes the source food names and codes. Values are estimates for those
specific preparations, not measurements of the foods in the photographs.

As an exploratory geometric comparison, about 74% of the ternary triangle lies
within all nine rails' projection limits for this set, versus about 3.7% for
the current estimates in `data/macronutrients.csv`. This is the area where a target's
perpendicular projection falls on every rail (endpoints have zero area). It uses
the plot's 4/9/4 macro-energy coordinates and is not a measure of how likely
targets are or proof of recovery. The original fusilli values describe dry
pasta, making that comparison particularly provisional. The new set's rails
are also more nearly parallel, so estimating the target in one direction may be
less precise. A limited candidate comparison informed this set; it is not
claimed to be globally optimal.

Drag the black target star to move every enabled blend to the closest point on
its rail. Hidden pairings keep their positions. Blends stop at rail endpoints,
so the recalculated target may not follow the cursor exactly. Hold Shift while
dragging to select a blend dot underneath the star.

The black star minimizes the sum of squared distances to the infinite
perpendicular lines of all enabled pairings, constrained to the ternary
triangle. Hiding the dashed lines does not exclude them from the calculation.
At least two non-parallel enabled rails are needed for a unique target.
These are continuous modeled blends, not necessarily available photographs.

### Browser version and PythonAnywhere

The target explorer also has a standalone browser version. Run locally with
`pixi run python -m web.app`, then open `http://127.0.0.1:8000/`. It uses
Python's standard library and does not require the desktop GUI dependencies.
Pairing sliders provide a keyboard-accessible alternative to dragging; each
end is labeled with the food supplying 100% of the meal calories.

To deploy on PythonAnywhere:

1. Upload or clone this project to your account, including `server.py`, the
   `web` folder and the three food CSV files in the `data` folder.
2. On the Web tab, use a web app configured for Python 3. In its WSGI
   configuration file, use:

   ```python
   import sys
   path = "/home/jaimemcc/blended-plates"
   if path not in sys.path:
       sys.path.insert(0, path)
   from server import application
   ```

3. If you cloned elsewhere, replace the path with your actual project location.
   Save the file and reload the app from the Web tab. To switch back to another
   app exposing `server.application`, change the path to its project folder
   and reload again. No `pip install` or virtual environment is needed for
   this browser version.

The browser version reads custom CSVs locally; they are not uploaded to the
server. Blend choices remain in the tab only and are lost on refresh; this is
an explorer, not a participant-data collection system.

## Project layout

- `stimuli/`: food masks, plate measurement, compositing, GIFs, photo checks,
  and the image slider viewer.
- `analysis/`: ternary plots, target explorer, and meal-size analysis.
- `web/`: browser explorer and its standard-library WSGI server.
- `src/`: shared nutrition calculations, ternary axes, and image naming.
- `data/`: food CSVs and the photo checksum manifest.
- `outputs/stimuli/`: generated masks, meal images, GIFs, and logs.
- `outputs/analysis/`: generated analysis exports.
- `docs/`: [guides and documentation index](docs/DOCUMENTATION_INDEX.md).
- `server.py`: PythonAnywhere-compatible WSGI entry point.

Run Python modules from the project root using `python -m`, as in the commands
above. Existing Pixi task names are unchanged; old `scripts/...` paths no longer
apply.
