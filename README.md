# Wildlife Detection System

## Prerequisites
1. **Python 3.8+**
2. **Trained Model**: Place your `best.pt` file in the `models/` directory.

## Installation
Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application
To start the Dashboard, run the following command from the project root directory:

```bash
streamlit run app.py
```

### Common Issues
- **Wrong Directory**: Ensure you are in `Wildlife_detection` folder, not `utils` or `pages`.
  - usage: `cd /path/to/Wildlife_detection` before running.
- **Model Not Found**: The app expects `models/best.pt`.
