import re
from pathlib import Path
import polars as pl
from transformations.mappings import (
    oscillator_mappings,
    multi_timbral_mappings,
    column_rename_mapping,
)


def map_synth_db_cols(df: pl.DataFrame, mapping: dict[str, str]) -> pl.DataFrame:
    """
    Selects and rename columns in synth database DataFrame.

    Args:
        df: Polars DataFrame containing synth data
        mapping: Dictionary mapping old column names to new names

    Returns:
        DataFrame with selected columns renamed according to mapping
    """
    cols = [
        "model",
        "description",
        "brand",
        "produced",
        "filter (vcf)",
        "envelope (vca)",
        "arpeggiator",
        "drums",
        "lfo",
        "memory",
        "multitimbral",
        "oscillators",
        "recording",
        "sampler",
        "sequencer",
        "keys",
        "midi",
        "src_system",
        "fx",
    ]

    df = df.select(cols).rename(mapping)
    return df


def clean_str_cols(df: pl.DataFrame) -> pl.DataFrame:
    """
    Clean string columns by replacing placeholder values with nulls.

    Args:
        df: Polars DataFrame to clean

    Returns:
        DataFrame with cleaned string columns
    """
    string_cols = [
        col_name for col_name, dtype in zip(df.columns, df.dtypes) if dtype == pl.String
    ]
    return df.with_columns(
        [
            pl.when(
                pl.col(col).str.to_lowercase().str.strip_chars().str.contains("none")
                | pl.col(col).str.to_lowercase().str.strip_chars().str.contains("n/a")
            )
            .then(None)
            .otherwise(pl.col(col))
            .alias(col)
            for col in string_cols
            if col not in ["description", "model"]
        ]
    ).with_columns([pl.col(col).replace("", None) for col in string_cols])


def assign_priority_source(df: pl.DataFrame) -> pl.DataFrame:
    """
    Add priority column based on source system.

    Args:
        df: Polars DataFrame containing src_system column

    Returns:
        DataFrame with added priority column
    """
    return df.with_columns(
        pl.when(pl.col("src_system") == "vintage_synths")
        .then(1)
        .otherwise(0)
        .alias("priority")
    )


def parse_production_years(df: pl.DataFrame) -> pl.DataFrame:
    """
    Extract production year range from date string.

    Args:
        df: Polars DataFrame containing dateproduced column

    Returns:
        DataFrame with year_produced_start and year_produced_end columns
    """
    pattern = r"\b\d{4}\b"
    return (
        df.with_columns(
            pl.col("dateproduced")
            .str.extract_all(pattern=pattern)
            .alias("years_produced")
        )
        .with_columns(
            pl.col("years_produced")
            .list.get(0, null_on_oob=True)
            .alias("year_produced_start")
            .cast(pl.Int16),
            pl.col("years_produced")
            .list.get(-1, null_on_oob=True)
            .alias("year_produced_end")
            .cast(pl.Int16),
        )
        .drop("years_produced", "dateproduced")
    )


