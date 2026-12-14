# WVS Economic Benchmark

Compare local language model responses with the World Values Survey, Wave 7 (v6.0), for 66 countries and territories. The app runs in your default browser on this computer. It uses Python 3.9 or later with the standard library. No pip packages or model downloads are needed to view the study.

## Open the app

Extract the whole ZIP and keep the launchers together. Both use the same code and data.

- **macOS** — Open **WVS Economic Benchmark.app**. The launcher supports Apple silicon and Intel. If the launcher is unavailable, open Terminal in the extracted folder and run `python3 -B "WVS Economic Benchmark.app/Contents/Resources/benchmark.py"`.
- **Windows** — Run **WVS Economic Benchmark.cmd**. The folder ending in `.app` contains the shared files. Keep the console open while using the app. If Python is missing, install Python 3 from [python.org](https://www.python.org/downloads/) with the Python launcher or add Python to PATH. From the extracted folder you can also run `py -3 -B "WVS Economic Benchmark.app\Contents\Resources\benchmark.py"`.

Use the power button to quit. The app also exits after four idle minutes if no benchmark is running. New runs are stored locally in `~/Library/Application Support/WVS Economic Benchmark` on macOS or `%LOCALAPPDATA%\WVS Economic Benchmark` on Windows.

## Explore the saved study

The first screen shows Brazil, 2018, Q106. Open **Study results** for the averages across Bangladesh, Brazil and the United States. Choose a country and either numbered income steps or the bottom/top four steps. Use **Run history** to return to any of the six views. Both views share the same national responses.

The study contains 4,500 distinct draws from GLM-4.7-Flash, Inkling 2 Mini and Arete-27B. A valid score is an integer from 1 through 10 on the first line, including when a note follows. A complete labeled reply such as `Answer: 6` also counts. Other responses remain excluded. Inkling has 837 valid main draws and 586 valid reworded draws. Inspect responses to see the raw text, score and scoring method. The JSON export preserves exact text. CSV exports protect against spreadsheet formulas.

Delta is the model average minus the weighted survey average. The income gap is the higher income average minus the lower income average. Each of the six country and question pairs contributes equally to mean absolute error. The models use 50 draws per prompt in the saved study. The local sampling settings and limitations are under **Method**.

## Add a model

Click **+ Add model** and use **Browse** or paste a folder path. Confirm with **Show models**, then choose the models in the list. The model list starts empty each session. Selecting another folder adds it to the session. Select the same folder again to refresh its contents.

For Ollama, select the folder containing both `manifests` and `blobs`.

- macOS usually uses `~/.ollama/models`. In Finder use Command + Shift + G to reach hidden folders.
- Windows usually uses `%USERPROFILE%\.ollama\models`. Paste that path in File Explorer.
- If you changed `OLLAMA_MODELS`, use that directory. Open [Ollama](https://ollama.com/download) with the same directory and keep its local server running on port 11434. The app checks the selected manifest against the server at run time. If the model changed, add the folder again. For a new model you can run `ollama pull llama3.2:3b` in a terminal.

You can also select a folder containing local text GGUF files, such as `~/.lmstudio/models` or `%USERPROFILE%\.lmstudio\models`. These use the LM Studio llama.cpp runtime or llama-server on PATH. GGUF uses CPU inference and large models may take several minutes to load. On supported Macs, MLX uses LM Studio with the lms CLI and its local server on port 1234.

## Run a new benchmark

Choose a country, question, number of draws and whether to include income groups. **View prompts** shows the exact requests. **Run benchmark** starts fresh draws. For a quick check, use one model, one question and one national draw. Stop run keeps completed responses. The dialog under **Export** offers summary CSV, individual response CSV and JSON.

The survey data are grouped counts and weights from Haerpfer et al. (2022), World Values Survey, Round Seven, Country-Pooled Datafile v6.0, [DOI 10.14281/18241.24](https://doi.org/10.14281/18241.24). The included prepare.R reproduces the grouped survey CSV from the original standard RDS file. The app contains no individual survey records or model weights.
