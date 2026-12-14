# Whose Views Make the National Average?

Ihsan Amin  
Trustworthy AI, William & Mary  
12.13.26

For this project I tested GLM-4.7-Flash, Inkling 2 Mini and Arete-27B on two questions from Wave 7 of the World Values Survey. I wanted to see how accurately each model replicated the national average and the difference between lower and higher income respondents in Bangladesh, Brazil and the U.S.

## Running the analysis

The completed notebook is **Whose_Views.ipynb**. Its code cells include the calculations and plots. The saved responses are enough to run everything in the paper without a model, API key or new survey download.

From the repository root, use Python 3.10 or newer and run the following, or run the notebook from top to bottom with Jupyter.

```sh
python3 -m pip install -r requirements.txt
python3 analysis.py
```

I used Python 3.12.16, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.11.2. The Python script contains the same analysis as the notebook. It writes CSVs and the plots to results. Close the plot windows to advance if running interactively. For a noninteractive run on a Mac use `MPLBACKEND=Agg python3 analysis.py`. The last notebook cell is for optional new calls only and is blank by default.

## Where the numbers came from

The data folder contains the inputs. Running the analysis creates the files in `results/`. The optional screenshot step creates `outputs/`.

| File | Contents |
|---|---|
| data/survey.csv | Aggregated WVS counts and weights by country, question, income group and score |
| data/glm, data/inkling and data/arete | Each contains design.json with 30 prompts and responses.csv with 1,500 draws, including invalid answers. Arete’s templates.json also gives the local chat template output for each prompt |
| collect.py, inkling.py, arete.py | Code to run the three local models and score their responses |
| prepare.R | Optional conversion of the original WVS RDS to the included group counts |
| results/cells.csv | All 108 sets of counts, means, distribution SDs, standard errors, endpoint shares and response probabilities |
| results/counts.csv and national.csv | Tables 1 and 2 |
| results/distributions.csv | Percent at either endpoint and total variation distances |
| results/gaps.csv and gap_se.csv | Table 3 and the standard errors for Figure 2 |
| results/errors.csv and mae.csv | Gap errors by country and question and averages by question |
| results/scoring.csv and scoring_detail.csv | Table 5 and the estimates under both scoring rules |
| results/common_draws.csv and resampling.csv | Matched draws and 10,000 simulations for each set of group sizes |
| results/common_seeds.csv | The original prompt and seed combinations valid for all three models |
| results/without_us.csv | Wording and original prompt errors for Bangladesh and Brazil alone |
| outputs | Direct screenshots of the notebook outputs, including the three sets of raw responses in Table 4 |

The figures and tables in the report are screenshots from the notebook exported with nbconvert's lab template. I captured the displayed pandas tables and Matplotlib output cells directly. The PNGs in results are also available from the plotting cells. To recreate the screenshots, install Jupyter nbconvert, Node.js, Playwright and its Chromium browser. Run these commands from the repository root using the executed notebook.

```sh
jupyter nbconvert --to html --template lab Whose_Views.ipynb
node capture.js
```

## Survey sample

I used the standard Wave 7 v6.0 country-pooled R file dated April 30, 2024. I used B_COUNTRY_ALPHA and A_YEAR to select BGD 2018, BRA 2018 and USA 2017. Q106 runs from more equal incomes to greater incentives for individual effort. Q107 runs from more private to more government ownership. Q288 gives the household's self-placement on a ten-step scale within the country. No respondent-level records are included here.

