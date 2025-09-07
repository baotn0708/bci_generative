"""
Species Selection Module for BCI Forest Data

This module provides functionality to select dominant species based on
abundance and basal area metrics, following ForestGEO standards.

References:
- ForestGEO Database Handbook
- Condit, R., et al. (2019). Complete data from the Barro Colorado 50-ha plot: 
  423617 trees, 35 years. Ecology, 100(1), e02526.
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def calculate_basal_area(dbh_mm: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
    """
    Calculate basal area from DBH.
    
    Args:
        dbh_mm: Diameter at breast height in millimeters
        
    Returns:
        Basal area in cm²
    """
    dbh_cm = dbh_mm / 10.0  # Convert to cm
    return np.pi * (dbh_cm / 2) ** 2


def calculate_species_metrics(
    df: pd.DataFrame,
    target_census: int = 8,
    min_dbh_mm: float = 10.0
) -> pd.DataFrame:
    """
    Calculate abundance and basal area metrics for each species.
    
    Args:
        df: DataFrame with tree data (must have 'species', 'census', 'dbh_mm' columns)
        target_census: Census period to use for calculations
        min_dbh_mm: Minimum DBH threshold (mm)
        
    Returns:
        DataFrame with species metrics
    """
    # Check required columns
    required_columns = ['species', 'census', 'dbh_mm']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    # Filter for target census and minimum DBH
    target_data = df[
        (df['census'] == target_census) & 
        (df['dbh_mm'] >= min_dbh_mm)
    ].copy()
    
    if target_data.empty:
        logger.warning(f"No data found for census {target_census} with DBH >= {min_dbh_mm}mm")
        return pd.DataFrame()
    
    # Calculate basal area for each tree
    target_data['basal_area_cm2'] = calculate_basal_area(target_data['dbh_mm'])
    
    # Calculate metrics by species
    species_metrics = target_data.groupby('species').agg({
        'tree_id': 'count',  # Abundance
        'basal_area_cm2': 'sum',  # Total basal area
        'dbh_mm': ['mean', 'std', 'min', 'max'],  # DBH statistics
    }).round(3)
    
    # Flatten column names
    species_metrics.columns = [
        'abundance', 'total_basal_area_cm2', 
        'mean_dbh_mm', 'std_dbh_mm', 'min_dbh_mm', 'max_dbh_mm'
    ]
    
    # Add relative metrics
    total_abundance = species_metrics['abundance'].sum()
    total_basal_area = species_metrics['total_basal_area_cm2'].sum()
    
    species_metrics['relative_abundance'] = (species_metrics['abundance'] / total_abundance * 100).round(2)
    species_metrics['relative_basal_area'] = (species_metrics['total_basal_area_cm2'] / total_basal_area * 100).round(2)
    
    # Add rank columns
    species_metrics['abundance_rank'] = species_metrics['abundance'].rank(ascending=False, method='min').astype(int)
    species_metrics['basal_area_rank'] = species_metrics['total_basal_area_cm2'].rank(ascending=False, method='min').astype(int)
    
    # Sort by abundance (primary ranking)
    species_metrics = species_metrics.sort_values('abundance', ascending=False)
    
    logger.info(f"Calculated metrics for {len(species_metrics)} species in census {target_census}")
    return species_metrics


def select_dominant_species(
    df: pd.DataFrame,
    target_census: int = 8,
    min_dbh_mm: float = 10.0,
    selection_criteria: str = "abundance",
    tie_breaker: str = "basal_area",
    min_observations: int = 200
) -> Tuple[str, pd.DataFrame, Dict[str, any]]:
    """
    Select the dominant species based on specified criteria.
    
    Args:
        df: DataFrame with tree data
        target_census: Census period to use for selection
        min_dbh_mm: Minimum DBH threshold
        selection_criteria: Primary selection criteria ("abundance" or "basal_area")
        tie_breaker: Tie-breaking criteria
        min_observations: Minimum number of observations required
        
    Returns:
        Tuple of (selected_species, species_metrics, selection_info)
    """
    # Calculate species metrics
    species_metrics = calculate_species_metrics(df, target_census, min_dbh_mm)
    
    if species_metrics.empty:
        raise ValueError("No species data available for selection")
    
    # Filter species with sufficient observations
    valid_species = species_metrics[species_metrics['abundance'] >= min_observations]
    
    if valid_species.empty:
        logger.warning(f"No species meet minimum observation threshold ({min_observations})")
        # Use all species but warn
        valid_species = species_metrics
        logger.warning("Proceeding with all available species")
    
    # Select dominant species
    if selection_criteria == "abundance":
        primary_col = 'abundance'
        secondary_col = 'total_basal_area_cm2'
    elif selection_criteria == "basal_area":
        primary_col = 'total_basal_area_cm2'
        secondary_col = 'abundance'
    else:
        raise ValueError(f"Invalid selection_criteria: {selection_criteria}")
    
    # Sort by primary criteria, then by secondary criteria
    valid_species_sorted = valid_species.sort_values(
        [primary_col, secondary_col], 
        ascending=False
    )
    
    selected_species = valid_species_sorted.index[0]
    
    # Create selection info
    selection_info = {
        "selected_species": selected_species,
        "selection_criteria": selection_criteria,
        "tie_breaker": tie_breaker,
        "target_census": target_census,
        "min_dbh_mm": min_dbh_mm,
        "min_observations": min_observations,
        "total_species_considered": len(valid_species),
        "species_meeting_threshold": len(valid_species[valid_species['abundance'] >= min_observations]),
        "selected_species_metrics": valid_species_sorted.loc[selected_species].to_dict()
    }
    
    logger.info(f"Selected dominant species: {selected_species}")
    logger.info(f"  Abundance: {selection_info['selected_species_metrics']['abundance']}")
    logger.info(f"  Basal area: {selection_info['selected_species_metrics']['total_basal_area_cm2']:.1f} cm²")
    logger.info(f"  Relative abundance: {selection_info['selected_species_metrics']['relative_abundance']:.1f}%")
    
    return selected_species, species_metrics, selection_info


def get_species_rankings(
    species_metrics: pd.DataFrame,
    top_n: int = 10
) -> pd.DataFrame:
    """
    Get top N species by different ranking criteria.
    
    Args:
        species_metrics: DataFrame with species metrics
        top_n: Number of top species to return
        
    Returns:
        DataFrame with top species by different criteria
    """
    rankings = {}
    
    # Top by abundance
    top_abundance = species_metrics.nlargest(top_n, 'abundance')[['abundance', 'relative_abundance']]
    rankings['by_abundance'] = top_abundance
    
    # Top by basal area
    top_basal_area = species_metrics.nlargest(top_n, 'total_basal_area_cm2')[['total_basal_area_cm2', 'relative_basal_area']]
    rankings['by_basal_area'] = top_basal_area
    
    # Combined ranking (average of abundance and basal area ranks)
    species_metrics_copy = species_metrics.copy()
    species_metrics_copy['combined_rank'] = (
        species_metrics_copy['abundance_rank'] + species_metrics_copy['basal_area_rank']
    ) / 2
    top_combined = species_metrics_copy.nsmallest(top_n, 'combined_rank')[
        ['abundance', 'total_basal_area_cm2', 'combined_rank']
    ]
    rankings['by_combined'] = top_combined
    
    return rankings


def validate_species_selection(
    selected_species: str,
    species_metrics: pd.DataFrame,
    selection_info: Dict[str, any]
) -> Dict[str, any]:
    """
    Validate the species selection and return quality metrics.
    
    Args:
        selected_species: Name of selected species
        species_metrics: DataFrame with all species metrics
        selection_info: Dictionary with selection information
        
    Returns:
        Dictionary with validation metrics
    """
    if selected_species not in species_metrics.index:
        return {"error": f"Selected species {selected_species} not found in metrics"}
    
    selected_metrics = species_metrics.loc[selected_species]
    
    validation_metrics = {
        "selected_species": selected_species,
        "selection_valid": True,
        "abundance": int(selected_metrics['abundance']),
        "relative_abundance": float(selected_metrics['relative_abundance']),
        "total_basal_area_cm2": float(selected_metrics['total_basal_area_cm2']),
        "relative_basal_area": float(selected_metrics['relative_basal_area']),
        "abundance_rank": int(selected_metrics['abundance_rank']),
        "basal_area_rank": int(selected_metrics['basal_area_rank']),
    }
    
    # Check if species meets minimum requirements
    min_obs = selection_info.get('min_observations', 200)
    if selected_metrics['abundance'] < min_obs:
        validation_metrics["warning"] = f"Species has fewer observations than minimum threshold ({min_obs})"
        validation_metrics["selection_valid"] = False
    
    # Check dominance
    if selected_metrics['relative_abundance'] < 1.0:
        validation_metrics["warning"] = "Species represents less than 1% of total abundance"
    
    # Check ranking consistency
    if selected_metrics['abundance_rank'] > 5:
        validation_metrics["warning"] = "Species is not in top 5 by abundance"
    
    logger.info(f"Species selection validation completed for {selected_species}")
    return validation_metrics


def create_species_summary_table(
    species_metrics: pd.DataFrame,
    selected_species: str,
    top_n: int = 20
) -> pd.DataFrame:
    """
    Create a summary table of species metrics for reporting.
    
    Args:
        species_metrics: DataFrame with species metrics
        selected_species: Name of selected species
        top_n: Number of top species to include
        
    Returns:
        DataFrame with formatted summary table
    """
    # Get top N species
    top_species = species_metrics.head(top_n).copy()
    
    # Add selection indicator
    top_species['is_selected'] = top_species.index == selected_species
    
    # Format columns for display
    display_columns = [
        'abundance', 'relative_abundance', 'total_basal_area_cm2', 
        'relative_basal_area', 'abundance_rank', 'basal_area_rank', 'is_selected'
    ]
    
    summary_table = top_species[display_columns].copy()
    
    # Round numeric columns
    numeric_columns = ['relative_abundance', 'total_basal_area_cm2', 'relative_basal_area']
    for col in numeric_columns:
        if col in summary_table.columns:
            summary_table[col] = summary_table[col].round(2)
    
    # Add species name as first column
    summary_table.insert(0, 'species', summary_table.index)
    
    logger.info(f"Created species summary table with {len(summary_table)} species")
    return summary_table
