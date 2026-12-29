# json-extractor

Reads exam past question files (`.txt`, `.docx`, `.pdf`, images) and writes one JSON file per input
file, with each question split into fields. A local language model does the reading.

## Set up

You need Python 3.12 and [uv](https://docs.astral.sh/uv/).

```
uv sync
```

This installs the light packages (the `dev` and `run` groups). The heavy ones are separate:

| Group | For | Install |
|---|---|---|
| `ocr` | Reading scans and pictures with PaddleOCR | `uv sync --group ocr` |
| `hf` | Running a Hugging Face model in 4-bit (also install torch with CUDA) | `uv sync --group hf` |
| `train` | Fine-tuning. Meant for Google Colab, see `notebooks/train_colab.ipynb` | |

## Run

Put files in `input/`, then:

```
uv run json-extractor run
```

JSON files go to `output/` and a run report to `reports/`. By default the tool uses a local
Ollama server and the model named in `config/settings.yaml`. Change any setting in that file or on
the command line, for example:

```
uv run json-extractor run --input-dir papers --max-chars 3000 --set model.options.model=mistral:7b
```

All settings are explained in `docs/settings.md`.

## Output

Each question has these fields: `question_number`, `question_text`, `answer_choices`, `tables`,
`diagrams`, `explanation`, `subject`, `topic`, `exam_name`, `exam_year`, `exam_level`, `marks`,
`difficulty`, `answer_in_text`, `model_answer`, `answers_agree`, `passed_checks`.

Missing facts are `null`. `tables`, `diagrams` and `answer_choices` are empty lists when there is
nothing. `answers_agree` is computed by the tool from `answer_in_text` and `model_answer`.

## Score a run

Put correct JSON files (same names as the output files) in a folder, then:

```
uv run json-extractor evaluate --gold-dir gold --predictions-dir output --report reports/run-XXXX.json
```

## Train

1. Put practice texts in `texts/` as `name.txt` and the correct questions in `labels/` as `name.json`.
2. `uv run json-extractor make-training-data --texts-dir texts --labels-dir labels --out-dir data`
3. Upload the project and `data/` to Colab and follow `notebooks/train_colab.ipynb`.
4. Point the `transformers` model at the downloaded adapter in your settings.

## Tests

```
uv run pytest
uv run pytest --cov
uv run pytest -m real_model -s
```

The last command talks to a real local Ollama model and is left out by default.
