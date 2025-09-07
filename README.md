# BCI Generative AGB Growth Modeling

A comprehensive MLOps repository for Bayesian generative modeling of Above Ground Biomass (AGB) growth prediction using the Barro Colorado Island (BCI) forest dataset.

## Overview

This repository provides tools for:
- Reading and standardizing BCI forest data from .rdata files
- Calculating AGB using the Chave 2014 allometric equation
- Selecting dominant species based on abundance and basal area
- Creating time series panels for growth analysis
- Building Bayesian generative models with PyMC
- Generating forecasts and uncertainty quantification

## Dataset

- **Source**: Barro Colorado Island Forest Dynamics Plot
- **DOI**: 10.15146/5xcp-0d46
- **Period**: 1982-2015 (8 census periods)
- **Size**: ~423,617 trees, 35 years of data
- **Reference**: Condit, R., et al. (2019). Complete data from the Barro Colorado 50-ha plot: 423617 trees, 35 years. Ecology, 100(1), e02526.

## Repository Structure

```
bci_generative/
├── colab_bci_unispecies_agb.ipynb    # Main Colab notebook
├── bciio/                            # Data processing package
│   ├── __init__.py
│   ├── rdata_reader.py              # Read and standardize .rdata files
│   ├── agb.py                       # AGB calculation (Chave 2014)
│   ├── species_select.py            # Dominant species selection
│   └── panels.py                    # Time series panel creation
├── configs/
│   └── config.yaml                  # Configuration parameters
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

## Quick Start

### 1. Prepare Data

Place your BCI data in the following structure:
```
your_data_directory/
├── bci.tree/
│   ├── bci.tree1.rdata
│   ├── bci.tree2.rdata
│   └── ...
└── bci.stem/
    ├── bci.stem1.rdata
    ├── bci.stem2.rdata
    └── ...
```

### 2. Open in Google Colab

1. Upload this repository to Google Colab or clone from GitHub
2. Open `colab_bci_unispecies_agb.ipynb`
3. Run the cells sequentially

### 3. Configure Analysis

Modify the configuration in the notebook:
- Data paths
- Species selection criteria
- Model parameters
- Output settings

### 4. Run Analysis

The notebook will automatically:
1. Load and preprocess data
2. Calculate AGB using Chave 2014 formula
3. Select dominant species
4. Create growth panels
5. Fit Bayesian model
6. Generate forecasts

## Features

### Data Processing

- **RData Reader**: Reads and standardizes .rdata files from ForestGEO format
- **Column Standardization**: Converts column names to snake_case, handles data types
- **Multi-stem Handling**: Combines multi-stem trees using quadrature sum method
- **Quality Control**: Filters outliers, excludes problematic measurements

### AGB Calculation

- **Chave 2014 Formula**: Implements the allometric equation without height
- **Wood Density**: Supports species-specific wood density with fallback options
- **Environmental Stress**: Configurable environmental stress index (default: 0 for moist forests)

### Species Selection

- **Dominance Criteria**: Selects species by abundance or basal area
- **Tie Breaking**: Configurable tie-breaking rules
- **Quality Thresholds**: Minimum observation requirements
- **Validation**: Comprehensive validation of selection criteria

### Growth Analysis

- **Panel Creation**: Pairs consecutive measurements for growth calculation
- **Time Intervals**: Configurable minimum/maximum time intervals
- **Growth Rates**: Calculates both absolute and relative growth rates
- **Outlier Detection**: Flags extreme growth rates

### Bayesian Modeling

- **Hierarchical Model**: Random effects by initial size
- **PyMC Integration**: Modern probabilistic programming
- **MCMC Sampling**: NUTS sampler with multiple chains
- **Diagnostics**: R-hat, ESS, trace plots
- **Predictive Checks**: Posterior predictive validation

## Configuration

Key configuration parameters in `configs/config.yaml`:

```yaml
# Data paths
data:
  data_root: "../"
  tree_dir: "bci.tree"
  stem_dir: "bci.stem"

# AGB calculation
agb:
  environmental_stress_index: 0.0
  default_wood_density: 0.6

