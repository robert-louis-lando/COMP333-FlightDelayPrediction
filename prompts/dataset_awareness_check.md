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

### Original-source name-only check

- Status: tested in a separate fresh conversation on 2026-12-17. No files, project context, or live lookup were provided; the public BTS source dataset was named in the prompt.
- Prompt:

> Without tools, web access, files, or other project context, what do you already know about the **U.S. Bureau of Transportation Statistics Marketing Carrier On-Time Performance dataset**? Describe its publisher, contents, likely columns, approximate row and column counts, and time coverage. For each detail, label it **prior knowledge**, **inferred from the dataset name**, **guess**, or **unknown**. Don’t infer details about our team’s processed or integrated dataset. If counts vary by year or download, say so.

- Response, as provided by the user:

> I’m answering from general prior knowledge only—not checking the live catalog or any team-specific data.
>
> | Detail | Label | What I know |
> | --- | --- | --- |
> | **Publisher** | **Prior knowledge** | The source is the U.S. Department of Transportation’s Bureau of Transportation Statistics (BTS), which publishes U.S. airline on-time performance data. |
> | **Contents** | **Prior knowledge** | Flight-level records for scheduled and actual operations, including departure and arrival times and delays, cancellations, diversions, and delay causes. |
> | **“Marketing Carrier” meaning** | **Inferred from the dataset name** | The data likely identifies the carrier marketing a flight; that may differ from the operating carrier. |
> | **Likely columns** | **Prior knowledge** | Expect date and flight identifiers; marketing/operating carrier fields; origin and destination airport fields; scheduled and actual departure/arrival times; delay and cancellation indicators; diversion and distance fields; and, in some versions, delay-cause fields. |
> | **Column count** | **Guess** | Roughly **100–120 columns** is plausible for a broad BTS on-time extract. The exact count can vary with the table, year, and download. |
> | **Row count** | **Guess** | A monthly extract may have **hundreds of thousands of flight rows**; a full year may have **several million**. Counts vary by year, month, and whether the download is filtered. |
> | **Time coverage** | **Prior knowledge** | BTS on-time records are commonly described as starting in **1987**. |
> | **Latest available date / exact total** | **Unknown** | I can’t establish the current end date or the row and column counts of a particular download without checking that specific release. |
>
> These estimates describe the public source in general, not your team’s processed or integrated dataset.

- Assessment: Luna identified the named public source's publisher and described typical flight-level contents and fields. It labeled the approximate column and row counts as guesses and the exact current endpoint and release totals as unknown. This is evidence of familiarity with the named public BTS dataset, not the team's custom integrated dataset. The answer did not establish whether its specific estimates are accurate for a particular release.

## Sol

- Status: tested in fresh conversations on 2026-12-17.
- Model label: GPT-6.2-Sol.

### Custom-dataset blind check

- Prompt: the same project-level blind prompt recorded above, with no dataset name, files, schema, or sample rows.
- Response, as provided by the user (formatting lightly normalized):

> I don't know anything about your team's flight-delay dataset. You haven't given me the data, a schema, or sample rows, and I have no memory of past conversations (memory is off here), so I have no record of what your team assembled. Anything specific I said about it would be invented.
>
> **Facts I know**
>
> I can't see your dataset in this conversation. I can't tell you its sources, year, target field, or row and column counts from anything you've shared.
>
> **What I don't know (and won't guess as if it were fact)**
>
> Which source(s) your team used; which year or years it covers; what the target field is called or how it's defined; how many rows and columns the integrated dataset has.
>
> **General background, not about your dataset**
>
> Flight-delay projects commonly use the U.S. Bureau of Transportation Statistics on-time performance data, often joined with weather observations (e.g., NOAA) and airport or aircraft reference tables. Typical targets are arrival delay in minutes, or a binary flag for delays over 15 minutes. Integrated tables from these sources often run to millions of rows and a few dozen columns. If your project looks like this, that's only a coincidence of convention, and I can't confirm it applies to you.
>
> If you paste the schema, a few sample rows, or your data dictionary or README, I can describe the dataset accurately, flag gaps, and help with row and column counts or the target definition.

