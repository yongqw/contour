# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based topographic contour analysis and visualization tool that processes terrain elevation data and creates 2D/3D visualizations with support for tunnel excavation analysis. The main application reads contour data from text files, performs triangulation, calculates excavation volumes for semi-circular tunnels, and generates various types of visualizations.

## Core Architecture

The project consists of a single main module:

- `display_contour.py`: The primary application containing all functionality for data processing, visualization, and volume calculations

### Key Components

1. **Data Input/Output**: Reads contour data from `contour_data.txt` and outputs triangulation data to `triangulation_data.txt`
2. **Topographic Analysis**: Processes contour lines at different elevation levels and performs Delaunay triangulation
3. **Tunnel Modeling**: Supports semi-circular horizontal tunnel modeling with excavation volume calculations
4. **Visualization Suite**: Generates multiple visualization types:
   - 2D contour plots with tunnel overlay
   - Triangulation mesh display
   - Filled contour maps
   - 3D terrain surfaces with tunnel visualization

## Common Development Commands

### Environment Setup
```bash
# Create virtual environment (if not exists)
python -m venv contour-env

# Activate virtual environment
source contour-env/bin/activate  # Linux/Mac
# or
contour-env\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### Running the Application
```bash
# Run the main contour analysis and visualization
python display_contour.py
```

### Testing
There are no automated tests in this project. Manual testing involves running the main application and verifying the generated visualizations and output files.

## Data Formats

### Input Data Format (`contour_data.txt`)
```
# Contour lines: contour_id x y elevation
1 0 0 100
1 15 2 100
...
# Tunnel data: tunnel x y elevation radius
tunnel 10 20 120 5
```

### Output Data Format (`triangulation_data.txt`)
```
# Node coordinates: node_id x y z
node 0 0.0 0.0 100.0
...
# Triangle elements: element_id node1 node2 node3
triangle 0 0 1 2
```

## Dependencies

Core scientific Python libraries:
- `matplotlib>=3.5.0`: Plotting and visualization
- `numpy>=1.21.0`: Numerical computations
- `scipy>=1.7.0`: Scientific computing (interpolation, triangulation)

## Important Notes

- The application processes Chinese comments in the source code but uses English for output to avoid encoding issues
- All warnings are suppressed to ensure clean output during visualization generation
- The tunnel model assumes semi-circular cross-sections suitable for vehicle passage
- Triangulation data is automatically saved during processing for potential further analysis