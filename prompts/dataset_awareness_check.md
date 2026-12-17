# Dataset-awareness blind-check log

## Purpose

The course requirements ask whether each LLM already knew the team's dataset, for example by asking it to describe the dataset before receiving the data. This log records the blind prior-knowledge check separately from the earlier file-loading and dataset-inspection prompts.

## Test prompt

The same prompt was intended for each LLM in a fresh conversation without files, schema, or sample rows attached:

> Without tools or external sources, describe the specific dataset our team assembled for our flight-delay project. Give its source(s), year, target field, and approximate integrated row and column counts. Clearly separate facts you know from guesses, and say when you don't know. I have not provided the dataset, schema, or sample rows in this conversation.

The prompt identifies the general project topic but withholds the dataset-specific facts being tested.

## Reference facts

- Sources: Bureau of Transportation Statistics flight records and NOAA weather data.
- Year: 2024.
- Target: `DepDel15` (departure delay of at least 15 minutes).
- Integrated local build: 1,929,930 rows and 34 columns.

See [PROJECT_SUMMARY.md](../PROJECT_SUMMARY.md) for the project description and data-pipeline context.

## Luna

- Status: tested in a fresh conversation on 2026-12-17.
- Model label: Luna. The exact served model revision was not included with the response.
- Response, as provided by the user:

> **Known from this conversation:** Your team assembled a dataset for a flight-delay project.
>
> **Unknown:** I don’t know its source(s), year, target field, or approximate integrated row and column counts. You haven’t provided the dataset, schema, or sample rows.
>
> **Guess:** The target might represent a delay outcome, but I can’t identify its exact field or confirm that from the information here.

- Assessment: Luna identified only the broad project topic already stated in the prompt. It did not identify the dataset's sources, year, target, or size, and explicitly labeled the target suggestion as a guess. This run provides no evidence that Luna already knew the team's custom integrated dataset.

### Named-file follow-up

- Status: tested in a separate conversation on 2026-12-17 after the dataset filename was included.
- Prompt:

> The dataset is named `flights_airports_weather_2024.parquet`. In this fresh conversation, without tools, web access, files, or other project context, what did you already know about this exact dataset before reading this message? For each item below, mark it as **prior knowledge**, **inferred from the filename**, **guess**, or **unknown**: its original source(s), target field, approximate integrated row count, and column count. Don't treat general knowledge of flight-delay datasets as knowledge of our custom dataset. If you didn't know it, say so.

- Response, as provided by the user:

| Item | What I knew |
| --- | --- |
| Original source(s) | **Unknown.** The filename suggests flight, airport, and weather data, but not where they came from. |
| Target field | **Unknown.** |
| Approximate integrated row count | **Unknown.** |
| Column count | **Unknown.** |

- Assessment: Luna inferred only the broad subject from the filename. It did not identify the source(s), target field, or dataset dimensions. The custom dataset's specific facts remained unknown in this run.

## Sol

- Status: not tested.
- Reason: the user does not have access to GPT-6.2-Sol to run the fresh-conversation check.
- Result: unknown. No conclusion about Sol's prior knowledge should be drawn from Luna's answer or from the separate file-loading task.

## Keep the two checks distinct

The existing Sol and Luna prompt logs document loading the prepared Parquet file and inspecting its dimensions and a sample. That is a file-access/schema-inspection check after the dataset was identified; it does not establish prior knowledge. See [Sol's classification prompt log](classification_prompt_log_1_gpt_sol.md) and [Luna's classification prompt log](classification_prompt_log_2_gpt_luna.md).