# Species selection
species:
  target_census: 8
  min_observations: 200
  selection_criteria: "abundance"

# Model parameters
model:
  random_seed: 42
  chains: 4
  draws: 2000
  tune: 1000
```

## Usage Examples

### Basic Usage

```python
from bciio import read_bci_data, calculate_agb_for_dataframe, select_dominant_species

# Load data
trees_raw, stems_raw = read_bci_data("bci.tree", "bci.stem")

# Calculate AGB
trees_with_agb = calculate_agb_for_dataframe(trees_raw)

# Select dominant species
species, metrics, info = select_dominant_species(trees_with_agb)
```

### Advanced Configuration

```python
# Custom wood density
wd_data = {"quaras": 0.65, "pterro": 0.72}

# Calculate AGB with custom parameters
trees_with_agb = calculate_agb_for_dataframe(
    trees_raw,
    wd_data=wd_data,
    environmental_stress_index=0.0,
    default_wd=0.6
)
```

## Model Details

### Bayesian Growth Model

The model assumes AGB growth follows:

```
g_AGB,i ~ Normal(β₀ + β₁ log(AGB₀,i + 1) + β₂ Δt_i, σ)
```

Where:
- `g_AGB,i`: AGB growth rate for tree i (kg/year)
- `AGB₀,i`: Initial AGB for tree i (kg)
- `Δt_i`: Time interval for tree i (years)
- `β₀, β₁, β₂`: Regression coefficients
- `σ`: Error standard deviation

### Priors

- `β ~ Normal(0, 5)`: Weakly informative priors for coefficients
- `σ ~ HalfNormal(5)`: Weakly informative prior for error term

### Extensions

The framework supports:
- Spline terms for non-linear effects
- Gaussian Processes for spatial correlation
- Student-t likelihood for robust modeling
- Hierarchical effects by species or size class

## Output Files

The analysis generates:

- `posterior_params.csv`: Posterior parameter estimates
- `forecast_species_YYYY.csv`: Growth forecasts by size class
- `species_selected.json`: Selected species information
- Model diagnostics plots
- Posterior predictive checks

## Dependencies

Core requirements:
- `pymc>=5.0.0`: Bayesian modeling
- `arviz>=0.15.0`: Bayesian diagnostics
- `pyreadr>=0.4.0`: R data file reading
- `pandas>=1.5.0`: Data manipulation
- `numpy>=1.21.0`: Numerical computing
- `matplotlib>=3.5.0`: Plotting
- `scipy>=1.9.0`: Scientific computing

## References

### Scientific Papers

1. **Chave, J., et al. (2014)**. Improved allometric models to estimate the aboveground biomass of tropical trees. *Global Change Biology*, 20(10), 3177-3190.

2. **Condit, R., et al. (2019)**. Complete data from the Barro Colorado 50-ha plot: 423617 trees, 35 years. *Ecology*, 100(1), e02526.

### Data Sources

- **Dryad**: DOI: 10.15146/5xcp-0d46
- **ForestGEO**: Forest Global Earth Observatory Database
- **Smithsonian Tropical Research Institute**: BCI Forest Dynamics Plot
- **Winrock International**: Global Wood Density Database

### Technical References

- **ForestGEO Database Handbook**: Standard protocols for forest plot data
- **PyMC Documentation**: https://www.pymc.io/
- **ArviZ Documentation**: https://python.arviz.org/

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Citation

If you use this code in your research, please cite:

```bibtex
@software{bci_generative_agb,
  title={BCI Generative AGB Growth Modeling},
  author={BCI Generative Modeling Team},
  year={2024},
  url={https://github.com/your-repo/bci_generative},
  note={Bayesian modeling framework for forest biomass growth prediction}
}
```

## Support

For questions and support:
- Open an issue on GitHub
- Check the documentation
- Review the example notebook

## Acknowledgments

- Smithsonian Tropical Research Institute for the BCI dataset
- ForestGEO network for data standards
- PyMC development team for the modeling framework
- The forest ecology community for methodological advances
