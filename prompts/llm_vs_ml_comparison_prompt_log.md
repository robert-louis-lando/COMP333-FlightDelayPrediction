# LLM vs. ML comparison — selected user prompts

## 1. Use the final ML model’s holdout

**Prompt:**

> Use the feature-selected variant from the final ML notebook. Take 10,000 flights from that model’s existing test split and have the ML model, Sol, and Luna predict those exact same flights. Use the same predictors and evaluate all three against the same answers and metrics.

**LLM work done:** Exported 10,000 flights from the feature-selected model’s existing test split and verified that their predictors matched the ML model’s inputs.

**Human judgment and reason:** I specified the model variant, row count, predictors, and scoring rules so the LLM could prepare a usable comparison without inventing a new split or changing the model.

## 2. Build the LLM feature CSV and labeled examples

**Prompt:**

> Make a `features.csv` for Sol and Luna with those 10,000 flights and the same feature columns the ML model uses. Preserve the flight IDs and leave the true `DepDel15` values out of the test CSV. Give both LLMs a separate, small set of labeled examples from the ML training split so they can see what `0` and `1` mean.

**LLM work done:** Prepared identical test CSVs for Sol and Luna with 13 predictors and no test labels, plus a separate file with 12 labeled training examples.

**Human judgment and reason:** I asked for only a few labeled examples to keep the prompt small. I wanted to show the models how the target was used without sending the entire training dataset or revealing the held-out answers.

## 3. Run the batches without manual follow-up

**Prompt:**

> In the blind-test folder one directory above the repo, make separate folders for Luna and Sol. Put the feature CSV, labeled examples, and prompt in each folder. Write a Python script that sends one batch at a time, validates and saves the probabilities and classes, and automatically moves on until all 10,000 predictions are done. Make it resume from the last saved row if interrupted.

**LLM work done:** Built a resumable Python runner that validates and saves each batch to a separate CSV for each model. Tested retry and resume with mock responses.

**Human judgment and reason:** I gave the LLM precise instructions about the folders, inputs, output format, and resume behavior so it could produce something functional for this task. The script didn’t need to be a perfect or general-purpose tool. I wanted it to simplify the real work: running the LLMs on the data and then comparing their predictions with the ML model.
