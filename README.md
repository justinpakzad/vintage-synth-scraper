# Vintage Synth Scraper
A scraper that fetches vintage synth data from [Vintage Synth Explorer](https://www.vintagesynth.com) and [Synth DB](http://www.synth-db.com/). 

## Installation
```bash
pip install -r requirements.txt
```

## Usage
```bash
python main.py
```

### Arguments

- `-vs`, `--vintage_synth` - Scrape only Vintage Synth Explorer
- `-sd`, `--synth_db` - Scrape only Synth Database  
- `-t`, `--transform` - Transform and clean datasets into single file (enabled by default)

By default, the scraper fetches data from both sites and transforms the results into a cleaned, merged dataset.

## Output

Raw scraped data is saved to the `data/` directory:
- `vintage_synth.json` - Raw data from Vintage Synth Explorer
- `synth_db.json` - Raw data from Synth Database
- `vintage_synths_cleaned.json` - Merged and transformed dataset (when transform flag is enabled)


## Note
The scraper makes a lot of HTTP requests and may take a few minutes to complete. When I have more time I would like to implement an async solution to speed things up.