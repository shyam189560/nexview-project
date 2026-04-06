from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Iterable

from flask import Flask, flash, redirect, render_template, request, send_file, url_for
from PIL import Image
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / 'static' / 'uploads'
OUTPUT_FOLDER = BASE_DIR / 'static' / 'outputs'
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20 MB
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['OUTPUT_FOLDER'] = str(OUTPUT_FOLDER)

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}
ALLOWED_DOCX_EXTENSIONS = {'docx'}


def allowed_file(filename: str, allowed_extensions: set[str]) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


def unique_name(filename: str) -> str:
    safe = secure_filename(filename)
    stem = Path(safe).stem or 'file'
    suffix = Path(safe).suffix
    return f"{stem}_{uuid.uuid4().hex[:8]}{suffix}"


def build_pdf_from_docx(docx_path: Path, pdf_path: Path) -> None:
    """Basic DOCX to PDF conversion.

    This recreates the document content into a PDF. It preserves paragraphs and line flow,
    but it is not intended to be pixel-perfect like Microsoft Word export.
    """
    doc = Document(str(docx_path))
    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4
    left_margin = 50
    top_margin = height - 50
    bottom_margin = 50
    max_width = width - 2 * left_margin
    y = top_margin

    def new_page() -> None:
        nonlocal y
        c.showPage()
        y = top_margin
        c.setFont('Helvetica', 11)

    c.setFont('Helvetica-Bold', 14)
    c.drawString(left_margin, y, 'Converted from Word by NexView')
    y -= 28
    c.setFont('Helvetica', 11)

    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    if not paragraphs:
        paragraphs = ['This Word file appears empty or contains content that could not be extracted.']

    for para in paragraphs:
        lines = simpleSplit(para, 'Helvetica', 11, max_width)
        needed_height = max(18, len(lines) * 15 + 8)
        if y - needed_height < bottom_margin:
            new_page()
        for line in lines:
            c.drawString(left_margin, y, line)
            y -= 15
        y -= 8

    c.save()


def resize_image(image_path: Path, output_path: Path, width: int, height: int) -> None:
    with Image.open(image_path) as img:
        resized = img.convert('RGB').resize((width, height))
        resized.save(output_path)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/photo-to-pdf', methods=['POST'])
def photo_to_pdf():
    uploaded_file = request.files.get('photo_file')
    if not uploaded_file or uploaded_file.filename == '':
        flash('Please choose an image file first.', 'error')
        return redirect(url_for('index'))

    if not allowed_file(uploaded_file.filename, ALLOWED_IMAGE_EXTENSIONS):
        flash('Supported image formats: PNG, JPG, JPEG, WEBP, BMP.', 'error')
        return redirect(url_for('index'))

    upload_name = unique_name(uploaded_file.filename)
    upload_path = UPLOAD_FOLDER / upload_name
    uploaded_file.save(upload_path)

    output_name = f"{Path(upload_name).stem}.pdf"
    output_path = OUTPUT_FOLDER / output_name

    with Image.open(upload_path) as img:
        rgb_image = img.convert('RGB')
        rgb_image.save(output_path, 'PDF', resolution=100.0)

    flash('Photo converted to PDF successfully.', 'success')
    return render_template(
        'result.html',
        title='Photo to PDF Complete',
        message='Your image has been converted into a PDF file.',
        file_url=url_for('download_file', filename=output_name),
        file_name=output_name,
    )


@app.route('/word-to-pdf', methods=['POST'])
def word_to_pdf():
    uploaded_file = request.files.get('word_file')
    if not uploaded_file or uploaded_file.filename == '':
        flash('Please choose a Word (.docx) file first.', 'error')
        return redirect(url_for('index'))

    if not allowed_file(uploaded_file.filename, ALLOWED_DOCX_EXTENSIONS):
        flash('Only .docx files are supported in this version.', 'error')
        return redirect(url_for('index'))

    upload_name = unique_name(uploaded_file.filename)
    upload_path = UPLOAD_FOLDER / upload_name
    uploaded_file.save(upload_path)

    output_name = f"{Path(upload_name).stem}.pdf"
    output_path = OUTPUT_FOLDER / output_name
    build_pdf_from_docx(upload_path, output_path)

    flash('Word file converted to PDF successfully.', 'success')
    return render_template(
        'result.html',
        title='Word to PDF Complete',
        message='Your Word file has been converted into a PDF file.',
        file_url=url_for('download_file', filename=output_name),
        file_name=output_name,
    )


@app.route('/resize-image', methods=['POST'])
def resize_uploaded_image():
    uploaded_file = request.files.get('resize_file')
    width = request.form.get('width', type=int)
    height = request.form.get('height', type=int)

    if not uploaded_file or uploaded_file.filename == '':
        flash('Please choose an image file for resizing.', 'error')
        return redirect(url_for('index'))

    if not allowed_file(uploaded_file.filename, ALLOWED_IMAGE_EXTENSIONS):
        flash('Supported image formats: PNG, JPG, JPEG, WEBP, BMP.', 'error')
        return redirect(url_for('index'))

    if not width or not height or width <= 0 or height <= 0:
        flash('Please enter a valid width and height.', 'error')
        return redirect(url_for('index'))

    upload_name = unique_name(uploaded_file.filename)
    upload_path = UPLOAD_FOLDER / upload_name
    uploaded_file.save(upload_path)

    original_ext = Path(upload_name).suffix.lower() or '.jpg'
    output_name = f"{Path(upload_name).stem}_resized{original_ext}"
    output_path = OUTPUT_FOLDER / output_name
    resize_image(upload_path, output_path, width, height)

    flash('Image resized successfully.', 'success')
    return render_template(
        'result.html',
        title='Resize Complete',
        message=f'Your image has been resized to {width} × {height}.',
        file_url=url_for('download_file', filename=output_name),
        file_name=output_name,
    )


@app.route('/download/<path:filename>')
def download_file(filename: str):
    file_path = OUTPUT_FOLDER / filename
    if not file_path.exists():
        flash('Requested file was not found.', 'error')
        return redirect(url_for('index'))
    return send_file(file_path, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True)