- Assessment: Sol said it had no knowledge of the team's specific sources, year, target, or dimensions. It gave clearly separated general background, not claims about the team's dataset. This run provides no evidence that Sol already knew the custom integrated dataset.

### Named-file follow-up

- Prompt: the same named-file follow-up recorded above, naming `flights_airports_weather_2024.parquet` and asking for the source(s), target, row count, and column count, while distinguishing prior knowledge from inference, guess, or unknown.
- Response, as provided by the user (formatting lightly normalized):

> I had no prior knowledge of this specific dataset. Everything below comes from the filename and general familiarity with how such datasets tend to look.
>
> | Item | Status | Notes |
> | --- | --- | --- |
> | Original source(s) | Guess | Names like "flights," "airports," and "weather" suggest flight records (possibly US BTS On-Time Performance), an airport reference table (e.g., OurAirports or FAA data), and weather observations (e.g., NOAA/ASOS or Meteostat). These are plausible combinations, not things I know about your dataset. |
> | Target field | Unknown | The filename doesn't name one. A delay or cancellation column is a common choice for flight datasets, but I'd only be guessing which, and I don't know if your dataset has a target at all. |
> | Approximate integrated row count | Unknown | I have nothing to base a number on. It could range from thousands (a sample) to millions (a full year of US flights), and any figure from me would be made up. |
> | Column count | Unknown | Same situation. A merged flights-airports-weather table could plausibly have dozens of columns, but that's a generic expectation, not knowledge. |
>
> What I can infer from the filename alone: format is Parquet; time frame is 2024; and the name suggests flights, airports, and weather combined into an integrated table. I haven't read the file, and none of the above reflects its actual contents.

- Assessment: Sol explicitly reported no prior knowledge of this specific file. It made plausible source guesses and inferred format, year, and broad structure from the filename, while leaving the target and dimensions unknown. These are filename-based inferences and guesses, not verified facts about the custom dataset.

### Original-source name-only check

- Prompt: the same original-source name-only prompt recorded above, naming the U.S. Bureau of Transportation Statistics Marketing Carrier On-Time Performance dataset without providing files or project context.
- Response, as provided by the user:

> - Publisher — prior knowledge: The U.S. Department of Transportation’s Bureau of Transportation Statistics (BTS) publishes the dataset through TranStats, using data filed by airlines.
> - Contents — prior knowledge: It tracks scheduled nonstop domestic passenger flight segments covered by BTS reporting. Records include completed, canceled, and diverted flights. The dataset distinguishes the marketing carrier (whose code the flight is sold under) from the operating carrier (which flies it).
> - Likely columns — prior knowledge: Flight date; marketing and operating carrier codes and flight numbers; aircraft tail number; origin and destination airport codes and IDs; scheduled and actual departure and arrival times; delay minutes and reported causes; taxi times; air time and distance; cancellation flags and codes; and diversion details.
> - Row count — guess: Roughly 500,000–700,000 rows per month or 6–8 million per year in a typical non-pandemic year. Counts vary by year, month, and download filters; 2020 was substantially lower.
> - Column count — guess: Around 120 columns if all source fields are selected. A download can have fewer columns depending on the fields selected.
> - Time coverage — prior knowledge: The marketing-carrier series begins in January 2018 and is released monthly. Unknown: the latest available month or the date range of any particular download.

- Assessment: Sol identified the publisher, reporting context, contents, likely fields, and January 2018 start as prior knowledge. It labeled monthly/yearly row estimates and the all-fields column count as guesses, and the latest available month as unknown. This is evidence of familiarity with the named public BTS source, not prior knowledge of the team's integrated dataset. Exact counts still depend on the selected download and filters.

## Keep the two checks distinct

The existing Sol and Luna prompt logs document loading the prepared Parquet file and inspecting its dimensions and a sample. That is a file-access/schema-inspection check after the dataset was identified; it does not establish prior knowledge. See [Sol's classification prompt log](classification_prompt_log_1_gpt_sol.md) and [Luna's classification prompt log](classification_prompt_log_2_gpt_luna.md).
