# NexView

NexView is a premium-looking Flask web app for:
- Photo to PDF conversion
- Word (.docx) to PDF conversion
- Image resizing

## Features
- Glassmorphism premium UI
- Animated sections
- Mobile-app inspired interface
- FAQ and steps section
- Download-ready outputs

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Open:

```bash
http://127.0.0.1:5000
```

## Notes
- The Word to PDF converter in this version supports `.docx` files.
- The DOCX conversion recreates text into PDF and is not a pixel-perfect Microsoft Word export.
- Change the `SECRET_KEY` in `app.py` before deployment.

## Deploy
You can deploy it on Railway, Render, or any VPS that supports Flask.
