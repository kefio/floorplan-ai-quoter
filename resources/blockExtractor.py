import ezdxf
import sys

# Apri un file di log per il log dettagliato
log_file = open("log.txt", "w")
sys.stdout = log_file  # Reindirizza l'output standard al file di log dettagliato

# Apri un secondo file di log per le informazioni essenziali
log_elements_file = open("log_elements_info.txt", "w")

# Carica il file DXF
print("Inizio a leggere il file...")
doc = ezdxf.readfile("N100.dxf")
print("File letto, ottenendo lo spazio di lavoro...")
msp = doc.modelspace()
print("Spazio di lavoro ottenuto")

# Esplora i blocchi (INSERT) e le loro proprietà
for entity in msp.query('INSERT'):
    print("\n--- Entità Blocco ---")
    block_name = entity.dxf.name
    position = entity.dxf.insert
    scale = (entity.dxf.xscale, entity.dxf.yscale)
    rotation = entity.dxf.rotation
    print(f"Blocco: {block_name}, Posizione: {position}, Scala: {scale}, Rotazione: {rotation}")

    # Categoria del mobile basata sul nome del blocco (esempio di categorizzazione)
    if "CHAIR" in block_name.upper():
        categoria = "Sedia"
    elif "TABLE" in block_name.upper():
        categoria = "Tavolo"
    elif "DOOR" in block_name.upper():
        categoria = "Porta"
    else:
        categoria = "Altro"

    # Cerca se il blocco ha attributi aggiuntivi
    if entity.has_attrib:
        for attrib in entity.attribs:
            tag = attrib.dxf.tag
            value = attrib.text
            print(f"Attributo: {tag} = {value}")

    # Estrazione delle entità all'interno del blocco per calcolare dimensioni o altre proprietà
    try:
        block = doc.blocks[block_name]
        min_x, min_y, max_x, max_y = float('inf'), float('inf'), float('-inf'), float('-inf')
        for e in block:
            if e.dxftype() in ['LINE', 'LWPOLYLINE', 'POLYLINE', 'CIRCLE', 'ARC']:
                if e.dxftype() == 'LINE':
                    start, end = e.dxf.start, e.dxf.end
                    min_x, max_x = min(min_x, start[0], end[0]), max(max_x, start[0], end[0])
                    min_y, max_y = min(min_y, start[1], end[1]), max(max_y, start[1], end[1])
                    lunghezza = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
                    print(f"LINE nel blocco - Start: {start}, End: {end}, Lunghezza: {lunghezza}")

                elif e.dxftype() == 'LWPOLYLINE' or e.dxftype() == 'POLYLINE':
                    points = e.get_points()
                    for point in points:
                        min_x, max_x = min(min_x, point[0]), max(max_x, point[0])
                        min_y, max_y = min(min_y, point[1]), max(max_y, point[1])
                    print(f"POLYLINE nel blocco - Punti: {points}")

                elif e.dxftype() == 'CIRCLE':
                    center = e.dxf.center
                    radius = e.dxf.radius
                    min_x, max_x = min(min_x, center[0] - radius), max(max_x, center[0] + radius)
                    min_y, max_y = min(min_y, center[1] - radius), max(max_y, center[1] + radius)
                    print(f"CIRCLE nel blocco - Centro: {center}, Raggio: {radius}")

                elif e.dxftype() == 'ARC':
                    center = e.dxf.center
                    radius = e.dxf.radius
                    min_x, max_x = min(min_x, center[0] - radius), max(max_x, center[0] + radius)
                    min_y, max_y = min(min_y, center[1] - radius), max(max_y, center[1] + radius)
                    print(f"ARC nel blocco - Centro: {center}, Raggio: {radius}")

        # Calcola larghezza e altezza effettive del blocco, tenendo conto della scala
        width = (max_x - min_x) * scale[0]
        height = (max_y - min_y) * scale[1]
        print(f"Dimensioni calcolate del blocco - Larghezza: {width}, Altezza: {height}")

        # Salva le informazioni essenziali nel file `log_elements_info.txt`
        log_elements_file.write(f"{block_name}, {categoria}, Larghezza: {width}, Altezza: {height}\n")
    
    except KeyError:
        print(f"Blocco {block_name} non trovato nella definizione dei blocchi.")

# Chiudi i file di log alla fine
log_file.close()
log_elements_file.close()
