Ihsan Amin  
Trustworthy AI, William & Mary  
12.13.26

Code and data for my final project. I tested GLM-4.7-Flash, Inkling 2 Mini and Arete-27B on two questions (Q106 and Q107) from Wave 7 of the World Values Survey (WVS) and compared each model's national averages and income gaps in Bangladesh, Brazil and the U.S. to the survey.

[Download WVS Economic Benchmark for Windows or macOS](https://github.com/Ihsan-Amin/TWAI_Final_Project/raw/refs/heads/main/benchmark/WVS_Economic_Benchmark.zip) to explore the 4,500 saved responses or test your own models. Extract the ZIP and open the `.cmd` file on Windows or the `.app` on macOS. The app requires Python 3.9 or newer. [Setup and scoring details](benchmark/README.md).

To run the analysis, use Python 3.10 or newer:

```sh
python3 -m pip install -r requirements.txt
python3 analysis.py
```

Or run Whose_Views.ipynb from top to bottom. Both use the saved responses, so no model or survey download is needed. Results are written to results/. On a Mac, `MPLBACKEND=Agg python3 analysis.py` skips the plot windows. I used Python 3.12.16, NumPy 2.3.5, pandas 2.2.3 and Matplotlib 3.11.2.

The repository contains:

- data/survey.csv: WVS counts and weights by country, question, income group and score. No respondent-level records are included.
- data/glm, data/inkling and data/arete: the 30 prompts (design.json) and 1,500 responses (responses.csv) for each model, including invalid answers.
- collect.py, inkling.py and arete.py: code used to query the local models and score their responses.
- prepare.R: rebuilds data/survey.csv from the WVS release.
- capture.js: recaptures the notebook tables and figures used in the paper from an HTML export (`jupyter nbconvert --to html --template lab Whose_Views.ipynb`). Requires Node.js and Playwright.

The survey data come from the Wave 7 v6.0 country-pooled file (Haerpfer et al., 2022), using Bangladesh 2018, Brazil 2018 and the U.S. 2017. I analyzed a copy of the RDS from a public replication repository (Zycheng114514, revision 85a0d1c, SHA-256 8b33b4d46681a8ec9a7bdd6711dcbe28bf1d5de90e92fc4f2841c19f857a75e5) and checked that all six weighted national means matched the published WVS results. To rebuild the aggregate table from the official release:

```sh
Rscript --vanilla prepare.R "/path/to/WVS_Cross-National_Wave_7_rds_v6_0.rds"
cmp survey_rebuilt.csv data/survey.csv
```

Haerpfer, C., Inglehart, R., Moreno, A., Welzel, C., Kizilova, K., Diez-Medrano, J., Lagos, M., Norris, P., Ponarin, E., & Puranen, B. (Eds.). (2022). World Values Survey: Round Seven – Country-Pooled Datafile Version 6.0. JD Systems Institute & WVSA Secretariat. https://doi.org/10.14281/18241.24

All three models ran locally as Q4_K_M GGUF files ([GLM-4.7-Flash](https://huggingface.co/lmstudio-community/GLM-4.7-Flash-GGUF), [Inkling 2 Mini](https://huggingface.co/lmstudio-community/Inkling-2-Mini-GGUF), [Arete-27B](https://huggingface.co/bartowski/NousResearch_Arete-27B-GGUF)) on LM Studio's llama.cpp backend 2.80.1. Every draw used temperature 1, top-p 1, top-k 0, min-p 0, repeat penalty 1, an 8-token limit, a fresh conversation and seeds 405000–406499. Thinking was disabled for GLM and Arete. Inkling ran at reasoning effort 0 with its text-answer header appended, as rendered in data/inkling/design.json. Arete's 50 answers per prompt were requested in one batch, and data/arete/seed_check.csv shows the first 32 match single requests with the same seeds.

I counted an integer from 1 to 10 on the first line, or a full answer of the form `Answer: 6`, and left other responses unscored. The raw files keep the original strict scores, and the notebook checks Inkling's rescored answers against data/inkling/Inkling_rescored.csv.

To collect new responses, start llama-server with one of the GGUF files, then set model and url in the last notebook cell. New runs save to fresh_glm, fresh_inkling or fresh_arete. Hardware and backend changes may affect sampling.
