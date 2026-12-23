import urllib.request
from pathlib import Path
import pandas as pd

# 1. Créer le dossier de destination
output_dir = Path("data/raw/retail")
output_dir.mkdir(parents=True, exist_ok=True)
xlsx_path = output_dir / "online_retail_II.xlsx"

# 2. Télécharger le fichier directement depuis UCI
url = "https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx"
print(f"Téléchargement depuis {url}...")
urllib.request.urlretrieve(url, xlsx_path)
print(f"Fichier sauvegardé dans : {xlsx_path}")

# 3. Vérifier rapidement les feuilles (Optionnel)
excel = pd.ExcelFile(xlsx_path, engine="openpyxl")
print("Feuilles disponibles :", excel.sheet_names)