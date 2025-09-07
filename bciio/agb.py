"""
Above Ground Biomass (AGB) Calculation Module

This module implements the Chave 2014 allometric equation for calculating
Above Ground Biomass from tree diameter measurements.

References:
- Chave, J., et al. (2014). Improved allometric models to estimate the aboveground 
  biomass of tropical trees. Global Change Biology, 20(10), 3177-3190.
- Smithsonian Tropical Research Institute
- Winrock International - Global Wood Density Database
"""

import logging
import warnings
from pathlib import Path
from typing import Dict, Optional, Union
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def dbh_mm_to_cm(dbh_mm: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    """
    Convert DBH from millimeters to centimeters.
    
    Args:
        dbh_mm: DBH in millimeters
        
    Returns:
        DBH in centimeters
    """
    return dbh_mm / 10.0


def load_wood_density_data(file_path: Union[str, Path]) -> Dict[str, float]:
    """
    Load wood density data from CSV file.
    
    Expected CSV format:
    species,wd
    species1,0.65
    species2,0.72
    ...
    
    Args:
        file_path: Path to CSV file with wood density data
        
    Returns:
        Dictionary mapping species to wood density (g/cm³)
    """
    try:
        df = pd.read_csv(file_path)
        
        # Standardize column names
        if 'species' in df.columns and 'wd' in df.columns:
            wd_dict = dict(zip(df['species'], df['wd']))
            logger.info(f"Loaded wood density data for {len(wd_dict)} species")
            return wd_dict
        else:
            logger.error(f"CSV file must have 'species' and 'wd' columns")
            return {}
            
    except Exception as e:
        logger.error(f"Error loading wood density data: {e}")
        return {}


def get_species_wd(
    species: str, 
    wd_data: Optional[Dict[str, float]] = None,
    default_wd: float = 0.6,
    warn_missing: bool = True
) -> float:
    """
    Get wood density for a species with fallback options.
    
    Args:
        species: Species name/code
        wd_data: Dictionary of species -> wood density mappings
        default_wd: Default wood density to use if species not found
        warn_missing: Whether to warn when using fallback values
        
    Returns:
        Wood density in g/cm³
    """
    if wd_data is None:
        wd_data = {}
    
    # Direct species match
    if species in wd_data:
        return wd_data[species]
    
    # Try genus-level fallback (extract first part of species name)
    genus = species.split()[0] if isinstance(species, str) else str(species)
    genus_matches = {k: v for k, v in wd_data.items() if k.startswith(genus)}
    
    if genus_matches:
        # Use mean wood density for genus
        genus_wd = np.mean(list(genus_matches.values()))
        if warn_missing:
            logger.warning(f"Using genus-level wood density for {species}: {genus_wd:.3f} g/cm³")
        return genus_wd
    
    # Use default value
    if warn_missing:
        logger.warning(f"Using default wood density for {species}: {default_wd:.3f} g/cm³")
    return default_wd


def calculate_agb(
    dbh_cm: Union[float, np.ndarray],
    wood_density: Union[float, np.ndarray],
    environmental_stress_index: float = 0.0
) -> Union[float, np.ndarray]:
    """
    Calculate Above Ground Biomass using Chave 2014 allometric equation.
    
    The Chave 2014 equation without height is:
    AGB = exp(-1.803 - 0.976*E + 0.976*ln(ρ) + 2.673*ln(D) - 0.0299*(ln(D))²)
    
    Where:
    - AGB: Above Ground Biomass (kg)
    - D: DBH in cm
    - ρ: Wood density (g/cm³)
    - E: Environmental stress index (0 for moist forests like BCI)
    
    Args:
        dbh_cm: Diameter at breast height in centimeters
        wood_density: Wood density in g/cm³
        environmental_stress_index: Environmental stress index (default: 0 for moist forests)
        
    Returns:
        Above Ground Biomass in kg
        
    References:
        Chave, J., et al. (2014). Improved allometric models to estimate the 
        aboveground biomass of tropical trees. Global Change Biology, 20(10), 3177-3190.
    """
    # Convert inputs to numpy arrays for vectorized operations
    dbh_cm = np.asarray(dbh_cm, dtype=float)
    wood_density = np.asarray(wood_density, dtype=float)
    
    # Handle invalid inputs
    valid_mask = (dbh_cm > 0) & (wood_density > 0) & np.isfinite(dbh_cm) & np.isfinite(wood_density)
    
    if not np.any(valid_mask):
        logger.warning("No valid DBH or wood density values provided")
        return np.full_like(dbh_cm, np.nan)
    
    # Initialize result array
    agb = np.full_like(dbh_cm, np.nan)
    
    # Apply Chave 2014 formula for valid values
    valid_dbh = dbh_cm[valid_mask]
    valid_wd = wood_density[valid_mask]
    
    # Chave 2014 coefficients
    a0 = -1.803
    a1 = -0.976  # Environmental stress coefficient
    a2 = 0.976   # Wood density coefficient
    a3 = 2.673   # DBH coefficient
    a4 = -0.0299 # DBH squared coefficient
    
    # Calculate AGB using the formula
    ln_dbh = np.log(valid_dbh)
    ln_wd = np.log(valid_wd)
    
    agb[valid_mask] = np.exp(
        a0 + 
        a1 * environmental_stress_index + 
        a2 * ln_wd + 
        a3 * ln_dbh + 
        a4 * (ln_dbh ** 2)
    )
    
    return agb


def calculate_agb_for_dataframe(
    df: pd.DataFrame,
    wd_data: Optional[Dict[str, float]] = None,
    environmental_stress_index: float = 0.0,
    default_wd: float = 0.6,
    warn_missing_wd: bool = True
) -> pd.DataFrame:
    """
    Calculate AGB for all trees in a DataFrame.
    
    Args:
        df: DataFrame with tree data (must have 'dbh_mm' and 'species' columns)
        wd_data: Dictionary of species -> wood density mappings
        environmental_stress_index: Environmental stress index
        default_wd: Default wood density for missing species
        warn_missing_wd: Whether to warn about missing wood density data
        
    Returns:
        DataFrame with added 'agb_kg' column
    """
    df = df.copy()
    
    # Check required columns
    required_columns = ['dbh_mm', 'species']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    # Convert DBH to cm
    df['dbh_cm'] = dbh_mm_to_cm(df['dbh_mm'])
    
    # Get wood density for each species
    df['wood_density'] = df['species'].apply(
        lambda x: get_species_wd(x, wd_data, default_wd, warn_missing_wd)
    )
    
    # Calculate AGB
    df['agb_kg'] = calculate_agb(
        df['dbh_cm'], 
        df['wood_density'], 
        environmental_stress_index
    )
    
    # Add flag for missing data
    df['agb_missing'] = df['agb_kg'].isna()
    
    # Log summary
    n_valid = df['agb_kg'].notna().sum()
    n_total = len(df)
    logger.info(f"Calculated AGB for {n_valid}/{n_total} trees ({n_valid/n_total*100:.1f}%)")
    
    if warn_missing_wd and wd_data is not None:
        missing_wd_count = (df['wood_density'] == default_wd).sum()
        if missing_wd_count > 0:
            logger.warning(f"Used default wood density for {missing_wd_count} trees")
    
    return df


def validate_agb_calculations(df: pd.DataFrame) -> Dict[str, any]:
    """
    Validate AGB calculations and return quality metrics.
    
    Args:
        df: DataFrame with AGB calculations
        
    Returns:
        Dictionary with validation metrics
    """
    if 'agb_kg' not in df.columns:
        return {"error": "AGB column not found"}
    
    agb_stats = df['agb_kg'].describe()
    
    validation_metrics = {
        "agb_statistics": agb_stats.to_dict(),
        "total_trees": len(df),
        "valid_agb": df['agb_kg'].notna().sum(),
        "missing_agb": df['agb_kg'].isna().sum(),
        "zero_agb": (df['agb_kg'] == 0).sum(),
        "negative_agb": (df['agb_kg'] < 0).sum(),
    }
    
    # Check for reasonable AGB values
    if agb_stats['min'] < 0:
        validation_metrics["negative_agb_warning"] = "Negative AGB values detected"
    
    if agb_stats['max'] > 10000:  # > 10 tons is unusual for single trees
        validation_metrics["very_large_agb_warning"] = "Very large AGB values detected"
    
    # Check wood density usage
    if 'wood_density' in df.columns:
        wd_stats = df['wood_density'].describe()
        validation_metrics["wood_density_stats"] = wd_stats.to_dict()
        
        # Check for default wood density usage
        if 'agb_missing' in df.columns:
            validation_metrics["default_wd_usage"] = df['agb_missing'].sum()
    
    logger.info("AGB validation completed")
    return validation_metrics


def create_agb_summary_by_species(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create summary statistics of AGB by species.
    
    Args:
        df: DataFrame with AGB calculations
        
    Returns:
        DataFrame with AGB summary by species
    """
    if 'agb_kg' not in df.columns or 'species' not in df.columns:
        raise ValueError("DataFrame must have 'agb_kg' and 'species' columns")
    
    summary = df.groupby('species')['agb_kg'].agg([
        'count', 'mean', 'std', 'min', 'max',
        lambda x: x.quantile(0.25),  # Q1
        lambda x: x.quantile(0.50),  # Median
        lambda x: x.quantile(0.75),  # Q3
    ]).round(3)
    
    summary.columns = ['n_trees', 'mean_agb', 'std_agb', 'min_agb', 'max_agb', 'q25_agb', 'median_agb', 'q75_agb']
    
    # Add total AGB per species
    total_agb = df.groupby('species')['agb_kg'].sum()
    summary['total_agb'] = total_agb.round(3)
    
    # Add wood density info if available
    if 'wood_density' in df.columns:
        wd_by_species = df.groupby('species')['wood_density'].first()
        summary['wood_density'] = wd_by_species.round(3)
    
    # Sort by total AGB
    summary = summary.sort_values('total_agb', ascending=False)
    
    logger.info(f"Created AGB summary for {len(summary)} species")
    return summary
