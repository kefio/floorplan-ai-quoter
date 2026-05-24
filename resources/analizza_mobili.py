import sys

# Apri un file di log per il log dettagliato
log_mobili = open("log.txt", "w")
sys.stdout = log_file  # Reindirizza l'output standard al file di log dettagliato


def analizza_mobili(file_path):
    # Inizializza i dizionari e le liste per l'aggregazione dei dati
    mobili = []
    categorie = set()

    # Legge il file e processa ciascuna riga
    with open(file_path, 'r') as file:
        for line in file:
            # Esempio di linea: "Chair-Breuer, Sedia, Larghezza: 100.0, Altezza: 50.0"
            parts = line.strip().split(", ")
            if len(parts) >= 2:
                nome_mobile = parts[0]
                categoria_mobile = parts[1]
                
                # Aggiunge il mobile alla lista e la categoria all'insieme delle categorie
                mobili.append({"nome": nome_mobile, "categoria": categoria_mobile})
                categorie.add(categoria_mobile)

    # Estrae il numero totale di mobili e categorie
    numero_totale_mobili = len(mobili)
    numero_totale_categorie = len(categorie)
    lista_categorie = sorted(categorie)  # Lista ordinata delle categorie

    # Stampa dei risultati
    print(f"Numero totale di mobili: {numero_totale_mobili}")
    print(f"Numero totale di categorie: {numero_totale_categorie}")
    print("Categorie presenti:", lista_categorie)
    print("\nLista dei mobili (nome e categoria):")
    for mobile in mobili:
        print(f"{mobile['nome']} - {mobile['categoria']}")

# Percorso del file log_elements_info.txt
file_path = "log_elements_info.txt"
analizza_mobili(file_path)


log_mobili.close()
