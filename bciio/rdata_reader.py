"""
RData Reader Module for BCI Forest Data

This module provides functionality to read and standardize .rdata files
from the BCI forest dataset, converting them to standardized pandas DataFrames.

References:
- Dryad DOI: 10.15146/5xcp-0d46
- ForestGEO Database Handbook
"""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import pandas as pd
import numpy as np
import pyreadr

logger = logging.getLogger(__name__)


def read_rdata_files(data_dir: Union[str, Path], pattern: str = "*.rdata") -> Dict[str, pd.DataFrame]:
    """
    Read all .rdata files from a directory and return as dictionary of DataFrames.
    
    Args:
        data_dir: Directory containing .rdata files
        pattern: File pattern to match (default: "*.rdata")
        
    Returns:
        Dictionary mapping filename to DataFrame
        
    Raises:
        FileNotFoundError: If directory doesn't exist
        ValueError: If no .rdata files found
    """
    data_dir = Path(data_dir)
    if not data_dir.exists():
        raise FileNotFoundError(f"Directory not found: {data_dir}")
    
    rdata_files = list(data_dir.glob(pattern))
    if not rdata_files:
        raise ValueError(f"No .rdata files found in {data_dir}")
    
    logger.info(f"Found {len(rdata_files)} .rdata files in {data_dir}")
    
    dataframes = {}
    for file_path in sorted(rdata_files):
        try:
            logger.info(f"Reading {file_path.name}")
            result = pyreadr.read_r(str(file_path))
            
            # pyreadr returns a dict, get the first (and usually only) dataframe
            if result:
                df_name = list(result.keys())[0]
                df = result[df_name]
                dataframes[file_path.stem] = df
                logger.info(f"  Loaded {len(df)} rows, {len(df.columns)} columns")
            else:
                logger.warning(f"  No data found in {file_path.name}")
                
        except Exception as e:
            logger.error(f"Error reading {file_path.name}: {e}")
            continue
    
    return dataframes


def standardize_columns(df: pd.DataFrame, data_type: str = "tree") -> pd.DataFrame:
    """
    Standardize column names and data types for BCI data.
    
    Args:
        df: Input DataFrame
        data_type: Type of data ("tree" or "stem")
        
    Returns:
        Standardized DataFrame
    """
    df = df.copy()
    
    # Column mapping for standardization
    column_mapping = {
        # ID columns
        'treeid': 'tree_id',
        'tree_id': 'tree_id', 
        'stemid': 'stem_id',
        'stem_id': 'stem_id',
        'tag': 'tag',
        
        # Species
        'sp': 'species',
        'species': 'species',
        'spcode': 'species',
        
        # Date and census
        'date': 'measure_date',
        'measure_date': 'measure_date',
        'measured': 'measure_date',
        'census_date': 'measure_date',
        'census': 'census',
        'measure': 'census',
        'cens': 'census',
        
        # Size measurements
        'dbh': 'dbh_mm',
        'gx': 'gx',
        'gy': 'gy',
        'x': 'gx',
        'y': 'gy',
        
        # Status and QC
        'status': 'status',
        'codes': 'qc_codes',
        'code': 'qc_codes',
    }
    
    # Apply column mapping
    df = df.rename(columns=column_mapping)
    
    # Standardize date columns
    date_columns = ['measure_date']
    for col in date_columns:
        if col in df.columns:
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce')
                logger.info(f"Converted {col} to datetime")
            except Exception as e:
                logger.warning(f"Could not convert {col} to datetime: {e}")
    
    # Standardize census column
    if 'census' in df.columns:
        df['census'] = pd.to_numeric(df['census'], errors='coerce')
    
    # Standardize DBH (convert cm to mm if needed)
    if 'dbh_mm' in df.columns:
        # Check if values are in cm (typically < 1000) or mm (typically > 100)
        dbh_values = df['dbh_mm'].dropna()
        if len(dbh_values) > 0:
            median_dbh = dbh_values.median()
            if median_dbh < 100:  # Likely in cm
                df['dbh_mm'] = df['dbh_mm'] * 10
                logger.info("Converted DBH from cm to mm")
            else:
                logger.info("DBH already in mm")
    
    # Add DBH in cm for convenience
    if 'dbh_mm' in df.columns:
        df['dbh_cm'] = df['dbh_mm'] / 10
    
    # Standardize species column
    if 'species' in df.columns:
        df['species'] = df['species'].astype('category')
    
    # Standardize status column
    if 'status' in df.columns:
        df['status'] = df['status'].astype('category')
    
    # Standardize coordinates
    coord_columns = ['gx', 'gy']
    for col in coord_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    logger.info(f"Standardized {len(df.columns)} columns for {data_type} data")
    return df


