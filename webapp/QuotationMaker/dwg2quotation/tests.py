import os
from django.shortcuts import render, get_object_or_404, redirect
import openpyxl
import base64
from django.contrib import messages
from .models import Product
from roboflow import Roboflow
import tempfile
from dotenv import load_dotenv

load_dotenv()

# Configurazione Roboflow
roboflow_api_key = os.getenv("ROBOFLOW_API_KEY")
if not roboflow_api_key:
    raise ValueError("ROBOFLOW_API_KEY environment variable is not set")
rf = Roboflow(api_key=roboflow_api_key)
project = rf.workspace().project("floorplan-analysis-hr85c")
model = project.version("2").model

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

def upload_dwg(request):
    if request.method == 'POST':
        dwg_file = request.FILES.get('dwg_file')
        jpg_file = request.FILES.get('jpg_file')
        
        if dwg_file and jpg_file:
            messages.error(request, 'Per favore carica solo un tipo di file alla volta')
            return redirect('dwg2quotation:upload_dwg')
            
        if dwg_file:
            if not dwg_file.name.endswith('.dwg'):
                messages.error(request, 'Per favore carica un file DWG valido')
                return redirect('dwg2quotation:upload_dwg')
                
            try:
                #converted_image = convert_dwg_to_image(dwg_file)
                file_name = dwg_file.name.replace('.dwg', '')
                file_code = f"DWG_{dwg_file.name}"
                #image_data = converted_image
                
            except Exception as e:
                messages.error(request, f'Errore durante la conversione: {str(e)}')
                return redirect('dwg2quotation:upload_dwg')
                
        elif jpg_file:
            if not jpg_file.name.lower().endswith(('.jpg', '.jpeg')):
                messages.error(request, 'Per favore carica un file JPG valido')
                return redirect('dwg2quotation:upload_dwg')
                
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
                messages.success(request, 'File analizzato e salvato con successo!')
                
                return render(request, 'upload_dwg.html', {
                    'original_florplan_image': f"data:image/jpeg;base64,{original_florplan_image_base64}",
                    'processed_florplan_image': f"data:image/jpeg;base64,{processed_florplan_image_base64}",
                    'analysis_results': analysis_results,
                    'grouped_predictions': grouped_predictions,
                })
                
            except Exception as e:
                messages.error(request, f'Errore durante l\'analisi: {str(e)}')
                return redirect('dwg2quotation:upload_dwg')
                
        else:
            messages.error(request, 'Per favore carica un file')
            return redirect('dwg2quotation:upload_dwg')
            
        # Crea un nuovo prodotto
        new_product = Product(
            product_name=file_name,
            code_production=file_code,
            price=0.00,  # Prezzo default
            description="Convertito da file" if dwg_file else "Caricato come JPG",
            image=original_florplan_image_data
        )
        new_product.save()
        
        # Mostra l'anteprima
        original_florplan_image_base64 = base64.b64encode(original_florplan_image_data).decode('utf-8')
        messages.success(request, 'File elaborato e salvato con successo!')
        
        return render(request, 'upload_dwg.html', {
            'converted_image': f"data:image/jpeg;base64,{original_florplan_image_base64}",
            'product_id': new_product.id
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
    
    return render(request, 'home.html', {'products': products})

