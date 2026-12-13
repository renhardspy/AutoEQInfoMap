# AutoEQInfoMap
### Automated Earthquake Information Mapping

**AutoEQInfoMap** is a Python-based tool designed to automate the generation of earthquake information maps using seismic event parameters obtained from earthquake analysis in **SeisComP**.

The application processes earthquake parameters provided through a structured text input file (`inputpeta.txt`) and automatically generates earthquake information maps, including geographic context, active fault visualization, and earthquake event narratives.

Using **Folium**, **Cartopy**, and **GeoPandas**, AutoEQInfoMap produces geographic visualizations with integrated active fault data from **PuSGeN 2024**. The generated maps are then rendered in a web browser using **Selenium WebDriver** and exported into PNG and JPG image formats.

The project aims to simplify and accelerate the workflow from seismic event analysis in SeisComP to the production of earthquake information maps.

---

## Features

- **SeisComP-Based Earthquake Parameters:** Uses earthquake event parameters obtained from seismic analysis in SeisComP.
- **Automated Input Processing:** Reads earthquake parameters from a structured text file (`inputpeta.txt`).
- **Earthquake Information Generation:** Automatically processes earthquake parameters, calculates geographic location descriptions, and generates event narratives.
- **Active Fault Visualization:** Integrates active fault datasets from PuSGeN 2024.
- **Interactive Earthquake Mapping:** Generates interactive geographic maps using Folium.
- **Geographic Inset Maps:** Creates additional geographic map insets using Cartopy.
- **HTML Map Generation:** Produces complete HTML documents containing earthquake information and interactive map elements.
- **Automated Screenshot Capture:** Uses Selenium WebDriver to render and capture the generated HTML map.
- **Multiple Output Formats:** Exports earthquake information maps into PNG and JPG formats.

---

## Workflow

The AutoEQInfoMap workflow consists of the following stages:

1. **Seismic Event Analysis (SeisComP)**

   Earthquake parameters are obtained from the results of seismic event analysis using SeisComP.

2. **Input Preparation (`inputpeta.txt`)**

   The earthquake parameters are organized into a structured text file that serves as the primary input for the mapping process.

3. **Parameter Processing**

   Python processes the input parameters, calculates geographic location descriptions, and generates earthquake event narratives.

4. **Active Fault Data Processing**

   GeoPandas reads and processes active fault shapefiles from the PuSGeN 2024 dataset.

5. **Earthquake Map Generation**

   - Folium generates the main interactive earthquake map.
   - Cartopy generates geographic inset maps.
   - Matplotlib supports geographic plotting and visualization.

6. **HTML Generation**

   The application generates a complete HTML document containing the earthquake information and map visualization.

7. **Automated Screenshot and Export**

   Selenium WebDriver opens the generated HTML document in Google Chrome and captures the rendered map. Pillow (PIL) is used for image processing and output generation.

---

## Input Data

The primary input file is:

`inputpeta.txt`

This file contains earthquake event parameters obtained directly from seismic event analysis using **SeisComP**.

The input file serves as an intermediary between the SeisComP analysis workflow and the AutoEQInfoMap mapping process.

The earthquake parameters generally include:

| Parameter | Description |
|---|---|
| Origin Time | Date and time of the earthquake occurrence |
| Magnitude | Earthquake magnitude |
| Latitude | Epicenter latitude |
| Longitude | Epicenter longitude |
| Depth | Earthquake focal depth |
| Location | Geographic description of the earthquake location |

These parameters are subsequently processed by the Python script to generate earthquake information maps.

**Note:** Earthquake parameters are obtained from SeisComP analysis and provided through `inputpeta.txt`. This workflow does not imply a direct automated API connection between AutoEQInfoMap and SeisComP.

---

## Data Sources

### Active Fault Dataset

The project incorporates active fault information from:

**PuSGeN 2024 – Pusat Studi Gempa Nasional**

The active fault dataset is used to provide additional tectonic and geographic context in the earthquake information map.

The dataset is processed using GeoPandas and displayed as part of the map visualization.

---

## Technologies and Libraries

