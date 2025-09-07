# BCI Generative AGB Growth Modeling - Setup Guide

## Quick Setup Checklist

### ✅ Repository Structure Created

```
bci_generative/
├── 📓 colab_bci_unispecies_agb.ipynb    # Main Colab notebook
├── 📦 bciio/                            # Data processing package
│   ├── __init__.py                      # Package initialization
│   ├── rdata_reader.py                  # Read .rdata files
│   ├── agb.py                          # AGB calculation (Chave 2014)
│   ├── species_select.py               # Dominant species selection
│   └── panels.py                       # Growth panel creation
├── ⚙️ configs/
│   └── config.yaml                     # Configuration parameters
├── 📋 requirements.txt                 # Python dependencies
├── 📖 README.md                        # Comprehensive documentation
├── 🧪 example_usage.py                 # Usage example script
├── 🌳 wood_density_sample.csv          # Sample wood density data
└── 📝 SETUP_GUIDE.md                   # This file
```

### 🚀 Getting Started

#### Option 1: Google Colab (Recommended)

1. **Upload to Colab**:
   - Upload the entire `bci_generative/` folder to Google Colab
   - Or clone from GitHub if hosted

2. **Open Notebook**:
   - Open `colab_bci_unispecies_agb.ipynb`
   - Run cells sequentially

3. **Upload Data**:
   - Upload your `bci.tree/` and `bci.stem/` directories
   - Or use the sample data provided in the notebook

#### Option 2: Local Environment

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Prepare Data**:
   ```bash
   # Place BCI data in the following structure:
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

3. **Run Example**:
   ```bash
   python example_usage.py
   ```

### 📊 Data Requirements

#### Required Files
- **Tree Data**: `bci.tree1.rdata` through `bci.tree8.rdata`
- **Stem Data**: `bci.stem1.rdata` through `bci.stem8.rdata`

#### Expected Columns
- `treeid` or `tree_id`: Tree identifier
- `stemid` or `stem_id`: Stem identifier (for stem data)
- `sp` or `species`: Species code
- `census`: Census period (1-8)
- `date` or `measure_date`: Measurement date
- `dbh`: Diameter at breast height (mm or cm)
- `status`: Tree status (A/D/M/P)
- `gx`, `gy`: Coordinates (optional)

### ⚙️ Configuration

Key parameters in `configs/config.yaml`:

```yaml
# Data paths
data:
  data_root: "../"              # Path to your data
  tree_dir: "bci.tree"
  stem_dir: "bci.stem"

# AGB calculation
agb:
  environmental_stress_index: 0.0    # For moist forests
  default_wood_density: 0.6         # g/cm³

# Species selection
species:
  target_census: 8                  # 2015 census
  min_observations: 200
  selection_criteria: "abundance"

# Model parameters
model:
  random_seed: 42
  chains: 4
  draws: 2000
  tune: 1000
```

### 🔧 Customization Options

#### Wood Density Data
- Use `wood_density_sample.csv` as template
- Format: `species,wd` (wood density in g/cm³)
- Update `config.yaml` to point to your file

#### Species Selection
- Change `selection_criteria` to "basal_area" for BA-based selection
- Adjust `min_observations` threshold
- Modify `target_census` for different time periods

#### Model Parameters
- Increase `draws` and `tune` for better convergence
- Add more `chains` for robust sampling
- Enable spline or GP terms for complex models

### 📈 Expected Outputs

The analysis will generate:

1. **Data Processing**:
   - Standardized tree and stem data
   - AGB calculations for all trees
   - Species metrics and rankings
   - Growth panels with time intervals

2. **Model Results**:
   - Posterior parameter estimates
   - Model diagnostics (R-hat, ESS)
   - Trace plots and convergence checks
   - Posterior predictive checks

3. **Forecasts**:
   - Growth predictions by size class
   - Uncertainty quantification
   - 5-year forward projections
   - Species-specific trajectories

### 🐛 Troubleshooting

#### Common Issues

1. **Import Errors**:
   - Ensure you're in the correct directory
   - Check that all dependencies are installed
   - Verify Python path includes the package

2. **Data Loading Issues**:
   - Check file paths in configuration
   - Verify .rdata files are not corrupted
   - Ensure required columns are present

3. **Memory Issues**:
   - Reduce data size for testing
   - Use sampling in configuration
   - Increase Colab RAM if needed

4. **Model Convergence**:
   - Increase number of draws/tune
   - Check for extreme outliers
   - Verify data quality

#### Getting Help

1. **Check Logs**: Look for error messages in the output
2. **Validate Data**: Use the validation functions in the modules
3. **Start Simple**: Begin with sample data before using full dataset
4. **Review Configuration**: Ensure all paths and parameters are correct

### 📚 Next Steps

1. **Run the Example**: Start with `example_usage.py`
2. **Explore the Notebook**: Open the Colab notebook
3. **Customize Parameters**: Modify configuration for your needs
4. **Extend the Model**: Add splines, GPs, or hierarchical effects
5. **Generate Reports**: Create publication-ready figures and tables

### 🎯 Success Criteria

You'll know the setup is working when:

- ✅ Data loads without errors
- ✅ AGB calculations complete successfully
- ✅ Dominant species is selected
- ✅ Growth panels are created
- ✅ Bayesian model fits without convergence issues
- ✅ Forecasts are generated with reasonable uncertainty

### 📞 Support

For additional help:
- Review the comprehensive README.md
- Check the example notebook
- Examine the module docstrings
- Open an issue on GitHub (if hosted)

---

**Happy Modeling! 🌳📊🤖**
