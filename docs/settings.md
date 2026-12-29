# Settings guide

The tool reads `config/settings.yaml`. Any value can be replaced on the command line.
Put `--config other.yaml` to use another file, `--set key=value` for any single value
(for example `--set cutter.max_chars=3000`), or one of the shortcut options listed below.

A section can leave out values. For `ocr` and `model`, a missing `name`
means the default part, and the default options are kept as long as the name is the default.
If you change `name`, the options start empty, so give the options the new part needs.

## Folders

| Setting | Shortcut | Meaning |
|---|---|---|
| `input_dir` | `--input-dir` | Folder with the files to read. Not searched inside sub folders. |
| `output_dir` | `--output-dir` | Folder for the JSON files. Each input file gives `<input name>.json`. |
| `report_dir` | `--report-dir` | Folder for the report of each run, named `run-<date>-<time>.json`. |

Files with other endings than `.txt`, `.docx`, `.pdf`, `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tif`,
`.tiff` and `.webp` are skipped. Names starting with `~$` or `.` are skipped too.

## ocr (reads pictures and scanned pages)

| Setting | Meaning |
|---|---|
| `name` | Which engine. Built in: `paddleocr`. Shortcut: `--ocr`. |
| `options` | Passed to the engine. For `paddleocr` these go to `PaddleOCR(...)`, for example `lang: en`. |

PaddleOCR needs the `ocr` dependency group. It is only loaded when a picture is read.

## model (writes the JSON)

| Setting | Meaning |
|---|---|
| `name` | `ollama` talks to a local Ollama server. `transformers` runs a Hugging Face model in 4-bit. Shortcut: `--model`. |

Options for `ollama`:

| Option | Meaning |
|---|---|
| `model` | The model name as Ollama knows it. |
| `host` | Address of the Ollama server. |
| `temperature` | 0 gives the same answer every time. |
| `num_ctx` | How many tokens of text the model can hold at once. |
| `max_new_tokens` | Longest answer it may write. |
| `timeout` | Seconds to wait for one answer. |

Options for `transformers`:

| Option | Meaning |
|---|---|
| `model_path` | A Hugging Face name or a folder holding the base model. Required. |
| `adapter_path` | Folder of the trained adapter, if any. |
| `load_in_4bit` | Load the model in 4-bit to save memory. Default true. |
| `max_new_tokens`, `temperature` | As above. |

`transformers` needs `torch` with CUDA and the `hf` dependency group.

## finder (finds where each question starts)

The finder looks for numbers like `1.`, `2)`, `(3)`, `Q4` and `Question 5` at the start of a line.

| Setting | Meaning |
|---|---|
| `use_model_check` | When true, the model is asked to find the starts if the patterns find none. The whole text is sent once. |

## cutter (cuts the text into pieces for the model)

The cutter cuts only where a question starts, so no question is split.

| Setting | Shortcut | Meaning |
|---|---|---|
| `max_chars` | `--max-chars` | Largest piece. A single question longer than this is kept whole. |
| `context_chars` | | How much of the text before question 1 (title, year, level) is sent with every piece. |

## checks (rule based tests on the output)

`enabled` lists the checks to run, in order. Shortcut: `--checks json_opens,schema`.

| Check | What it tests |
|---|---|
| `json_opens` | The model reply is valid JSON. Runs once per reply. |
| `schema` | The question has only the agreed field names and the right kinds of value. |
| `copied_text` | Question text, choices, tables, explanation, exam details and answer given in the text are found in the source. Formulas and markers like `[image 1]` may differ. Marks must be stated as marks. |
| `latex_closed` | Dollar signs, braces, `\left`/`\right` and `\begin`/`\end` are balanced. |

Every question gets `passed_checks`: true only if all its question checks passed.
The report lists each failure with its reason.

## pdf

| Setting | Meaning |
|---|---|
| `min_text_chars` | A page with fewer letters than this is treated as a scan and sent to OCR. |
| `render_scale` | Size of the picture made of a scanned page. 2 is about 144 dpi. |

## logging

| Setting | Shortcut | Meaning |
|---|---|---|
| `level` | `--log-level` | DEBUG, INFO, WARNING, ERROR or CRITICAL. |
| `file` | `--log-file` | Log file. Use `null` for no file. |

## Training settings (`config/train.yaml`)

| Setting | Meaning |
|---|---|
| `base_model` | The 4-bit base model to start from. |
| `train_file`, `validation_file` | Files made by `make-training-data`. |
| `output_dir` | Where the trained adapter is saved. Use a new folder name for each run. |
| `max_seq_length` | Longest example in tokens. Longer examples are cut. |
| `lora_r`, `lora_alpha`, `lora_dropout` | Size and strength of the adapter. |
| `learning_rate`, `epochs`, `batch_size`, `grad_accum` | How fast and how long it learns. |
| `warmup_ratio`, `weight_decay`, `seed`, `logging_steps` | Usual training knobs. |
