"""
Panel Creation Module for BCI Forest Growth Analysis

This module creates time series panels for growth analysis by pairing
consecutive measurements and calculating growth rates.

References:
- ForestGEO R Analytical Tables Standard
- Condit, R., et al. (2019). Complete data from the Barro Colorado 50-ha plot
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def create_growth_panels(
    df: pd.DataFrame,
    species: Optional[str] = None,
    min_time_interval: float = 0.5,
    max_time_interval: float = 10.0,
    exclude_status_codes: List[str] = None,
    exclude_qc_codes: List[str] = None
) -> pd.DataFrame:
    """
    Create growth panels by pairing consecutive measurements.
    
    Args:
        df: DataFrame with tree data (must have 'tree_id', 'species', 'census', 'date', 'dbh_mm' columns)
        species: Filter for specific species (if None, use all species)
        min_time_interval: Minimum time interval in years
        max_time_interval: Maximum time interval in years
        exclude_status_codes: Status codes to exclude
        exclude_qc_codes: QC codes to exclude
        
    Returns:
        DataFrame with growth panels
    """
    # Set default exclusion codes
    if exclude_status_codes is None:
        exclude_status_codes = ["D", "DEAD", "M", "MISS", "MISSING"]
    if exclude_qc_codes is None:
        exclude_qc_codes = ["B", "BUTTRESS", "G", "GIRTH", "R", "RESPR", "RESPROUT"]
    
    # Check required columns
    required_columns = ['tree_id', 'species', 'census', 'measure_date', 'dbh_mm']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    # Filter for specific species if requested
    if species is not None:
        df = df[df['species'] == species].copy()
        logger.info(f"Filtered data for species: {species}")
    
    # Sort by tree_id and census
    df = df.sort_values(['tree_id', 'census']).copy()
    
    # Filter out excluded status codes
    if 'status' in df.columns:
        initial_count = len(df)
        df = df[~df['status'].isin(exclude_status_codes)]
        logger.info(f"Excluded {initial_count - len(df)} records with status codes: {exclude_status_codes}")
    
    # Filter out excluded QC codes
    if 'qc_codes' in df.columns:
        initial_count = len(df)
        df = df[~df['qc_codes'].isin(exclude_qc_codes)]
        logger.info(f"Excluded {initial_count - len(df)} records with QC codes: {exclude_qc_codes}")
    
    # Create growth panels
    panels = []
    
    for tree_id, tree_data in df.groupby('tree_id'):
        if len(tree_data) < 2:
            continue  # Need at least 2 measurements
        
        # Create pairs of consecutive measurements
        for i in range(len(tree_data) - 1):
            t0_data = tree_data.iloc[i]
            t1_data = tree_data.iloc[i + 1]
            
            # Calculate time interval
            if pd.isna(t0_data['measure_date']) or pd.isna(t1_data['measure_date']):
                continue
            
            dt_days = (t1_data['measure_date'] - t0_data['measure_date']).days
            dt_years = dt_days / 365.25
            
            # Check time interval constraints
            if dt_years < min_time_interval or dt_years > max_time_interval:
                continue
            
            # Create panel record
            panel = {
                'tree_id': tree_id,
                'species': t0_data['species'],
                'census_0': t0_data['census'],
                'census_t': t1_data['census'],
                'date_0': t0_data['measure_date'],
                'date_t': t1_data['measure_date'],
                'dt_years': dt_years,
                'year_mid': t0_data['measure_date'].year + dt_years / 2,
                'dbh_0': t0_data['dbh_mm'],
                'dbh_t': t1_data['dbh_mm'],
                'status_0': t0_data.get('status', 'A'),
                'status_t': t1_data.get('status', 'A'),
            }
            
            # Add coordinates if available
            if 'gx' in t0_data and 'gy' in t0_data:
                panel['gx'] = t0_data['gx']
                panel['gy'] = t0_data['gy']
            
            # Add QC codes if available
            if 'qc_codes' in t0_data:
                panel['qc_codes_0'] = t0_data['qc_codes']
            if 'qc_codes' in t1_data:
                panel['qc_codes_t'] = t1_data['qc_codes']
            
            panels.append(panel)
    
    if not panels:
        logger.warning("No valid growth panels created")
        return pd.DataFrame()
    
    panels_df = pd.DataFrame(panels)
    logger.info(f"Created {len(panels_df)} growth panels")
    
    return panels_df


def calculate_growth_rates(
    panels_df: pd.DataFrame,
    outlier_threshold_kg_yr: float = 50.0,
    include_agb: bool = True,
    wd_data: Optional[Dict[str, float]] = None,
    environmental_stress_index: float = 0.0,
    default_wd: float = 0.6
) -> pd.DataFrame:
    """
    Calculate growth rates from growth panels.
    
    Args:
        panels_df: DataFrame with growth panels
        outlier_threshold_kg_yr: Outlier threshold for AGB growth (kg/year)
        include_agb: Whether to calculate AGB and AGB growth
        wd_data: Wood density data for AGB calculation
        environmental_stress_index: Environmental stress index for AGB
        default_wd: Default wood density
        
    Returns:
        DataFrame with calculated growth rates
    """
    if panels_df.empty:
        return pd.DataFrame()
    
    df = panels_df.copy()
    
    # Calculate DBH growth
    df['g_dbh_mm_yr'] = (df['dbh_t'] - df['dbh_0']) / df['dt_years']
    df['rel_g_dbh'] = df['g_dbh_mm_yr'] / df['dbh_0']
    
    # Calculate AGB if requested
    if include_agb:
        from .agb import calculate_agb, get_species_wd
        
        # Add wood density for each species
        df['wood_density'] = df['species'].apply(
            lambda x: get_species_wd(x, wd_data, default_wd, warn_missing=False)
        )
        
        # Calculate AGB at t0 and t1
        df['agb_0_kg'] = calculate_agb(
            df['dbh_0'] / 10,  # Convert mm to cm
            df['wood_density'],
            environmental_stress_index
        )
        
        df['agb_t_kg'] = calculate_agb(
            df['dbh_t'] / 10,  # Convert mm to cm
            df['wood_density'],
            environmental_stress_index
        )
        
        # Calculate AGB growth rate
        df['g_agb_kg_yr'] = (df['agb_t_kg'] - df['agb_0_kg']) / df['dt_years']
        df['rel_g_agb'] = df['g_agb_kg_yr'] / (df['agb_0_kg'] + 1e-6)  # Add small constant to avoid division by zero
        
        # Flag outliers
        df['agb_outlier'] = np.abs(df['g_agb_kg_yr']) > outlier_threshold_kg_yr
        
        logger.info(f"Calculated AGB growth rates, {df['agb_outlier'].sum()} outliers flagged")
    
    # Flag DBH outliers (optional)
    dbh_outlier_threshold = outlier_threshold_kg_yr * 0.1  # Rough conversion from AGB to DBH
    df['dbh_outlier'] = np.abs(df['g_dbh_mm_yr']) > dbh_outlier_threshold
    
    # Add size class based on initial DBH
    df['size_class_0'] = pd.cut(
        df['dbh_0'],
        bins=[0, 100, 200, 300, 400, 600, 800, 1200, 1600, 2400, np.inf],
        labels=['10-20', '20-30', '30-40', '40-60', '60-80', '80-120', '120-160', '160-240', '240+'],
        right=False
    )
    
    # Add overall outlier flag
    if include_agb:
        df['outlier'] = df['agb_outlier'] | df['dbh_outlier']
    else:
        df['outlier'] = df['dbh_outlier']
    
    logger.info(f"Calculated growth rates for {len(df)} panels")
    return df


def filter_panels_for_modeling(
    panels_df: pd.DataFrame,
    species: str,
    min_observations: int = 200,
    exclude_outliers: bool = True,
    exclude_dead_end: bool = True
) -> pd.DataFrame:
    """
    Filter growth panels for modeling.
    
    Args:
        panels_df: DataFrame with growth panels
        species: Target species
        min_observations: Minimum number of observations required
        exclude_outliers: Whether to exclude outlier observations
        exclude_dead_end: Whether to exclude trees that died during interval
        
    Returns:
        Filtered DataFrame
    """
    df = panels_df.copy()
    
    # Filter for target species
    df = df[df['species'] == species]
    logger.info(f"Filtered for species {species}: {len(df)} panels")
    
    # Exclude outliers if requested
    if exclude_outliers and 'outlier' in df.columns:
        initial_count = len(df)
        df = df[~df['outlier']]
        logger.info(f"Excluded {initial_count - len(df)} outlier observations")
    
    # Exclude trees that died during interval if requested
    if exclude_dead_end and 'status_t' in df.columns:
        initial_count = len(df)
        dead_codes = ["D", "DEAD"]
        df = df[~df['status_t'].isin(dead_codes)]
        logger.info(f"Excluded {initial_count - len(df)} trees that died during interval")
    
    # Check minimum observations
    if len(df) < min_observations:
        logger.warning(f"Only {len(df)} observations available, less than minimum {min_observations}")
    
    logger.info(f"Final dataset for modeling: {len(df)} panels")
    return df


def create_growth_summary(
    panels_df: pd.DataFrame,
    by_species: bool = True,
    by_size_class: bool = True
) -> Dict[str, pd.DataFrame]:
    """
    Create summary statistics of growth rates.
    
    Args:
        panels_df: DataFrame with growth panels
        by_species: Whether to create summary by species
        by_size_class: Whether to create summary by size class
        
    Returns:
        Dictionary with summary DataFrames
    """
    summaries = {}
    
    if panels_df.empty:
        return summaries
    
    # Overall summary
    growth_columns = ['g_dbh_mm_yr', 'rel_g_dbh']
    if 'g_agb_kg_yr' in panels_df.columns:
        growth_columns.extend(['g_agb_kg_yr', 'rel_g_agb'])
    
    overall_summary = panels_df[growth_columns].describe()
    summaries['overall'] = overall_summary
    
    # Summary by species
    if by_species and 'species' in panels_df.columns:
        species_summary = panels_df.groupby('species')[growth_columns].agg([
            'count', 'mean', 'std', 'min', 'max',
            lambda x: x.quantile(0.25),
            lambda x: x.quantile(0.50),
            lambda x: x.quantile(0.75)
        ]).round(3)
        
        # Flatten column names
        species_summary.columns = [f"{col[0]}_{col[1]}" for col in species_summary.columns]
        summaries['by_species'] = species_summary
    
    # Summary by size class
    if by_size_class and 'size_class_0' in panels_df.columns:
        size_summary = panels_df.groupby('size_class_0')[growth_columns].agg([
            'count', 'mean', 'std', 'min', 'max',
            lambda x: x.quantile(0.25),
            lambda x: x.quantile(0.50),
            lambda x: x.quantile(0.75)
        ]).round(3)
        
        # Flatten column names
        size_summary.columns = [f"{col[0]}_{col[1]}" for col in size_summary.columns]
        summaries['by_size_class'] = size_summary
    
    logger.info(f"Created growth summaries: {list(summaries.keys())}")
    return summaries


def validate_panels(panels_df: pd.DataFrame) -> Dict[str, any]:
    """
    Validate growth panels and return quality metrics.
    
    Args:
        panels_df: DataFrame with growth panels
        
    Returns:
        Dictionary with validation metrics
    """
    if panels_df.empty:
        return {"error": "Empty panels DataFrame"}
    
    validation_metrics = {
        "total_panels": len(panels_df),
        "unique_trees": panels_df['tree_id'].nunique(),
        "unique_species": panels_df['species'].nunique(),
        "time_interval_stats": panels_df['dt_years'].describe().to_dict(),
    }
    
    # Check for reasonable time intervals
    dt_stats = panels_df['dt_years'].describe()
    if dt_stats['min'] < 0:
        validation_metrics["negative_intervals"] = (panels_df['dt_years'] < 0).sum()
    
    if dt_stats['max'] > 10:
        validation_metrics["very_long_intervals"] = (panels_df['dt_years'] > 10).sum()
    
    # Check growth rate statistics
    if 'g_dbh_mm_yr' in panels_df.columns:
        growth_stats = panels_df['g_dbh_mm_yr'].describe()
        validation_metrics["dbh_growth_stats"] = growth_stats.to_dict()
        
        # Check for extreme growth rates
        extreme_growth = (np.abs(panels_df['g_dbh_mm_yr']) > 50).sum()
        if extreme_growth > 0:
            validation_metrics["extreme_db_growth"] = extreme_growth
    
    if 'g_agb_kg_yr' in panels_df.columns:
        agb_growth_stats = panels_df['g_agb_kg_yr'].describe()
        validation_metrics["agb_growth_stats"] = agb_growth_stats.to_dict()
        
        # Check for extreme AGB growth rates
        extreme_agb_growth = (np.abs(panels_df['g_agb_kg_yr']) > 100).sum()
        if extreme_agb_growth > 0:
            validation_metrics["extreme_agb_growth"] = extreme_agb_growth
    
    # Check outlier rates
    if 'outlier' in panels_df.columns:
        outlier_rate = panels_df['outlier'].mean()
        validation_metrics["outlier_rate"] = outlier_rate
        
        if outlier_rate > 0.1:  # More than 10% outliers
            validation_metrics["high_outlier_rate_warning"] = f"{outlier_rate:.1%} of observations are outliers"
    
    logger.info("Panel validation completed")
    return validation_metrics
