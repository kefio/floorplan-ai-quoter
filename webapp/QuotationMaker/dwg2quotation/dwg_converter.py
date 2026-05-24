import ezdxf
import matplotlib.pyplot as plt
import numpy as np
from io import BytesIO
import tempfile
import os
import subprocess
import platform

def convert_dwg_to_jpg(dwg_path, output_jpg_path, dpi=300):
    """
    Converte un file DWG in JPG passando attraverso un PDF intermedio
    
    Args:
        dwg_path: percorso del file DWG di input
        output_jpg_path: percorso dove salvare il JPG finale
        dpi: risoluzione dell'immagine di output (default 300)
    """
    # Crea un file temporaneo per il PDF
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_pdf:
        pdf_path = tmp_pdf.name

    try:
        # Converti DWG in PDF usando dwg2pdf da LibreDWG
        dwg_to_pdf_cmd = ['dwg2pdf', dwg_path, pdf_path]
        subprocess.run(dwg_to_pdf_cmd, check=True)

        # Converti PDF in JPG usando Ghostscript
        gs_cmd = [
            'gs', '-dNOPAUSE', '-dBATCH', '-sDEVICE=jpeg',
            f'-r{dpi}',
            f'-sOutputFile={output_jpg_path}',
            pdf_path
        ]
        subprocess.run(gs_cmd, check=True)

    finally:
        # Pulisci il file PDF temporaneo
        if os.path.exists(pdf_path):
            os.unlink(pdf_path)

    return output_jpg_path