def combine_multi_stem_trees(stems_df: pd.DataFrame) -> pd.DataFrame:
    """
    Combine multi-stem trees using ForestGEO quadrature sum method.
    
    Args:
        stems_df: DataFrame with stem-level data
        
    Returns:
        DataFrame with tree-level data (combined multi-stems)
    """
    if 'stem_id' not in stems_df.columns or 'tree_id' not in stems_df.columns:
        logger.warning("Missing stem_id or tree_id columns, returning original data")
        return stems_df
    
    # Group by tree_id and census
    tree_groups = stems_df.groupby(['tree_id', 'census'])
    
    combined_trees = []
    
    for (tree_id, census), group in tree_groups:
        if len(group) == 1:
            # Single stem tree
            tree_data = group.iloc[0].copy()
            tree_data['n_stems'] = 1
            tree_data['dbh_equiv_mm'] = tree_data['dbh_mm']
        else:
            # Multi-stem tree - use quadrature sum
            tree_data = group.iloc[0].copy()  # Use first stem for metadata
            
            # Calculate equivalent DBH using quadrature sum
            # DBH_equiv = 2 * sqrt(sum(pi * (DBH/2)^2) / pi)
            basal_areas = np.pi * (group['dbh_mm'] / 2) ** 2
            total_basal_area = basal_areas.sum()
            dbh_equiv = 2 * np.sqrt(total_basal_area / np.pi)
            
            tree_data['dbh_equiv_mm'] = dbh_equiv
            tree_data['dbh_mm'] = dbh_equiv  # Update main DBH column
            tree_data['dbh_cm'] = dbh_equiv / 10
            tree_data['n_stems'] = len(group)
            
            # Use stem with largest DBH for other measurements
            largest_stem = group.loc[group['dbh_mm'].idxmax()]
            for col in ['status', 'qc_codes']:
                if col in group.columns:
                    tree_data[col] = largest_stem[col]
        
        combined_trees.append(tree_data)
    
    result_df = pd.DataFrame(combined_trees)
    logger.info(f"Combined {len(stems_df)} stems into {len(result_df)} trees")
    
    return result_df


def read_bci_data(
    tree_dir: Union[str, Path],
    stem_dir: Union[str, Path],
    combine_multi_stems: bool = True
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Read and standardize all BCI data from .rdata files.
    
    Args:
        tree_dir: Directory containing tree .rdata files
        stem_dir: Directory containing stem .rdata files  
        combine_multi_stems: Whether to combine multi-stem trees
        
    Returns:
        Tuple of (trees_raw, stems_raw) DataFrames
        
    Raises:
        FileNotFoundError: If directories don't exist
        ValueError: If no data files found
    """
    logger.info("Reading BCI data from .rdata files")
    
    # Read tree data
    try:
        tree_dataframes = read_rdata_files(tree_dir, "*.rdata")
        trees_raw = pd.concat(tree_dataframes.values(), ignore_index=True)
        trees_raw = standardize_columns(trees_raw, "tree")
        logger.info(f"Loaded {len(trees_raw)} tree records")
    except Exception as e:
        logger.error(f"Error reading tree data: {e}")
        trees_raw = pd.DataFrame()
    
    # Read stem data
    try:
        stem_dataframes = read_rdata_files(stem_dir, "*.rdata")
        stems_raw = pd.concat(stem_dataframes.values(), ignore_index=True)
        stems_raw = standardize_columns(stems_raw, "stem")
        logger.info(f"Loaded {len(stems_raw)} stem records")
    except Exception as e:
        logger.error(f"Error reading stem data: {e}")
        stems_raw = pd.DataFrame()
    
    # Combine multi-stem trees if requested
    if combine_multi_stems and not stems_raw.empty:
        trees_raw = combine_multi_stem_trees(stems_raw)
    
    # Log summary statistics
    if not trees_raw.empty:
        logger.info(f"Tree data summary:")
        logger.info(f"  Records: {len(trees_raw)}")
        logger.info(f"  Species: {trees_raw['species'].nunique() if 'species' in trees_raw.columns else 'N/A'}")
        logger.info(f"  Census periods: {sorted(trees_raw['census'].unique()) if 'census' in trees_raw.columns else 'N/A'}")
        logger.info(f"  Date range: {trees_raw['measure_date'].min()} to {trees_raw['measure_date'].max()}")
    
    if not stems_raw.empty:
        logger.info(f"Stem data summary:")
        logger.info(f"  Records: {len(stems_raw)}")
        logger.info(f"  Species: {stems_raw['species'].nunique() if 'species' in stems_raw.columns else 'N/A'}")
        logger.info(f"  Census periods: {sorted(stems_raw['census'].unique()) if 'census' in stems_raw.columns else 'N/A'}")
    
    return trees_raw, stems_raw


def validate_data_quality(df: pd.DataFrame, data_type: str = "tree") -> Dict[str, any]:
    """
    Validate data quality and return summary statistics.
    
    Args:
        df: DataFrame to validate
        data_type: Type of data for reporting
        
    Returns:
        Dictionary with quality metrics
    """
    if df.empty:
        return {"error": "Empty DataFrame"}
    
    quality_metrics = {
        "total_records": len(df),
        "missing_values": df.isnull().sum().to_dict(),
        "data_types": df.dtypes.to_dict(),
    }
    
    # Check essential columns
    essential_columns = ['tree_id', 'species', 'census', 'dbh_mm']
    missing_essential = [col for col in essential_columns if col not in df.columns]
    if missing_essential:
        quality_metrics["missing_essential_columns"] = missing_essential
    
    # Check for reasonable DBH values
    if 'dbh_mm' in df.columns:
        dbh_stats = df['dbh_mm'].describe()
        quality_metrics["dbh_stats"] = dbh_stats.to_dict()
        
        # Flag potential outliers
        if dbh_stats['min'] < 0:
            quality_metrics["negative_dbh"] = (df['dbh_mm'] < 0).sum()
        if dbh_stats['max'] > 5000:  # > 5m DBH is unusual
            quality_metrics["very_large_dbh"] = (df['dbh_mm'] > 5000).sum()
    
    # Check census periods
    if 'census' in df.columns:
        census_counts = df['census'].value_counts().sort_index()
        quality_metrics["census_counts"] = census_counts.to_dict()
    
    # Check species diversity
    if 'species' in df.columns:
        species_counts = df['species'].value_counts()
        quality_metrics["species_count"] = len(species_counts)
        quality_metrics["top_10_species"] = species_counts.head(10).to_dict()
    
    logger.info(f"Data quality validation for {data_type} data completed")
    return quality_metrics
