import sqlite3
from django.shortcuts import render, get_object_or_404, redirect
import openpyxl
import base64
from django.contrib import messages
from .models import Product, Project
#from dwg_converter import convert_dwg_to_image
from roboflow import Roboflow
import tempfile
import os
from openai import OpenAI
import fitz  # PyMuPDF
from dotenv import load_dotenv
import markdown2
from django.http import JsonResponse
import faiss
import pandas as pd
import numpy as np
load_dotenv()

# Configurazione Roboflow
roboflow_api_key = os.getenv("ROBOFLOW_API_KEY")
if not roboflow_api_key:
    raise ValueError("ROBOFLOW_API_KEY environment variable is not set")
rf = Roboflow(api_key=roboflow_api_key)
project = rf.workspace().project("floorplan-analysis-hr85c")
model = project.version("2").model


# Configura il client OpenAI
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)


def product_detail(request, id):
    product_raw = get_object_or_404(Product, id=id)
    
    processed_product = {
        'id': product_raw.id,
        'product_name': product_raw.product_name,
        'code_production': product_raw.code_production,
        'price': product_raw.price,
        'description': product_raw.description,
        'image_data': None
    }
    
    if product_raw.image:
        try:
            image_base64 = base64.b64encode(product_raw.image).decode('utf-8')
            processed_product['image_data'] = f"data:image/jpeg;base64,{image_base64}"
        except Exception as e:
            print(f"Errore nel processare l'immagine per il prodotto {product_raw.id}: {e}")
    
    return render(request, 'product_detail.html', {'product': processed_product})

def analyze_image_with_roboflow(image_data):
    """
    Analizza l'immagine usando Roboflow e restituisce i risultati
    """
    # Salva temporaneamente l'immagine per l'analisi
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
        tmp_file.write(image_data)
        tmp_path = tmp_file.name

    try:
        # Analizza l'immagine con Roboflow
        results = model.predict(tmp_path, confidence=40, overlap=30).json()
        
        # Opzionale: salva l'immagine con le predizioni
        model.predict(tmp_path, confidence=40, overlap=30).save("prediction.jpg")

        # aggiungi a results l'immagine con le predizioni
        with open("prediction.jpg", "rb") as f:
            results['image_blob'] = f.read()
        
        return results
    finally:
        # Pulisci il file temporaneo
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

def group_predictions(predictions):
    grouped = {}
    for prediction in predictions:
        class_name = prediction['class']
        if class_name in grouped:
            grouped[class_name] += 1
        else:
            grouped[class_name] = 1
    return grouped