def extract_oscillator_count(text: str | None) -> int | None:
    """
    Extract numeric oscillator count from text description.

    Args:
        text: Text description of oscillators

    Returns:
        Number of oscillators, or None if count cannot be determined
    """
    text = str(text).strip()

    if not text:
        return None
    if text in oscillator_mappings:
        return oscillator_mappings[text]

    # try a bunch of diff patterns in priority order
    patterns = [
        r"^\s*(\d+)\s*$",
        r"^(\d+)\s+(?:per\s+)?(?:voice|sound|note|patch|timbre)",
        r"^(\d+)\s+(?:\w+\s+)*?(?:VCO|DCO|osc(?:illator)?)(?:'?s)?(?:\.|,|;|\s|$)",
        r"^(\d+)[- ]operator",
        r"(\d+)\s+operator",
        r"up\s+to\s+(\d+)",
        r"(\d+)\s+total",
        r"(\d+)\s+(?:\w+\s+)*?(?:VCO|DCO)(?:'?s)?(?:\.|,|;|\s|\))",
        r"(\d+)\s+(?:\w+\s+)*?(?:osc(?:illator)?)(?:'?s)?(?:\.|,|;|\s|\))",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            num = int(match.group(1))

            if re.search(r"\d+\s*(?:MB|GB|KB)", text[:50], re.IGNORECASE):
                continue

            if num > 1000:
                continue

            return num

    return None


def parse_oscillators(df: pl.DataFrame) -> pl.DataFrame:
    """
    Parse oscillator descriptions into numeric counts.

    Args:
        df: Polars DataFrame containing oscillators column

    Returns:
        DataFrame with oscillator_count and oscillator_description columns
    """
    return (
        df.with_columns(
            pl.col("oscillators")
            .map_elements(extract_oscillator_count, return_dtype=pl.Int16)
            .alias("oscillator_count")
        )
        .rename({"oscillators": "oscillator_description"})
        .with_columns(
            pl.when(pl.col("sampler").is_not_null())
            .then(None)
            .otherwise(pl.col("oscillator_count"))
            .alias("oscillator_count"),
            pl.when(
                pl.col("oscillator_description").str.strip_chars().str.len_chars() <= 2
            )
            .then(None)
            .otherwise(pl.col("oscillator_description"))
            .alias("oscillator_description"),
        )
    )


def extract_multi_timbral(text: str | None) -> int | None:
    """
    Extract numeric multi-timbral part count from text description.

    Uses a manual mapping for known values, then applies regex patterns
    to extract counts from description.

    Args:
        text: Text description of multi-timbral capabilities

    Returns:
        Number of parts, or None if count cannot be determined
    """
    text = str(text).strip()
    if not text:
        return None
    if text in multi_timbral_mappings:
        return multi_timbral_mappings[text]
    patterns = [
        r"^(\d+)\s*parts?\.?$",
        r"^(\d+)-parts?",
        r"^(\d+)\s+parts?",
        r"^(\d+)\s*part\s+multi",
        r"^up to (\d+) parts?",
        r"^(\d+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def parse_multi_timbral(df: pl.DataFrame) -> pl.DataFrame:
    """
    Parse multi-timbral column into numeric counts.

    Args:
        df: Polars DataFrame containing 'multitimbral' column

    Returns:
        DataFrame with 'multi_timberal_count' column replacing 'multitimbral'
    """
    return (
        df.with_columns(pl.col("multitimbral").str.strip_chars().alias("multitimbral"))
        .with_columns(
            pl.col("multitimbral")
            .map_elements(extract_multi_timbral, return_dtype=pl.Int16)
            .alias("multi_timberal_count"),
        )
        .with_columns(
            pl.coalesce("multi_timberal_count", 1).alias("multi_timberal_count")
        )
        .drop("multitimbral")
    )


def transform_and_write():
    data_path = Path.cwd() / "data"
    df_synth_db = pl.read_json(
        f"{data_path}/synth_db.json", infer_schema_length=10000
    ).with_columns(pl.lit("synth_db").alias("src_system"))
    df_vintage = pl.read_json(
        f"{data_path}/vintage_synth.json", infer_schema_length=10000
    ).with_columns(pl.lit("vintage_synths").alias("src_system"))
    df_synth_db = map_synth_db_cols(df=df_synth_db, mapping=column_rename_mapping)
    df = pl.union([df_vintage.select(df_synth_db.columns), df_synth_db]).rename(
        {"control": "midi"}
    )

    df = clean_str_cols(df=df)
    df = assign_priority_source(df=df)
    df = (
        df.sort("priority", descending=True)
        .unique(subset=["manufacturer", "model"])
        .drop("priority")
    )
    df = parse_production_years(df)
    df = parse_oscillators(df)
    df = parse_multi_timbral(df)
    df.write_json(f"{data_path}/vintage_synths_cleaned.json")
