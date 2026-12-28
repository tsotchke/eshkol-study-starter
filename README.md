# Eshkol Prediction Lab

[**Try the harbor exercise**](https://tsotchke.github.io/eshkol-study-starter/) · [Make your own copy](https://github.com/tsotchke/eshkol-study-starter/generate) · [Open Workshop](https://fieldbook.eshkol.ai/tools/workshop)

Twelve readings show the water rising in San Francisco Bay. A line and a curve both look plausible. Which would you trust for the next two readings?

1. Pick **A**, **B** or **My rule**. Try entering `(+ 800 (* 30 x))` and choose **Preview equation**.
2. Explain your choice. Choose **Commit prediction**, then **Save prediction** to keep a small JSON file.
3. Choose **Reveal recorded readings**. Compare the mean error and the number of misses. Can both models stay within the limit even if one comes closer?

The exercise runs in your browser with Eshkol WebAssembly. The public page asks for the readings only when you reveal them. Your rule and explanation stay on your device. Downloaded files include what you typed.

## Teach it offline

Choose **Teach this → Save offline exercise** on the public page. Give the HTML file to your group. Collect their prediction JSON before sharing [the readings CSV](https://github.com/tsotchke/eshkol-study-starter/raw/refs/heads/main/examples/harbor-readings.csv). Students can reopen the HTML, load a saved prediction, then use **Load readings CSV**.

The handout contains the starting readings and equations. It has no embedded answer rows. The public repository contains the answers. A local commitment is editable and cannot establish timing or authorship.

For a second exercise, open [the spring study](studies/spring.json) through **Teach this → Open another study** and save a new offline copy. Give students [the spring readings](examples/spring-readings.csv) separately. These data are synthetic.

## Bring a question of your own

Create a study in [Eshkol Workshop](https://fieldbook.eshkol.ai/tools/workshop). Use at least two initial observations and keep the proposed inputs distinct from every recorded input. The most recent edition must start at the current row count. Leave room for one more edition and all the proposed readings. Save the study before adding them.

Open that JSON in the teaching panel. Check the question, reasons, units, equations and earlier data before handing it out. Enter later observations in a two-column CSV headed **x,y**, one for each proposed input in the original order. Keep private data out of version control, including the text of student explanations.

Each student submission adds one edition to the starting study. The reference equation, proposed inputs, measurement costs, units and error limit stay fixed. The second equation in the added edition is the student's prediction. The two original formulas remain available for comparison. A completed study can be reopened in Workshop.

## Run from a terminal

Use Python 3.10 or later in a virtual environment. The pinned [Workshop SDK](https://github.com/tsotchke/eshkol-fieldbook/blob/motion-linkage/WORKSHOP.md) is the only Python dependency. You do not need a Fieldbook checkout. For native scoring and exported programs, install [Eshkol 1.4.0](https://github.com/tsotchke/eshkol/releases/tag/v1.4.0-connection) and put **eshkol-run** on your path.

~~~sh
python -m pip install --require-hashes --no-deps -r requirements.txt
python study.py build --out practice/handout
python study.py predict --model A --reason "The slope looks steady." --out practice/prediction.json
python study.py check practice/prediction.json
python study.py score practice/prediction.json --answers examples/harbor-readings.csv --work practice/sources --out practice/scored
eshkol-run -r practice/scored/submitted.esk
~~~

For your own file, put **--study path/to/study.json** before the command name. For a new formula, replace **A** with a quoted expression. Use fresh output names. **check** validates the shape and unchanged terms of the submission without reading answers. **score** runs Eshkol twice and checks that every prediction is unchanged when the observations arrive. It writes the predictions and observed values for every row, the error summary, a completed project, an offline replay and the student's executable program.

Exit 0 means that verification completed. A poor prediction can verify perfectly. Exit 2 means that input validation or calculation failed. The compiler keeps generated source files in the directory you give **--work**.

## Data and method

The original [San Francisco experiment](https://github.com/tsotchke/eshkol-fieldbook/tree/7c6cbe880ed92995043d0524123ee38f67c11289/studies/san-francisco-20261228) used preliminary readings from [NOAA station 9414290](https://tidesandcurrents.noaa.gov/stationhome.html?id=9414290). This exercise replays that recorded case. Its [starting study](studies/harbor.json) expresses the same two fitted models as Eshkol arithmetic with rational coefficients. One input step is six minutes after 07:18 UTC on December 28, 2026. The output unit is millimetres relative to Mean Lower Low Water. The two test points are steps 14 and 15.

The exercise is for teaching. Two nearby observations cannot establish which model performs better in general. Do not use this example for navigation.

## Adapt and verify

The browser build checks the installed SDK version and the exact Workshop template digest before taking its VM, expression parser and scoring kernel. A change to that template needs an explicit compatibility review. Run the [browser tests](tests/browser.py) and [native tests](tests/test_study.py) when adapting the lesson. The browser workflow builds two outputs. The classroom copy contains only **index.html**. The public practice copy also contains **readings.csv**, explicitly selected with **--publish-answers**.

Automatic Pages publication is limited to the original repository. New copies can run the checks without publishing anything. To publish your own practice version, first inspect the release files and update the repository name in [.github/workflows/browser.yml](.github/workflows/browser.yml). Keep answer files outside any public repository when students must work without them.

If you try this with your own data, [share what worked or where you got stuck](https://github.com/tsotchke/eshkol-study-starter/issues/new?template=experience.yml). Issues are public. Leave out names and private measurements.

MIT licensed. Built with the public Eshkol Workshop SDK.