def new_project(request):
    if request.method == 'POST':
        project_name = request.POST.get('project_name')
        client_name = request.POST.get('client_name')
        dwg_file = request.FILES.get('dwg_file')
        jpg_file = request.FILES.get('jpg_file')
        concept_pdf = request.FILES.get('concept_pdf')
        new_element = request.POST.get('new_element')
        
        if dwg_file and jpg_file:
            messages.error(request, 'Per favore carica solo un tipo di file alla volta')
            return redirect('dwg2quotation:new_project')
            
        if dwg_file:
            if not dwg_file.name.endswith('.dwg'):
                messages.error(request, 'Per favore carica un file DWG valido')
                return redirect('dwg2quotation:new_project')
                
            try:
                #converted_image = convert_dwg_to_image(dwg_file)
                file_name = dwg_file.name.replace('.dwg', '')
                file_code = f"DWG_{dwg_file.name}"
                #image_data = converted_image
                
            except Exception as e:
                messages.error(request, f'Errore durante la conversione: {str(e)}')
                return redirect('dwg2quotation:new_project')
                
        elif jpg_file:
            if not jpg_file.name.lower().endswith(('.jpg', '.jpeg')):
                messages.error(request, 'Per favore carica un file JPG valido')
                return redirect('dwg2quotation:new_project')
                
            try:
                original_florplan_image_data = jpg_file.read()
                
                # Analizza l'immagine con Roboflow
                analysis_results = analyze_image_with_roboflow(original_florplan_image_data)

                # stampa in un file dil json di analysis_results
                with open('analysis_results.json', 'w') as f:
                    f.write(str(analysis_results))
                
                # file_name = jpg_file.name.rsplit('.', 1)[0]
                # file_code = f"JPG_{jpg_file.name}"
                grouped_predictions = group_predictions(analysis_results['predictions'])
                
                original_florplan_image_base64 = base64.b64encode(original_florplan_image_data).decode('utf-8')
                processed_florplan_image_base64 = base64.b64encode(analysis_results['image_blob']).decode('utf-8')
                
                # Converti grouped_predictions in stringa JSON
                import json
                grouped_predictions_json = json.dumps(grouped_predictions)
                elements = json.dumps(analysis_results['predictions'])
                
                # Assicurati che processed_florplan_image_base64 sia in formato bytes
                processed_image_bytes = analysis_results['image_blob']  # Dovrebbe già essere in bytes
                
                # Crea un sunto del concept PDF se esiste
                concept_summary = summarize_concept_pdf(concept_pdf) if concept_pdf else None
                
                # Converti il concept_summary da Markdown a HTML
                concept_summary_html = markdown2.markdown(concept_summary) if concept_summary else None
                
                # Aggiungi nuovo elemento se esiste
                if new_element:
                    elements_list = json.loads(elements)
                    elements_list.append(json.loads(new_element))
                    elements = json.dumps(elements_list)
                    
                # Crea un nuovo progetto    
                new_project = Project.objects.create(
                    project_name=project_name,
                    client_name=client_name,
                    florplan_original_image=original_florplan_image_data,
                    florplan_processed_image=processed_image_bytes,
                    elements=elements,  
                    grouped_predictions_json = grouped_predictions_json,
                    concept=concept_summary if concept_summary else None,  # Già in formato testo
                )

                messages.success(request, 'File analizzato e salvato con successo!')
                
                return render(request, 'upload_dwg.html', {
                    'original_florplan_image': f"data:image/jpeg;base64,{original_florplan_image_base64}",
                    'processed_florplan_image': f"data:image/jpeg;base64,{processed_florplan_image_base64}",
                    'predictions': analysis_results["predictions"],
                    'grouped_predictions': grouped_predictions,
                    'concept_summary': concept_summary_html,
                })
                
            except Exception as e:
                messages.error(request, f'Errore durante l\'analisi: {str(e)}')
                return redirect('dwg2quotation:new_project')
                
        else:
            messages.error(request, 'Per favore carica un file')
            return redirect('dwg2quotation:new_project')
        

        
        # Mostra l'anteprima
        original_florplan_image_base64 = base64.b64encode(original_florplan_image_data).decode('utf-8')
        messages.success(request, 'File elaborato e salvato con successo!')
        
        return render(request, 'upload_dwg.html', {
            'converted_image': f"data:image/jpeg;base64,{original_florplan_image_base64}",
            'product_id': new_project.id
        })
            
    return render(request, 'upload_dwg.html')

def catalogo(request):
    products_raw = Product.objects.all()
    products = []
    for product in products_raw:
        try:
            processed_product = {
                'id': product.id,
                'product_name': product.product_name,
                'code_production': product.code_production,
                'price': product.price,
                'image_data': None
            }
            
            if product.image:
                try:
                    image_base64 = base64.b64encode(product.image).decode('utf-8')
                    processed_product['image_data'] = f"data:image/jpeg;base64,{image_base64}"
                except Exception as e:
                    print(f"Errore nel processare l'immagine per il prodotto {product.id}: {e}")
            
            products.append(processed_product)
        except Exception as e:
            print(f"Errore nel processare il prodotto {product.id}: {e}")
    
    return render(request, 'catalogo.html', {'products': products})

def home(request):
    projects = Project.objects.all()
    return render(request, 'home.html', {'projects': projects})

