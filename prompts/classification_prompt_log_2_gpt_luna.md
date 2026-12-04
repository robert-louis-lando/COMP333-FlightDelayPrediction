# Classification workflow: LLM prompt log (GPT-Luna)

## 1. Data integration

**What I asked the LLM**  
“Help me load and inspect the integrated 2024 flight, airport, and weather dataset so I can use it for a flight-delay classification model. Check that the file exists and show me its dimensions and sample rows.”

**What Luna produced**  
Loaded the prepared integrated Parquet, checked the expected path and a parent-directory fallback, and displayed its dimensions and a sample. The saved run showed **1,929,930 rows and 34 columns**.

**Luna review**  
Using the integrated Parquet keeps this notebook focused on classification instead of duplicating the upstream joins. The explicit missing-file error and preview are useful. The original path lookup is tied to a couple of working-directory assumptions; the later notebook adds a Google Colab path, which is practical for the project. I’d prefer locating the project root or accepting a data path so the notebook works reliably from more locations.

**How I validated it**  
The saved notebook output shows the data path, dimensions, and a preview. I checked that the path points to the pipeline’s integrated output.

**What changed based on my own judgment**  
I kept the prepared Parquet as the classifier’s input. Repeating the joins in the notebook would duplicate pipeline logic and make the modeling experiment harder to reproduce.

## 2. Data preparation: cleaning, transformation, and feature selection

**What I asked the LLM**  
“Prepare this mixed flight and weather dataset for a neural network. Exclude columns that would leak the target, convert numeric and date values, encode categoricals, handle missing data, then try scaling, date feature extraction, and feature selection.”

**What Luna produced**  
Built and compared four input variants: a raw baseline that removes `WeatherDelay`, converts numeric and date fields, ordinal-encodes categoricals, and fills missing values with zero; a cleaned version that drops incomplete rows and removes `wind_gust` and `wet_bulb_temperature`; a transformed version that scales numeric features, expands dates into month/day/day-of-week, and one-hot encodes categoricals; and a reduced-feature version that removes descriptive airport and station fields.

**Luna review**  
Removing `WeatherDelay` is an important first step because it directly describes the target outcome. The progressive variants are a useful, understandable way to explore how cleaning and representation affect a small neural-network experiment. There are important limitations: ordinal encoding makes category IDs look ordered, and the raw variant fits that encoder before the train/test split. Filling every missing value with zero can confuse missingness with a real measurement. Dropping all incomplete rows can shrink or bias the sample, while dense one-hot encoding can use a lot of memory. Also, `DepTime` is the actual departure time, and weather fields may describe conditions observed after the prediction would have to be made; removing `WeatherDelay` alone does not make the inputs safe for a pre-departure prediction. I’d define prediction-time features explicitly and fit all learned preprocessing on training data only.

**How I validated it**  
I reviewed the notebook’s transformations and compared the saved F1 outputs where available. In that saved run, binary F1 was **0.1967** for the raw variant, **0.2095** for cleaned, **0.2299** for transformed, and **0.2214** for reduced features. The notebook does not preserve a clean, directly comparable experiment: dropping rows changes the cohort, and the variants do not all use identical feature sets and samples.

**What changed based on my own judgment**  
I removed `WeatherDelay` because using the recorded cause of delay to predict the delay label would leak outcome information. I kept the preparation variants as experiments rather than assuming the smallest feature set was best. The transformed variant had the strongest saved binary F1, so I kept scaling and date/calendar features as a reasonable direction to pursue, while recognizing that the experiment did not isolate the effect of each change.

## 3. Modeling

**What I asked the LLM**  
“Build a PyTorch binary classifier for `DepDel15` using these prepared features. Account for class imbalance, train it in batches, and let me compare performance across the preparation variants.”

**What Luna produced**  
Used a feed-forward PyTorch network with two ReLU hidden layers, dropout, and one output logit. The workflow uses `BCEWithLogitsLoss` with a positive-class weight, Adam, and shuffled mini-batches. The same basic network setup is reused for the preparation variants. Later notebook updates add validation-based early stopping with best-weight restoration and optional CUDA/ROCm device support.

**Luna review**  
This is a reasonable, compact neural-network baseline for an imbalanced binary target. `BCEWithLogitsLoss` is numerically appropriate for a single binary logit, and mini-batches make training on this dataset manageable. Keeping the architecture and optimizer consistent makes the comparisons easier to interpret. The positive-class weight is computed from the training labels, which is preferable to weighting from the full dataset. The current training function also holds out validation rows from the training set and restores the best validation-average-precision epoch. I’d still compare against a simple logistic-regression baseline, track validation loss or another stopping criterion alongside AP, and ensure every feature is available at prediction time. One-hot encoding many high-cardinality fields may also make the network input unwieldy.

**How I validated it**  
I checked the notebook’s model, loss, optimizer, batch loaders, and later early-stopping/device code against PyTorch’s standard binary-classification workflow. The saved early experiment logs training loss and F1; I did not rerun the current notebook.

**What changed based on my own judgment**  
I kept a modest network and class weighting because they provided a straightforward first PyTorch model without oversampling or a complex architecture. Later, I kept early stopping because a fixed 200-epoch run could waste time or continue after validation performance stopped improving. The best-checkpoint restore gives us a practical safeguard while training multiple variants.

## 4. Testing

**What I asked the LLM**  
“Split the data reproducibly while preserving the class balance, evaluate predictions on held-out data, report useful F1 metrics, and compare the results from each preparation approach.”

**What Luna produced**  
Used an 80/20 `train_test_split` with `random_state=42` and `stratify=y`. The notebook fits the transformed variant’s `ColumnTransformer` on the training data and applies it to the test data. Evaluation runs in inference mode, applies a 0.5 probability threshold, and reports binary and macro F1. The notebook also compares the four variants’ saved metrics and training-loss histories.

**Luna review**  
A fixed stratified split makes the experiment repeatable and keeps the test class proportions near the full dataset’s proportions. Fitting the transformed preprocessor on training data only is the right pattern. Binary and macro F1 reveal more about the minority class than accuracy alone. The main caveat is that the 0.5 threshold is arbitrary for an imbalanced problem, and using the test split to compare many variants makes the reported test scores part of model selection rather than a final unbiased evaluation. The preparation variants also use different row populations, so their scores are not strictly like-for-like. I’d create a validation split for model/threshold selection, reserve the test set for a single final evaluation, and compare variants on the same eligible rows. A chronological holdout would also be valuable if the goal is performance on future flights.

**How I validated it**  
I reviewed the split, preprocessing fit/transform order, inference-mode evaluation, and F1 calculations. The saved output shows the transformed variant ahead of the raw and reduced variants on binary F1, but I treat that as exploratory evidence, not a final model comparison.

**What changed based on my own judgment**  
I kept the reproducible stratified split because a month-based split gave us concern about changing class proportions and wasn’t the random baseline we wanted to start with. I kept both binary and macro F1 so we could see performance beyond overall accuracy. We stuck with the transformed-input experiment because it had the best saved binary F1, while keeping the other variants for reference. The test set and split are sufficient for an initial course-project experiment, but a validation-based comparison and future-time holdout would be better before making stronger claims.