AutoEQInfoMap is developed using Python and several scientific computing, geographic mapping, and browser automation libraries.

| Library / Tool | Function |
|---|---|
| Python | Main programming language |
| Folium | Interactive geographic map generation |
| Cartopy | Geographic inset map generation |
| GeoPandas | Reading and processing active fault shapefiles |
| Matplotlib | Geographic plotting and visualization |
| NumPy | Numerical operations |
| Pillow (PIL) | Image processing and export |
| Selenium | Browser automation and screenshot capture |
| WebDriver Manager | Automatic ChromeDriver management |
| HTML | Interactive map output format |

### Main Dependencies

The primary Python packages used in this project are:

- `folium`
- `selenium`
- `webdriver-manager`
- `Pillow`
- `matplotlib`
- `numpy`
- `geopandas`
- `cartopy`

Additional dependencies may be required by the individual packages.

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/AutoEQInfoMap.git
cd AutoEQInfoMap
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create a Virtual Environment (Optional)

```bash
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install folium selenium webdriver-manager pillow matplotlib numpy geopandas cartopy
```

**Note:** GeoPandas and Cartopy may require additional geospatial dependencies depending on the operating system and Python environment.

### 4. Prepare Input Data

Prepare the `inputpeta.txt` file containing the earthquake parameters obtained from SeisComP analysis.

Make sure the active fault shapefile dataset from PuSGeN 2024 is available in the directory or file path configured in the Python script.

---

## Usage

After preparing the input file, run the Python script:

```bash
python AutoEQInfoMap.py
```

The application will automatically:

1. Read earthquake parameters from `inputpeta.txt`.
2. Process earthquake information and generate location descriptions.
3. Load active fault data from PuSGeN 2024.
4. Generate the main interactive map using Folium.
5. Generate geographic inset maps using Cartopy.
6. Create the complete HTML map document.
7. Open and render the HTML map using Selenium WebDriver.
8. Capture the map and export the final outputs into PNG and JPG formats.

---

## Output

AutoEQInfoMap generates the following output formats:

### 1. Interactive HTML Map

The generated HTML file contains the interactive earthquake information map, allowing users to explore geographic information through a web browser.

### 2. PNG Map

A static earthquake information map exported in PNG format.

### 3. JPG Map

A static earthquake information map exported in JPG format.

The image outputs can be used for earthquake information documentation, reporting, presentations, and other visualization purposes.

---

## Requirements

- Python 3.x
- Google Chrome browser
- Selenium-compatible ChromeDriver
- Internet connection when accessing online map tile services
- PuSGeN 2024 active fault shapefile dataset
- Required Python dependencies

**Important:** Selenium uses Google Chrome to render the generated HTML map and capture screenshots. The browser and its driver must be compatible with the installed Selenium environment.

---

## Applications

AutoEQInfoMap can be used for:

- Earthquake information map generation.
- Seismic event documentation.
- Geographic visualization of earthquake epicenters.
- Active fault and tectonic context visualization.
- Supporting earthquake information dissemination.
- Seismological data visualization and reporting.

---

## Project Scope and Limitations

AutoEQInfoMap is designed as an automated earthquake mapping and visualization tool.

Its primary function is to process earthquake parameters obtained from SeisComP analysis and generate corresponding earthquake information maps.

The application is not intended to function as a real-time earthquake monitoring system or an automatic seismic event detection system.

The accuracy of the resulting map depends on the accuracy of the input earthquake parameters and the quality of the geographic datasets used.

---

## Author

**AutoEQInfoMap**  
Automated Earthquake Information Mapping

Developed using Python for seismic event information mapping and geographic visualization.

---

## Acknowledgements

- **SeisComP** – Source of analyzed seismic event parameters.
- **PuSGeN 2024** – Active fault dataset.
- **Folium** – Interactive mapping framework.
- **Cartopy** – Geographic mapping and projection tools.
- **GeoPandas** – Geospatial data processing.
- **Selenium** – Browser automation.

---

## License

This project is intended for educational, research, and seismological visualization purposes.

Add an appropriate open-source license if you intend to distribute the source code publicly.