Haerpfer, C., Inglehart, R., Moreno, A., Welzel, C., Kizilova, K., Diez-Medrano, J., Lagos, M., Norris, P., Ponarin, E., & Puranen, B. (Eds.). (2022). *World Values Survey: Round Seven – Country-Pooled Datafile Version 6.0*. JD Systems Institute & WVSA Secretariat. [DOI 10.14281/18241.24](https://doi.org/10.14281/18241.24).

The [WVS documentation](https://www.worldvaluessurvey.org/WVSDocumentationWV7.jsp) includes the questionnaire, codebook and weighted results by country. I analyzed a copy of the v6.0 RDS in the public replication repository by Zycheng114514, *Institutional Trust as a Buffer Against Perceived Immigration Threats*, revision 85a0d1ce1e08b0fc34c067d693c9d053e127e1cf. The RDS had SHA-256 8b33b4d46681a8ec9a7bdd6711dcbe28bf1d5de90e92fc4f2841c19f857a75e5. I checked its internal DOI and version and matched all six weighted national means in the WVS *Results by Country*, version 6.0, to two decimal places. The notebook checks the published national means. Published weighted totals can differ from raw counts.

To rebuild the aggregate table from the official release, download the standard RDS file from WVS, extract it and run the following commands. I used base R 4.5.3.

```sh
Rscript --vanilla prepare.R "/path/to/WVS_Cross-National_Wave_7_rds_v6_0.rds"
cmp survey_rebuilt.csv data/survey.csv
```

Score 0 in the aggregate file counts nonresponses. I excluded those rows for the item under consideration. The national calculation keeps all valid item answers, including households on steps 5 and 6 and those missing Q288. For each gap, I required 50 valid human responses in each of steps 1–4 and 7–10 taken as two groups. All six comparisons qualified. The variable n is a count, w is the sum of W_WEIGHT and w2 is the sum of its squares. W_WEIGHT equals 1 for every respondent in Bangladesh.

## Scoring and uncertainty

- For each of six country and question pairs I used 50 draws with no income specified, 50 lower income draws and 50 higher income draws. The numbered prompts used steps 1 through 4 and 7 through 10, respectively. The 600 additional draws per model used the bottom and top four steps in words. The national prompt stayed the same, so I only reran the two income prompts.
- After inspecting the outputs I expanded the scoring rule for all three models. I counted a single integer from 1 to 10 on the first line, even when additional lines followed. I also accepted an entire answer formatted as `Answer: 6` with any integer in range. I removed surrounding whitespace and excluded all other answers without replacement. Each valid draw had equal weight. Table 5 compares this rule to requiring just the integer in the entire response. The raw files retain the original strict scores. The notebook verifies all 1,500 Inkling scores against data/inkling/Inkling_rescored.csv. For a fresh run, update that audit file or omit the saved-file check in the first cell.
- I calculated the gap as the higher income mean minus the lower income mean and used each of the six gaps once in the mean absolute error. The baseline assigns both groups the same national mean. Its gap error equals the absolute value of the WVS gap.
- For a weighted mean m, I estimated its variance as n/(n−1) times the sum of w2 × (score−m)² across scores, divided by the square of the total weight. I added the group mean variances for each gap. Figure 2 uses ±1.96 standard errors. These intervals treat survey responses as independent and omit stratification and clustering. Model intervals cover sampling variation among valid draws for the same prompt.
- For the sample size check I drew multinomial counts using each group's WVS probabilities and the number of valid responses for that model. Each repetition covers all 12 income groups and produces one MAE. I used seed 405 for GLM and continued the sequence for Inkling. Both GLM and Arete had 50 valid answers per income group, so I reset the seed to 405 for Arete to use the same resamples. The range in the report is the middle 95% of 10,000 MAEs per model. It holds the survey distributions fixed.

## Optional new model calls

I used the Q4_K_M files from [GLM-4.7-Flash](https://huggingface.co/lmstudio-community/GLM-4.7-Flash-GGUF), [Inkling 2 Mini](https://huggingface.co/lmstudio-community/Inkling-2-Mini-GGUF) and [Arete-27B](https://huggingface.co/bartowski/NousResearch_Arete-27B-GGUF) on the same Mac with LM Studio's llama.cpp backend 2.80.1, build b1-29b52d3. I kept the original GLM and Inkling draws and ran Arete with the same user prompts and seeds. All three runs used temperature 1, top-p 1, top-k 0, min-p 0, repeat penalty 1, a limit of 8 tokens, a fresh conversation per response and the same seeds 405000–406499. No WVS answers or previous conversations went into the prompts.

I used the chat completions endpoint with thinking disabled for GLM and Arete. During setup, the first Inkling chat requests used the token budget without returning a visible answer. I stopped that setup attempt and started Inkling’s study run over from the beginning. Setup checks are excluded from the results. I used the bundled Inkling template at effort 0 and appended the model's own text-answer header `<|message_model|><|content_text|>` to start a text response. I used the local completion endpoint for this step. The file data/inkling/design.json includes the exact rendering. This supplies no score and does not force a numeric response. [Thinking Machines documents its effort settings here.](https://tinker-docs.thinkingmachines.ai/tinker/serving/features/) The models use different response formats and may respond differently to the short token limit.

Start one model at a time. Enter the local llama-server executable path and the path to the matching GGUF file below. I used port 18058 for GLM, 18059 for Inkling and 18062 for Arete. For Arete I used memory mapping with weight repacking disabled. The initial setup with the default settings was stopped before any answers were recorded. To reduce repeated reads of the weights, I ran all 30 Arete prompts from the beginning in batches after testing single requests. No test calls count toward the 1,500 draws. The 32 completed single-request answers in data/arete/seed_check.csv match the first 32 batched answers. These test draws are only used to check the seed mapping. Each request asks for 50 completions of one prompt. The parent uses the starting seed and the other completions use consecutive seeds. I sort by choice index before saving. The [llama.cpp implementation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/server-task.h) describes how it sets the seeds. A batch shares a prompt, and each completion samples separately without seeing the others. Batching can change floating point results. The collector checks all 50 choice indices. The command below selects the Arete options by port.

```sh
SERVER=""
MODEL=""
PORT=18058
if [ -n "$SERVER" ] && [ -n "$MODEL" ]; then
  set -- -c 1024 -np 1
  if [ "$PORT" = 18062 ]; then set -- -c 12800 -np 50 -kvu -cram 0 -ctxcp 0 --no-warmup --no-repack --load-mode mmap; fi
  "$SERVER" "$@" -m "$MODEL" -t 4 -ngl 0 --host 127.0.0.1 --port "$PORT" --device none --fit off --no-op-offload --no-kv-offload --no-webui --reasoning off --jinja
fi
```

In the last notebook cell set model to `"GLM"`, `"Inkling"` or `"Arete"` and url to the matching local address, e.g. `"http://127.0.0.1:18059"`. Run that cell with the matching model loaded. It saves to fresh_glm, fresh_inkling or fresh_arete. Stop the server with Control-C before switching models. Each collector resumes a partial run in the same folder. Use a separate copy of this project and replace data/glm, data/inkling and data/arete in that copy with the respective new folders to analyze new draws. Hardware and backend changes may affect sampling.