def project_detail(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    
    # Converti le immagini binary in base64
    original_image_base64 = None
    processed_image_base64 = None
    
    if project.florplan_original_image:
        original_image_base64 = f"data:image/jpeg;base64,{base64.b64encode(project.florplan_original_image).decode('utf-8')}"
    
    if project.florplan_processed_image:
        processed_image_base64 = f"data:image/jpeg;base64,{base64.b64encode(project.florplan_processed_image).decode('utf-8')}"
    
    # Converti il JSON delle predizioni in dict
    import json
    grouped_predictions = json.loads(project.elements) if project.elements else {}
    
    # Converti il concept_summary da Markdown a HTML
    concept_summary_html = markdown2.markdown(project.concept) if project.concept else None
    
    context = {
        'project': project,
        'original_florplan_image': original_image_base64,
        'processed_florplan_image': processed_image_base64,
        'grouped_predictions': grouped_predictions,
        'concept_summary': concept_summary_html,
        'quotation': project.quotation,
        'total_price': project.total_price,
    }
    
    return render(request, 'project_detail.html', context)

def delete_project(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    project.delete()
    messages.success(request, 'Progetto eliminato con successo!')
    return redirect('dwg2quotation:home')

def summarize_concept_pdf(concept_pdf):
    """
    Usa OpenAI per creare un sunto dello stile richiesto dall'architetto nel concept PDF.
    """
    try:
        # Salva temporaneamente il PDF per permettere a PyMuPDF di leggerlo
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
            tmp_file.write(concept_pdf.read())
            tmp_path = tmp_file.name

        # Estrai il testo dal PDF
        pdf_text = ""
        try:
            pdf_document = fitz.open(tmp_path)
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                pdf_text += page.get_text()
            pdf_document.close()
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

        if not pdf_text.strip():
            return "Nessun testo estraibile dal PDF"

        # Inizializza il client OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Crea il sunto usando l'API di OpenAI
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system", 
                    "content": "Sei un architetto e designer di interni esperto. Il tuo compito è analizzare documenti di concept design e riassumere lo stile e le caratteristiche chiave richieste."
                },
                {
                    "role": "user", 
                    "content": f"Analizza il seguente testo estratto da un concept PDF e crea un elenco puntato conciso dei principali elementi di stile e design (colori, rivestimenti, pavimenti, rifiniture, tetto e illuminazione) se presenti nel seguente pdf:\n\n{pdf_text}"  
                }
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        # Estrai il riassunto dalla risposta
        summary = response.choices[0].message.content.strip()
        return summary

    except Exception as e:
        print(f"Errore durante la creazione del sunto: {str(e)}")
        return f"Errore nell'elaborazione del PDF: {str(e)}"

def get_similar_product_from_catalogue(request):
    object_name = request.GET.get('class')

    product_ids, scores = search_with_faiss(object_name)
    products = Product.objects.filter(id__in=product_ids)
    
    results = []
    for i, product in enumerate(products):
        image_base64 = base64.b64encode(product.image).decode('utf-8') if product.image else None
        results.append({
            'name': product.product_name,
            'description': product.description,
            'price': product.price,
            'similarity': float(scores[i]),
            'image': f"data:image/jpeg;base64,{image_base64}" if image_base64 else None
        })

    return JsonResponse({'similar_products': results})

# Funzione per generare embedding con la nuova API OpenAI
def generate_embedding_openai(text):
    response = client.embeddings.create(
        model="text-embedding-ada-002",
        input=text
    )
    return response.data[0].embedding

# Funzione per cercare prodotti simili con FAISS
def search_with_faiss(query, top_k=5):
    # Ottieni il percorso assoluto della directory dell'app
    app_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Carica indice FAISS e mapping prodotto usando percorsi relativi
    index_path = os.path.join(app_dir, 'ml_models', 'faiss_index.bin')
    product_ids_path = os.path.join(app_dir, 'ml_models', 'product_ids.npy')
    
    # Verifica che i file esistano
    if not os.path.exists(index_path):
        raise FileNotFoundError(f"File non trovato: {index_path}")
    if not os.path.exists(product_ids_path):
        raise FileNotFoundError(f"File non trovato: {product_ids_path}")
    
    index = faiss.read_index(index_path)
    product_ids = np.load(product_ids_path)
    
    # Genera embedding della query
    query_embedding = np.array(generate_embedding_openai(query), dtype=np.float32).reshape(1, -1)

    # Trova i top_k prodotti più simili
    distances, indices = index.search(query_embedding, top_k)

    # Recupera gli ID dei prodotti corrispondenti
    top_product_ids = [product_ids[i] for i in indices[0]]
    return top_product_ids, distances[0]