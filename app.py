from flask import Flask, render_template, request, redirect, url_for
import tensorflow as tf
from tensorflow.keras.preprocessing import image
import numpy as np
import os
import uuid  # para nombres únicos de archivos

# ==========================================
# CONFIGURACIÓN FLASK
# ==========================================
app = Flask(__name__)
UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ==========================================
# CARGAR MODELO
# ==========================================
MODEL_PATH = os.path.join('modelo', 'modelo_meat_quality_v3.h5')
model = tf.keras.models.load_model(MODEL_PATH)
print("✅ Modelo cargado correctamente")

# Detectar tamaño de entrada del modelo
input_shape = model.input_shape[1:3]
print(f"📏 Tamaño de entrada del modelo: {input_shape}")

# ==========================================
# FUNCIÓN DE PREDICCIÓN
# ==========================================
def predict_meat_quality(img_path):
    clases = ['Fresh', 'Spoiled']

    # Cargar imagen y preprocesar
    img = image.load_img(img_path, target_size=input_shape)
    x = image.img_to_array(img)
    x = np.expand_dims(x, axis=0)
    x = x / 255.0

    # Realizar predicción
    pred = model.predict(x)

    # Analizar resultado según salida del modelo
    if pred.shape[1] == 1:
        # Salida sigmoide (una sola probabilidad)
        prob_spoiled = float(pred[0][0])
        prob_fresh = 1 - prob_spoiled
        etiqueta = 'Spoiled' if prob_spoiled > 0.5 else 'Fresh'
        prob_final = prob_spoiled if etiqueta == 'Spoiled' else prob_fresh
    else:
        # Salida softmax (más de una clase)
        idx = int(np.argmax(pred))
        etiqueta = clases[idx]
        prob_final = float(np.max(pred))

    # === Mensaje en español y formato amable ===
    if etiqueta == 'Fresh':
        mensaje = f"🥩 La carne parece estar fresca ({prob_final * 100:.2f}% de confianza)"
    else:
        mensaje = f"💀 La carne parece estar malograda ({prob_final * 100:.2f}% de confianza)"

    return mensaje

# ==========================================
# RUTA PRINCIPAL
# ==========================================
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'file' not in request.files:
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            return redirect(request.url)

        if file:
            # Generar nombre único para evitar sobrescritura
            ext = os.path.splitext(file.filename)[1]
            unique_filename = f"{uuid.uuid4().hex}{ext}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(filepath)

            result = predict_meat_quality(filepath)
            img_path = url_for('static', filename=f'uploads/{unique_filename}')

            return render_template('index.html', result=result, img_path=img_path)

    return render_template('index.html', result=None)

# ==========================================
# MAIN
# ==========================================
if __name__ == '__main__':
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    app.run(host='0.0.0.0', port=5000, debug=True)
