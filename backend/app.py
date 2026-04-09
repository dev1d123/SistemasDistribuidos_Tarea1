import os
from pathlib import Path

from flask import Flask, render_template, request, abort, send_from_directory
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__, template_folder=str(BASE_DIR))
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024
app.config['UPLOAD_EXTENSIONS'] = ['.jpg', '.png', '.gif']
app.config['UPLOAD_PATH'] = BASE_DIR / 'uploads'
app.config['UPLOAD_PATH'].mkdir(exist_ok=True)


def validate_image(stream):
    start_pos = stream.tell()
    stream.seek(0)
    try:
        image = Image.open(stream)
        image.verify()
        image_format = (image.format or '').lower()
    except (UnidentifiedImageError, OSError, ValueError):
        return None
    finally:
        stream.seek(start_pos)

    if not image_format:
        return None

    return '.' + (image_format if image_format != 'jpeg' else 'jpg')


@app.errorhandler(413)
def too_large(_error):
    return 'El archivo es demasiado grande.', 413


@app.route('/')
def index():
    files = sorted(
        [
            file_name for file_name in os.listdir(app.config['UPLOAD_PATH'])
            if (app.config['UPLOAD_PATH'] / file_name).is_file()
        ]
    )
    return render_template('index.html', files=files)


@app.route('/upload', methods=['POST'])
def upload_files():
    uploaded_files = request.files.getlist('file')
    if not uploaded_files:
        return 'No se enviaron archivos.', 400

    for uploaded_file in uploaded_files:
        if uploaded_file.filename == '':
            continue

        filename = secure_filename(uploaded_file.filename)
        if filename == '':
            return 'Nombre de archivo invalido.', 400

        file_ext = os.path.splitext(filename)[1].lower()
        if file_ext not in app.config['UPLOAD_EXTENSIONS']:
            return 'Extension no permitida.', 400

        if file_ext != validate_image(uploaded_file.stream):
            return 'El contenido del archivo no coincide con su extension.', 400

        uploaded_file.save(app.config['UPLOAD_PATH'] / filename)

    return '', 204


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_PATH'], filename)


if __name__ == '__main__':
    app.run(debug=True)