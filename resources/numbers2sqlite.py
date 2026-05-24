import sqlite3
import openpyxl
import base64
import os

def insert_xlsx_to_sqlite(xlsx_path, db_path):
    # Apri il file xlsx
    workbook = openpyxl.load_workbook(xlsx_path, data_only=False)
    
    # Connetti al database SQLite
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Ciclo sui primi 8 fogli
    for sheet_idx in range(min(8, len(workbook.worksheets))):
        sheet = workbook.worksheets[sheet_idx]
        print(f"Processing sheet {sheet_idx + 1}: {sheet.title}")
        
        # Mappa delle immagini con gestione migliorata
        images = {}
        for image in sheet._images:
            # Ottieni la cella di ancoraggio dell'immagine
            anchor = image.anchor
            if hasattr(anchor, 'to'):
                row = anchor.to.row + 1
            else:
                row = anchor._from.row + 1
            images[row] = image._data()

        # Inserisci i dati - modifica per saltare effettivamente la prima riga
        for row_idx, row in enumerate(sheet.iter_rows(min_row=3, values_only=True), start=3):
            # Recupera l'immagine per questa riga
            image_blob = images.get(row_idx)
            
            if any(row):  # Verifica che la riga non sia vuota
                # Modifica qui: prendiamo i dati saltando la colonna vuota dopo l'immagine
                data = (image_blob,) + row[1:15]  # Cambiato da row[0:14] a row[1:15]
                print(f"Sheet {sheet_idx + 1} - Inserting row {row_idx} with image: {'Yes' if image_blob else 'No'}")
                
                cursor.execute('''
                    INSERT INTO dwg2quotation_product (
                        image, code_production, meproject_code, product_name, item, version, description, 
                        box_depth, box_height, box_width, cbm, qty_20, qty_40hq, price, pcs_carton
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', data)

    # Salva (commit) le modifiche e chiudi la connessione
    conn.commit()
    conn.close()

# Esempio di utilizzo
insert_xlsx_to_sqlite('pricelist.xlsx', 'db.sqlite3')
