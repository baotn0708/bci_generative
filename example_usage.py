#!/usr/bin/env python3
"""
Example usage of the BCI Generative AGB Growth Modeling package.

This script demonstrates how to use the bciio package to:
1. Load BCI data from .rdata files
2. Calculate AGB using Chave 2014 formula
3. Select dominant species
4. Create growth panels
5. Prepare data for Bayesian modeling

Usage:
    python example_usage.py
"""

import logging
import pandas as pd
import numpy as np
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    """Main example function."""
    
    print("🌳 BCI Generative AGB Growth Modeling - Example Usage")
    print("=" * 60)
    
    # Configuration
    data_root = Path("../")  # Adjust path to your data
    tree_dir = data_root / "bci.tree"
    stem_dir = data_root / "bci.stem"
    
    # Check if data directories exist
    if not tree_dir.exists() or not stem_dir.exists():
        print("❌ Data directories not found!")
        print(f"Expected: {tree_dir} and {stem_dir}")
        print("Please ensure BCI data is available or adjust the paths.")
        return
    
    try:
        # Import bciio modules
        from bciio import (
            read_bci_data, 
            calculate_agb_for_dataframe, 
            select_dominant_species,
            create_growth_panels,
            calculate_growth_rates
        )
        
        print("✅ Successfully imported bciio modules")
        
        # Step 1: Load data
        print("\n📊 Step 1: Loading BCI data...")
        trees_raw, stems_raw = read_bci_data(tree_dir, stem_dir)
        
        print(f"   Loaded {len(trees_raw)} tree records")
        print(f"   Loaded {len(stems_raw)} stem records")
        print(f"   Species: {trees_raw['species'].nunique()}")
        print(f"   Census periods: {sorted(trees_raw['census'].unique())}")
        
        # Step 2: Calculate AGB
        print("\n🌲 Step 2: Calculating AGB...")
        trees_with_agb = calculate_agb_for_dataframe(
            trees_raw,
            environmental_stress_index=0.0,
            default_wd=0.6,
            warn_missing_wd=True
        )
        
        agb_stats = trees_with_agb['agb_kg'].describe()
        print(f"   AGB statistics (kg):")
        print(f"   Mean: {agb_stats['mean']:.2f}")
        print(f"   Median: {agb_stats['50%']:.2f}")
        print(f"   Max: {agb_stats['max']:.2f}")
        
        # Step 3: Select dominant species
        print("\n🎯 Step 3: Selecting dominant species...")
        selected_species, species_metrics, selection_info = select_dominant_species(
            trees_with_agb,
            target_census=8,
            min_observations=200,
            selection_criteria="abundance"
        )
        
        print(f"   Selected species: {selected_species}")
        print(f"   Abundance: {selection_info['selected_species_metrics']['abundance']}")
        print(f"   Relative abundance: {selection_info['selected_species_metrics']['relative_abundance']:.1f}%")
        
        # Step 4: Create growth panels
        print("\n📈 Step 4: Creating growth panels...")
        growth_panels = create_growth_panels(
            trees_with_agb,
            species=selected_species,
            min_time_interval=0.5,
            max_time_interval=10.0
        )
        
        print(f"   Created {len(growth_panels)} growth panels")
        
        # Step 5: Calculate growth rates
        print("\n⚡ Step 5: Calculating growth rates...")
        panels_with_growth = calculate_growth_rates(
            growth_panels,
            outlier_threshold_kg_yr=50.0,
            include_agb=True
        )
        
        growth_stats = panels_with_growth['g_agb_kg_yr'].describe()
        print(f"   AGB growth statistics (kg/year):")
        print(f"   Mean: {growth_stats['mean']:.2f}")
        print(f"   Median: {growth_stats['50%']:.2f}")
        print(f"   Std: {growth_stats['std']:.2f}")
        
        # Step 6: Prepare data for modeling
        print("\n🤖 Step 6: Preparing data for Bayesian modeling...")
        modeling_data = panels_with_growth[
            (panels_with_growth['species'] == selected_species) &
            (~panels_with_growth['outlier']) &
            (panels_with_growth['g_agb_kg_yr'].notna())
        ].copy()
        
        print(f"   Modeling dataset: {len(modeling_data)} observations")
        print(f"   Time range: {modeling_data['dt_years'].min():.1f} - {modeling_data['dt_years'].max():.1f} years")
        
        # Display summary statistics
        print("\n📋 Summary Statistics:")
        print(f"   Species: {selected_species}")
        print(f"   Observations: {len(modeling_data)}")
        print(f"   Mean AGB₀: {modeling_data['agb_0_kg'].mean():.2f} kg")
        print(f"   Mean growth: {modeling_data['g_agb_kg_yr'].mean():.2f} kg/year")
        print(f"   Growth std: {modeling_data['g_agb_kg_yr'].std():.2f} kg/year")
        
        # Save results
        output_dir = Path("outputs")
        output_dir.mkdir(exist_ok=True)
        
        modeling_data.to_csv(output_dir / "modeling_data.csv", index=False)
        species_metrics.to_csv(output_dir / "species_metrics.csv")
        
        print(f"\n💾 Results saved to {output_dir}/")
        print("✅ Example completed successfully!")
        
        # Next steps
        print("\n🚀 Next Steps:")
        print("1. Open colab_bci_unispecies_agb.ipynb in Google Colab")
        print("2. Upload your data or use the sample data")
        print("3. Run the Bayesian modeling cells")
        print("4. Generate forecasts and visualizations")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure you're running this from the bci_generative directory")
        print("and that all dependencies are installed.")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        logger.exception("Full error details:")

if __name__ == "__main__":
    main()
