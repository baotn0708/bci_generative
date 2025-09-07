"""
BCI Data Processing Package

This package provides tools for reading, processing, and analyzing BCI forest data
for Bayesian generative modeling of AGB growth.

Modules:
- rdata_reader: Read and standardize .rdata files
- agb: Calculate Above Ground Biomass using Chave 2014 formula
- species_select: Select dominant species based on abundance/BA
- panels: Create time series panels for growth analysis
"""

__version__ = "1.0.0"
__author__ = "BCI Generative Modeling Team"

from .rdata_reader import read_bci_data, standardize_columns
from .agb import calculate_agb, get_species_wd, dbh_mm_to_cm
from .species_select import select_dominant_species, calculate_species_metrics
from .panels import create_growth_panels, calculate_growth_rates

__all__ = [
    "read_bci_data",
    "standardize_columns", 
    "calculate_agb",
    "get_species_wd",
    "dbh_mm_to_cm",
    "select_dominant_species",
    "calculate_species_metrics",
    "create_growth_panels",
    "calculate_growth_rates"
]
