import pandas as pd
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from typing import List, Dict, Any


def fill_missing(
    df: pd.DataFrame, numeric_cols: List[str], categorical_cols: List[str]
) -> pd.DataFrame:
    """Fill missing values:
    - Numeric columns: median
    - Categorical columns: most frequent (mode)
    Returns a new DataFrame with imputed values.
    """
    df_filled = df.copy()
    if numeric_cols:
        num_imputer = SimpleImputer(strategy="median")
        df_filled[numeric_cols] = num_imputer.fit_transform(df_filled[numeric_cols])
    if categorical_cols:
        cat_imputer = SimpleImputer(strategy="most_frequent")
        df_filled[categorical_cols] = cat_imputer.fit_transform(
            df_filled[categorical_cols]
        )
    return df_filled


def convert_timestamp(df: pd.DataFrame, ts_columns: List[str]) -> pd.DataFrame:
    """Convert timestamp columns to pandas datetime and extract hour as integer.
    The original column is replaced with the hour (0‑23).
    """
    df_ts = df.copy()
    for col in ts_columns:
        if col in df_ts.columns:
            # Parse to datetime, coerce errors to NaT then fill with NaT
            parsed = pd.to_datetime(df_ts[col], errors="coerce")
            # Extract hour (if parsing succeeded) otherwise NaN
            df_ts[col] = parsed.dt.hour.astype(float)
    return df_ts


def encode(df: pd.DataFrame, categorical_cols: List[str]) -> pd.DataFrame:
    """One‑hot encode categorical columns using ``OneHotEncoder`` (drop first to avoid collinearity).
    Returns a DataFrame with encoded columns appended; original categorical columns are dropped.
    """
    df_enc = df.copy()
    if not categorical_cols:
        return df_enc
    encoder = OneHotEncoder(sparse=False, drop="first")
    # Fit on the data and transform
    encoded_array = encoder.fit_transform(df_enc[categorical_cols])
    # Build column names
    feature_names = encoder.get_feature_names_out(categorical_cols)
    encoded_df = pd.DataFrame(encoded_array, columns=feature_names, index=df_enc.index)
    # Drop original categorical columns and concatenate the encoded ones
    df_enc = df_enc.drop(columns=categorical_cols)
    df_enc = pd.concat([df_enc, encoded_df], axis=1)
    return df_enc


def normalize(df: pd.DataFrame, numeric_cols: List[str]) -> pd.DataFrame:
    """Standard‑scale numeric columns (zero mean, unit variance).
    Returns a DataFrame with scaled numeric columns.
    """
    df_norm = df.copy()
    if not numeric_cols:
        return df_norm
    scaler = StandardScaler()
    df_norm[numeric_cols] = scaler.fit_transform(df_norm[numeric_cols])
    return df_norm


def prepare(raw: Dict[str, Any], config: Dict[str, List[str]]) -> pd.DataFrame:
    """Orchestrate the full transformation pipeline.

    ``config`` expects three keys:
        - "numeric": List of numeric column names
        - "categorical": List of categorical column names
        - "timestamp": List of timestamp column names
    The function returns a processed single‑row DataFrame ready for storage.
    """
    # Step 1: Convert raw dict to DataFrame (single row)
    df = pd.DataFrame([raw])
    numeric = config.get("numeric", [])
    categorical = config.get("categorical", [])
    timestamp = config.get("timestamp", [])
    # Step 2: Fill missing values
    df = fill_missing(df, numeric, categorical)
    # Step 3: Convert timestamps (before encoding/scaling)
    df = convert_timestamp(df, timestamp)
    # Step 4: Encode categoricals
    df = encode(df, categorical)
    # Step 5: Normalize numeric columns
    df = normalize(df, numeric)
    return df

# Compatibility wrappers expected by feature_store package
def transform_features(raw: Dict[str, Any], config: Dict[str, List[str]]) -> pd.DataFrame:
    """Alias for ``prepare`` to maintain backward compatibility.

    Args:
        raw: Raw feature dictionary.
        config: Configuration dict specifying column groups.
    """
    return prepare(raw, config)

def prepare_features(raw: Dict[str, Any], config: Dict[str, List[str]]) -> pd.DataFrame:
    """Alias for ``prepare`` – kept for explicit naming.

    This mirrors the historic ``prepare_features`` name.
    """
    return prepare(raw, config)
